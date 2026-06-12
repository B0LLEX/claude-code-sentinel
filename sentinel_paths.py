# Shared vault resolution for all Sentinel components.
# Override with SENTINEL_VAULT=/path/to/your/vault
import os, pathlib

def vault() -> pathlib.Path:
    return pathlib.Path(os.environ.get("SENTINEL_VAULT",
                        str(pathlib.Path.home() / "ObsidianVault")))
