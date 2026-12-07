from edgedock.app import main

if __name__ == "__main__":
    # Windowed builds have no stderr. Keep unexpected Qt callback errors local
    # so installation checks and support can diagnose a missing dialog.
    import os
    import sys
    from pathlib import Path
    if getattr(sys, "frozen", False):
        try:
            log_dir = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "EdgeDock"
            log_dir.mkdir(parents=True, exist_ok=True)
            sys.stderr = (log_dir / "runtime-errors.log").open("a", encoding="utf-8", buffering=1)
        except OSError:
            pass
    raise SystemExit(main())
