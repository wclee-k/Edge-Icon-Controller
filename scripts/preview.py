"""Development-only full app, including the real multi-monitor manager."""
from pathlib import Path
from edgedock.app import main

raise SystemExit(main(["--config", str(Path(".local/live-preview.json").resolve()), "--settings"]))
