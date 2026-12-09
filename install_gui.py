#!/usr/bin/env python3
"""Install optional language selector without removing terminal support."""
import argparse
import json
from pathlib import Path
import shutil
import sys
from cayenue_i18n import find_package, apply, LANGS

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path")
    parser.add_argument("--language", choices=LANGS)
    parser.add_argument("--force", action="store_true", help="Allow replacing unrecognized local modifications")
    args = parser.parse_args()
    root = find_package(args.path)
    state = root.parent / ".cayenue-i18n"
    metadata = state / "state.json"
    language = args.language or (json.loads(metadata.read_text()).get("language", "en") if metadata.exists() else "en")
    # Establish a managed baseline before adding the optional integration.
    apply(language, root, force=args.force)
    tool = state / "tool"
    tool.mkdir(parents=True, exist_ok=True)
    source = Path(__file__).resolve().parent
    for name in ("cayenue_i18n.py", "install.py", "gui_integration.py"):
        shutil.copy2(source / name, tool / name)
    shutil.copytree(source / "languages", tool / "languages", dirs_exist_ok=True)
    marker = state / "gui-enabled"
    existed = marker.exists()
    marker.touch()
    try:
        apply(language, root)
    except Exception:
        if not existed:
            marker.unlink(missing_ok=True)
        raise
    print("Language tab installed. Restart Cayenue.")

if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, SyntaxError) as error:
        print("Error:", error, file=sys.stderr)
        sys.exit(1)
