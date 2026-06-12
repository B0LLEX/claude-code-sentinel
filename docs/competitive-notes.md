# Competitive Research — claude-code-sentinel

Research date: 2026-06-12

---

## Findings Table

| Project | URL | Stars | Approach | Obsidian-native? | Autonomy / schedule? | Battery/thermal? | Complexity / install | Maintained? |
|---|---|---|---|---|---|---|---|---|
| **obsidian-mind** | [github.com/breferrari/obsidian-mind](https://github.com/breferrari/obsidian-mind) | ~3 k | Vault template (plain Markdown) + TypeScript hooks (SessionStart, PreToolUse, Stop) + 15 slash commands + QMD semantic search; ShardMind package manager for installs/upgrades | Yes — IS an Obsidian vault | No | No | High — Node 22+, npm/ShardMind, optional QMD binary, Obsidian CLI plugin, multi-CLI (Claude/Codex/Gemini) config files | Very active (last commit Jun 1 2026, v6.2.1, 117 commits, 527 tests) |
| **claude-mem** | [github.com/thedotmack/claude-mem](https://github.com/thedotmack/claude-mem) | ~82 k | DB-backed observation store: SQLite + Chroma vector search + Claude Agent SDK for AI-compressed summaries; worker service process; hooks inject context at SessionStart | No | No | No | High — requires npm, uv/Python, SQLite, Chroma; runs a background worker-service process | Very active (355 branches, 298 tags, ongoing development as of Jun 2026) |
| **claude-obsidian-memory** (CodyLiska) | [github.com/CodyLiska/claude-obsidian-memory](https://github.com/CodyLiska/claude-obsidian-memory) | 3 | Obsidian MCP plugin (SSE on port 22360) + CLAUDE.md conventions + PreCompact hook shell script; on-demand loading pattern; no hooks at SessionStart (relies on CLAUDE.md instructions instead) | Yes — requires Obsidian running | No | No | Medium — manual Obsidian plugin build + copy, settings.json edits, 9-step setup | Light (3 stars, 11 commits, last commit Apr 2026, 1 contributor) |
| **Anthropic built-in auto-memory** | [code.claude.com/docs/en/memory](https://code.claude.com/docs/en/memory) | N/A | Plain Markdown at `~/.claude/projects/<slug>/memory/MEMORY.md`; Claude writes it autonomously; 200-line hard limit; loaded automatically at session start | No | No | No | Zero — ships with Claude Code | N/A (platform feature) |
| **claude-memory-compiler** (coleam00) | [github.com/coleam00/claude-memory-compiler](https://github.com/coleam00/claude-memory-compiler) | Low | SessionEnd/PreCompact hooks flush per-session NDJSON logs; Claude Agent SDK compiles logs into cross-referenced knowledge articles; SessionStart injects the index | No | No | No | High — requires Agent SDK, two-phase pipeline | Unknown (newer project) |
| **memory-toolkit** (IlyaGorsky) | [github.com/IlyaGorsky/memory-toolkit](https://github.com/IlyaGorsky/memory-toolkit) | Low | Structured Markdown memory, workstreams, handoff, auto-save hooks | No | No | No | Low-medium | Unknown |

---

## Honest Assessment

### obsidian-mind — closest neighbor

obsidian-mind is the most serious Obsidian-native competitor. It is a well-maintained (3 k stars, active CI, TypeScript test suite) vault template that ships its own hook scripts (SessionStart reads North Star + open tasks, Stop runs wrap-up checklist, PreToolUse checks frontmatter). It does NOT implement autonomy-mode scheduling or battery/thermal awareness — its scope is knowledge management and session context injection, not laptop-agent lifecycle management.

Key differences from Sentinel:
- obsidian-mind requires the user to adopt its vault structure (it IS the vault, or a template dropped into one). Sentinel works with any existing vault via env vars pointing at it — zero vault restructuring.
- obsidian-mind has a hard dependency on the Obsidian CLI plugin (running Obsidian process) for task queries. Sentinel is pure filesystem bash — no Obsidian process needed.
- obsidian-mind is a knowledge-management system (people notes, brag docs, 1:1 history). Sentinel is a session-lifecycle tool (inject today's context, write checkpoint back, schedule autonomy windows).
- obsidian-mind has no autonomy-mode scheduler or battery/CPU-temp guard. These are Sentinel's explicit differentiators for unattended/overnight laptop agent runs.

### claude-mem — different category

claude-mem (82 k stars) is a DB-backed observation memory engine. It requires SQLite + Chroma (vector search) + a running worker process. It is powerful for recall across many sessions but it is fundamentally a database product, not file-based. It does not integrate with Obsidian at all. Users who want to own their memory as readable Markdown files that sync via iCloud/Obsidian Sync are not served by claude-mem.

### Anthropic built-in auto-memory

Claude Code's native MEMORY.md is file-based but intentionally minimal: 200-line hard cap, no scheduled autonomy mode, no daily-note injection, no battery/thermal awareness. It is a useful baseline, not a replacement for Sentinel's richer lifecycle hooks.

### Remaining projects

claude-obsidian-memory (CodyLiska) has 3 stars and no SessionStart hook; it relies on CLAUDE.md text instructions. claude-memory-compiler is LLM-compiler-based and not Obsidian-native. memory-toolkit is narrow in scope. None cover the autonomy/scheduler/thermal niche.

---

## Differentiation Sentence (README candidate)

> Unlike vault templates (obsidian-mind) that restructure your notes or DB engines (claude-mem) that require SQLite and a background process, Sentinel is two stdlib-only Python hooks that read from and write to the Obsidian vault you already own — injecting today's daily note, open tasks, and last checkpoint at startup, writing learnings back on stop, and computing an autonomy mode from a day/hour schedule with battery and CPU-temp guards so unattended laptop agents stay within safe operating bounds.

---

## GATE: PROCEED

**Reasoning:** No existing project covers the exact intersection of (1) pure file-based stdlib-only hooks, (2) existing-Obsidian-vault compatible (no restructuring required), (3) autonomy-mode scheduling with battery/thermal guards for laptop agents. obsidian-mind is the closest competitor but is a different product category (knowledge management system, not a session-lifecycle safety harness), requires its own vault structure, and has zero power-management awareness. The niche is real, unoccupied, and confirmed by the research.
