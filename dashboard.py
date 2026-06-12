import streamlit as st
import json
import re
import datetime
import html as html_mod
import sys
from pathlib import Path

# Allow sentinel_paths to be imported when run as `streamlit run dashboard.py`
sys.path.insert(0, str(Path(__file__).parent))
from sentinel_paths import vault

VAULT = vault()
STATE_FILE = VAULT / "ui_state.json"
TODAY = datetime.date.today().isoformat()
CONTEXT_LIMIT = 200_000

st.set_page_config(page_title="QUANTUM ARCHITECT", layout="wide", page_icon="📟")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Share+Tech+Mono&display=swap');
html, body, [class*="css"] {
    background-color: #080c10 !important;
    color: #00e5ff !important;
    font-family: 'Share Tech Mono', 'Courier New', monospace !important;
}
.stApp { background-color: #080c10; }
section[data-testid="stSidebar"] { background-color: #0a0f14; border-right: 1px solid #003d4d; }
h1, h2, h3 { color: #00ff9f !important; letter-spacing: 2px; text-transform: uppercase; }
div[data-testid="stCodeBlock"] {
    background-color: #050a0e !important;
    border: 1px solid #004d40 !important;
    border-radius: 2px !important;
}
div[data-testid="stCodeBlock"] code { color: #00ff9f !important; font-size: 12px; }
div[data-testid="stTextArea"] textarea {
    background-color: #050a0e !important;
    color: #7fdbca !important;
    border: 1px solid #004d40 !important;
    font-family: 'Share Tech Mono', monospace;
    font-size: 12px;
}
div[data-testid="metric-container"] {
    background-color: #0a1520 !important;
    border: 1px solid #004d40 !important;
    border-radius: 2px !important;
    padding: 8px !important;
}
div[data-testid="metric-container"] label { color: #7fdbca !important; font-size: 11px; }
div[data-testid="metric-container"] div[data-testid="stMetricValue"] {
    color: #00ff9f !important; font-size: 18px !important;
}
.stButton button {
    background-color: #003d4d !important;
    color: #00e5ff !important;
    border: 1px solid #00e5ff !important;
    border-radius: 2px !important;
    font-family: 'Share Tech Mono', monospace;
    letter-spacing: 1px;
}
.stButton button:hover { background-color: #004d60 !important; }
.stProgress > div > div { background-color: #00ff9f !important; }
hr { border-color: #003d4d !important; }
.stCaption { color: #336677 !important; font-size: 11px; }
.scanline {
    position: fixed; top: 0; left: 0; width: 100%; height: 100%;
    background: repeating-linear-gradient(
        0deg, transparent, transparent 2px,
        rgba(0,229,255,0.012) 2px, rgba(0,229,255,0.012) 4px
    );
    pointer-events: none; z-index: 9999;
}
.header-bar {
    background: linear-gradient(90deg, #001a20, #003d4d, #001a20);
    border: 1px solid #00e5ff;
    padding: 12px 20px;
    margin-bottom: 16px;
    display: flex;
    justify-content: space-between;
    align-items: center;
}
.blink { animation: blink 1s step-end infinite; }
@keyframes blink { 50% { opacity: 0; } }
.tag {
    display: inline-block;
    background: #003d4d;
    color: #00e5ff;
    border: 1px solid #00e5ff;
    padding: 2px 8px;
    font-size: 11px;
    margin-right: 6px;
}
.token-bar-bg {
    background: #0a1520;
    border: 1px solid #004d40;
    height: 18px;
    width: 100%;
    position: relative;
    margin: 4px 0 8px 0;
}
.token-bar-fill {
    height: 100%;
    background: linear-gradient(90deg, #00ff9f, #00e5ff);
    transition: width 0.3s;
}
.token-label {
    font-size: 11px;
    color: #7fdbca;
    display: flex;
    justify-content: space-between;
}
</style>
<div class="scanline"></div>
""", unsafe_allow_html=True)


# ── Cached data loaders ────────────────────────────────────────────────────────

@st.cache_data(ttl=15)
def load_state() -> dict:
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text())
        except Exception:
            return {}
    return {}


@st.cache_data(ttl=30)
def list_md(folder: str) -> list[str]:
    d = VAULT / folder
    return sorted(f.name for f in d.glob("*.md")) if d.exists() else []


@st.cache_data(ttl=30)
def read_md(folder: str, name: str) -> str:
    f = VAULT / folder / name
    return f.read_text() if f.exists() else ""


@st.cache_data(ttl=60)
def vault_tree() -> str:
    lines = []
    for sub in ["daily", "wiki", "raw", "projects", "content"]:
        d = VAULT / sub
        files = sorted(d.glob("*")) if d.exists() else []
        lines.append(f"├── {sub}/")
        for f in files[:4]:
            lines.append(f"│   └── {f.name}")
        if len(files) > 4:
            lines.append(f"│   └── +{len(files)-4} more")
    return "\n".join(lines)


FOLDER_COLORS = {
    "daily":    "#ffaa00",
    "wiki":     "#b47fff",
    "raw":      "#ff7f7f",
    "projects": "#7faaff",
    "content":  "#7fff9f",
}


@st.cache_data(ttl=60)
def build_mindmap_html(height: int = 520) -> str:
    wikilink = re.compile(r"\[\[([^\]|#]+?)(?:\|[^\]]+)?\]\]")

    nodes: list[dict] = []
    links: list[dict] = []
    node_ids: dict[str, int] = {}

    def add_node(nid: str, label: str, group: str, size: int) -> int:
        if nid not in node_ids:
            idx = len(nodes)
            node_ids[nid] = idx
            nodes.append({"id": idx, "label": html_mod.escape(label), "group": group, "size": size})
        return node_ids[nid]

    # Root
    root = add_node("__vault__", "VAULT", "root", 22)

    # Folders + files
    for folder in ["daily", "wiki", "raw", "projects", "content"]:
        d = VAULT / folder
        fid = add_node(f"__folder__{folder}", folder, "folder", 16)
        links.append({"source": root, "target": fid, "type": "tree"})

        if d.exists():
            for md in sorted(d.rglob("*.md"))[:30]:
                nid = str(md.relative_to(VAULT))
                file_node = add_node(nid, md.stem, folder, 10)
                links.append({"source": fid, "target": file_node, "type": "tree"})

                # Parse wikilinks
                try:
                    text = md.read_text(errors="ignore")
                except Exception:
                    continue
                for target in wikilink.findall(text):
                    target = target.strip()
                    # find target file anywhere in vault
                    matches = list(VAULT.rglob(f"{target}.md"))
                    if matches:
                        tnid = str(matches[0].relative_to(VAULT))
                        t_node = add_node(tnid, target, folder, 10)
                        links.append({"source": file_node, "target": t_node, "type": "wiki"})
                    else:
                        # external reference
                        tnid = f"__ext__{target}"
                        t_node = add_node(tnid, target, "external", 8)
                        links.append({"source": file_node, "target": t_node, "type": "wiki"})

    color_map = {
        "root":     "#00ff9f",
        "folder":   "#00e5ff",
        "external": "#336677",
        **FOLDER_COLORS,
    }

    nodes_json = json.dumps(nodes)
    links_json = json.dumps(links)
    colors_json = json.dumps(color_map)

    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8">
<script src="https://d3js.org/d3.v7.min.js"></script>
<style>
  body {{ margin:0; background:#080c10; overflow:hidden; }}
  .node circle {{ stroke-width:1.5px; cursor:grab; }}
  .node circle:active {{ cursor:grabbing; }}
  .node text {{ font-family:'Courier New',monospace; font-size:10px; fill:#7fdbca;
                pointer-events:none; text-shadow:0 0 4px #000; }}
  .link {{ fill:none; stroke-opacity:0.55; }}
  .link.tree {{ stroke:#004d40; stroke-width:1; }}
  .link.wiki  {{ stroke:#00ff9f; stroke-width:1.2; stroke-dasharray:4,3; stroke-opacity:0.7; }}
  #tip {{ position:absolute; background:#0a1520; border:1px solid #00e5ff;
          color:#00e5ff; font-family:'Courier New',monospace; font-size:11px;
          padding:4px 8px; border-radius:2px; pointer-events:none; display:none; }}
  #legend {{ position:absolute; top:8px; right:8px; font-family:'Courier New',monospace;
             font-size:10px; color:#336677; }}
  #legend span {{ display:block; }}
</style></head>
<body>
<div id="tip"></div>
<div id="legend">
  <span style="color:#00ff9f">● VAULT root</span>
  <span style="color:#00e5ff">● folder</span>
  <span style="color:#ffaa00">● daily</span>
  <span style="color:#b47fff">● wiki</span>
  <span style="color:#7faaff">● projects</span>
  <span style="color:#ff7f7f">● raw</span>
  <span style="color:#7fff9f">● content</span>
  <span style="color:#00ff9f;opacity:.7">-- wikilink</span>
</div>
<svg id="g"></svg>
<script>
const W = window.innerWidth, H = {height};
const colors = {colors_json};
const rawNodes = {nodes_json};
const rawLinks = {links_json};

const svg = d3.select("#g").attr("width",W).attr("height",H);
const g = svg.append("g");

svg.call(d3.zoom().scaleExtent([0.3,4]).on("zoom", e => g.attr("transform", e.transform)));

const sim = d3.forceSimulation(rawNodes)
  .force("link", d3.forceLink(rawLinks).id(d=>d.id).distance(d => d.type==="tree" ? 70 : 120).strength(0.6))
  .force("charge", d3.forceManyBody().strength(-220))
  .force("center", d3.forceCenter(W/2, H/2))
  .force("collide", d3.forceCollide(d => d.size + 6));

const link = g.append("g").selectAll("line")
  .data(rawLinks).join("line")
  .attr("class", d => "link " + d.type);

const node = g.append("g").selectAll(".node")
  .data(rawNodes).join("g").attr("class","node")
  .call(d3.drag()
    .on("start", (e,d) => {{ if(!e.active) sim.alphaTarget(0.3).restart(); d.fx=d.x; d.fy=d.y; }})
    .on("drag",  (e,d) => {{ d.fx=e.x; d.fy=e.y; }})
    .on("end",   (e,d) => {{ if(!e.active) sim.alphaTarget(0); d.fx=null; d.fy=null; }}));

const tip = document.getElementById("tip");
node.append("circle")
  .attr("r", d => d.size)
  .attr("fill", d => colors[d.group] || "#336677")
  .attr("stroke", d => d3.color(colors[d.group] || "#336677").brighter(0.5))
  .on("mouseover", (e,d) => {{ tip.style.display="block"; tip.textContent=d.label; }})
  .on("mousemove", e => {{ tip.style.left=(e.pageX+12)+"px"; tip.style.top=(e.pageY-8)+"px"; }})
  .on("mouseout",  () => tip.style.display="none");

node.append("text").attr("dy","0.35em").attr("x", d => d.size+4)
  .text(d => d.label.length > 18 ? d.label.slice(0,16)+"…" : d.label);

sim.on("tick", () => {{
  link.attr("x1",d=>d.source.x).attr("y1",d=>d.source.y)
      .attr("x2",d=>d.target.x).attr("y2",d=>d.target.y);
  node.attr("transform", d=>`translate(${{d.x}},${{d.y}})`);
}});
</script></body></html>"""


@st.cache_data(ttl=60)
def vault_token_estimates() -> dict[str, int]:
    result = {}
    for sub in ["daily", "wiki", "raw", "projects", "content"]:
        d = VAULT / sub
        size = sum(f.stat().st_size for f in d.rglob("*.md") if f.is_file()) if d.exists() else 0
        result[sub] = max(0, size // 4)
    return result


# ── Load state ────────────────────────────────────────────────────────────────

state = load_state()
now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
token_data = state.get("tokens", {})
today_tokens = token_data.get("today_total", 0)
session_tokens = token_data.get("session_total", 0)
context_used = token_data.get("context_used", 0)
context_pct = min(100, round(context_used / CONTEXT_LIMIT * 100))

# ── Header ────────────────────────────────────────────────────────────────────

st.markdown(f"""
<div class="header-bar">
  <span style="color:#00ff9f;font-size:20px;letter-spacing:3px;">
    📟 QUANTUM ARCHITECT <span class="blink">█</span>
  </span>
  <span style="font-size:12px;color:#7fdbca;">
    <span class="tag">M5</span>
    <span class="tag">CLAUDE CODE</span>
    <span class="tag">LOCAL</span>
    &nbsp;{now}
  </span>
</div>
""", unsafe_allow_html=True)

# ── Top metrics ───────────────────────────────────────────────────────────────

m1, m2, m3, m4, m5, m6 = st.columns(6)
with m1:
    st.metric("VAULT", "ONLINE" if VAULT.exists() else "OFFLINE")
with m2:
    st.metric("WIKI FILES", len(list_md("wiki")))
with m3:
    st.metric("TODAY TOKENS", f"{today_tokens:,}")
with m4:
    st.metric("SESSION TOKENS", f"{session_tokens:,}")
with m5:
    st.metric("CONTEXT USED", f"{context_used:,} / {CONTEXT_LIMIT:,}")
with m6:
    last_op = state.get("last_op", "—")
    st.metric("LAST OP", (last_op[:18] + "…") if len(last_op) > 18 else last_op)

# ── Context window bar ────────────────────────────────────────────────────────

bar_color = "#00ff9f" if context_pct < 70 else ("#ffaa00" if context_pct < 90 else "#ff3333")
st.markdown(f"""
<div class="token-label">
  <span>CONTEXT WINDOW  ({context_pct}% used)</span>
  <span>{context_used:,} / {CONTEXT_LIMIT:,} tokens</span>
</div>
<div class="token-bar-bg">
  <div class="token-bar-fill" style="width:{context_pct}%;background:{bar_color};"></div>
</div>
""", unsafe_allow_html=True)

st.divider()

# ── Main layout ───────────────────────────────────────────────────────────────

col1, col2, col3 = st.columns([1, 1, 1])

# ── Column 1: System + Token detail ──────────────────────────────────────────

with col1:
    st.subheader("⬡ System State")
    st.code(json.dumps(state, indent=2) if state else "// awaiting first operation", language="json")

    st.subheader("⬡ Token Breakdown")
    estimates = vault_token_estimates()
    total_est = sum(estimates.values())
    rows = "\n".join(
        f"  {k:<10} {v:>6,} tok  {'█' * min(20, v // max(1, total_est // 20))}"
        for k, v in estimates.items()
    )
    st.code(f"Vault token estimates (chars/4):\n{rows}\n  {'─'*30}\n  {'TOTAL':<10} {total_est:>6,} tok",
            language="bash")

    history = token_data.get("history", [])
    if history:
        st.subheader("⬡ Token History")
        lines = [f"  {h['ts']}  {h['tokens']:>5,}  {h['op']}" for h in reversed(history[-8:])]
        st.code("\n".join(lines), language="bash")

# ── Column 2: Daily log + Brain ───────────────────────────────────────────────

with col2:
    st.subheader("⬡ Daily Log")
    daily_file = VAULT / "daily" / f"{TODAY}.md"
    if daily_file.exists():
        content = daily_file.read_text()
        st.text_area("", content, height=220, key="daily", label_visibility="collapsed")
    else:
        st.code(f"// no entry for {TODAY}", language="javascript")
        if st.button("INIT TODAY"):
            daily_file.write_text(
                f"# {TODAY}\n\n## State of Mind\n\n## Tasks\n- [ ] \n\n## Notes\n"
            )
            st.cache_data.clear()
            st.rerun()

    st.subheader("⬡ Vault Tree")
    st.code(vault_tree(), language="bash")

# ── Column 3: Memory access + Content ────────────────────────────────────────

with col3:
    st.subheader("⬡ Memory Access")
    wiki_files = list_md("wiki")
    if wiki_files:
        sel_w = st.selectbox("WIKI:", wiki_files, label_visibility="collapsed")
        if sel_w:
            wc = read_md("wiki", sel_w)
            tok_est = len(wc) // 4
            st.caption(f"~{tok_est:,} tokens if loaded into context")
            st.text_area("", wc, height=180, key="wiki_v", label_visibility="collapsed")
    else:
        st.caption("// no wiki files")

    st.subheader("⬡ Raw Files")
    raw_files = list_md("raw")
    if raw_files:
        sel_r = st.selectbox("RAW:", raw_files, label_visibility="collapsed")
        if sel_r:
            rc = read_md("raw", sel_r)
            tok_est = len(rc) // 4
            st.caption(f"~{tok_est:,} tokens if loaded into context")
            st.text_area("", rc, height=120, key="raw_v", label_visibility="collapsed")
    else:
        st.caption("// no raw files")

    st.subheader("⬡ Content Output")
    content_files = list_md("content")
    if content_files:
        sel_c = st.selectbox("OUTPUT:", content_files, label_visibility="collapsed")
        if sel_c:
            cc = read_md("content", sel_c)
            st.text_area("", cc, height=120, key="cont_v", label_visibility="collapsed")
    else:
        st.caption("// no output files")

    st.divider()
    if st.button("⟳  REFRESH ALL"):
        st.cache_data.clear()
        st.rerun()

st.divider()
st.subheader("⬡ Obsidian Brain — Knowledge Map")
st.caption("Drag nodes · scroll to zoom · dashed green = [[wikilink]] · solid = folder structure")
st.components.v1.html(build_mindmap_html(height=540), height=540)

st.divider()
st.caption(
    f"M5 · CLAUDE CODE · LOCAL-FIRST · VAULT {VAULT} · "
    f"200K CTX · {now}"
)
