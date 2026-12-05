"""Command line: python -m doorforce demo [FILE.csv]"""
import sys

from .report import DEFAULT_FILE, USAGE, demo


def main(argv):
    if not argv or argv[0] != "demo":
        sys.stderr.write(USAGE + "\n")
        return 2
    return demo(argv[1] if len(argv) > 1 else DEFAULT_FILE)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
