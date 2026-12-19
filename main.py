"""MUSEUM 360 – start the local browser application."""
import argparse
import os
from pathlib import Path

from museum360.services import MuseumSystem
from museum360.web.server import serve

DATA_FILE = Path(__file__).resolve().parent / "data" / "museum.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-browser", action="store_true", help="Do not open a browser automatically")
    parser.add_argument("--port", type=int, default=8360, help="First local port to try (default 8360)")
    parser.add_argument("--data-file", type=Path, default=Path(os.environ.get("MUSEUM360_DATA_PATH", DATA_FILE)),
                        help="Optional separate JSON save file; missing file receives demo data")
    args = parser.parse_args()
    if not 1 <= args.port <= 65516:
        parser.error("port must be between 1 and 65516")
    try:
        system = MuseumSystem(os.fspath(args.data_file))
    except (OSError, ValueError, TypeError, KeyError, IndexError) as exc:
        parser.exit(1, f"Cannot open museum data at {args.data_file}: {exc}\n"
                       "Keep a backup; use --data-file with a new path for a clean demo.\n")
    serve(system, port=args.port, open_browser=not args.no_browser)


if __name__ == "__main__":
    main()
