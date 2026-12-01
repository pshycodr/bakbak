import sys
from pathlib import Path


def main() -> None:
    src_dir = str(Path(__file__).resolve().parents[1])
    if src_dir not in sys.path:
        sys.path.insert(0, src_dir)
    from main import main as run_main

    run_main()
