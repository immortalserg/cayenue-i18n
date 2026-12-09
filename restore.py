#!/usr/bin/env python3
"""Restore original English labels (with optional --path)."""
import sys
from cayenue_i18n import main

if __name__ == "__main__":
    raise SystemExit(main(["en", *sys.argv[1:]]))
