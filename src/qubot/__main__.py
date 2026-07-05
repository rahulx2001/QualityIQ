"""python -m src.qubot \"question\" delegates to the CLI (GAP 94)."""
import sys

from src.qubot.cli import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))