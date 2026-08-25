#!/usr/bin/env python3
"""Stand-in Django manage.py. Not executable without Django."""

import sys


def main() -> None:
    print("fake django entry", " ".join(sys.argv[1:]))


if __name__ == "__main__":
    main()
