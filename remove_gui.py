#!/usr/bin/env python3
"""Remove the optional language tab while retaining the current translation."""
import argparse
import json
from cayenue_i18n import find_package, apply

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path")
    args = parser.parse_args()
    root = find_package(args.path)
    state = root.parent / ".cayenue-i18n"
    marker = state / "gui-enabled"
    if marker.exists():
        language = json.loads((state / "state.json").read_text())["language"]
        marker.unlink()
        try:
            apply(language, root)
        except Exception:
            marker.touch()
            raise
    print("Language tab removed. Restart Cayenue.")
