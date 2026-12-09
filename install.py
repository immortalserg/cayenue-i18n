#!/usr/bin/env python3
"""Compatibility entrypoint: python3 install.py [ru|fr|de|lb|en]."""
from cayenue_i18n import main

if __name__ == "__main__":
    raise SystemExit(main())
