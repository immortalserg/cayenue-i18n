#!/usr/bin/env python3
"""Cayenue 1.0.19 UI localizer. Only patch selected literal Qt labels."""
import argparse
import ast
import hashlib
import json
import locale
import os
from pathlib import Path
import sys
import tempfile

LANGS = {"en": "English", "ru": "Русский", "fr": "Français",
         "de": "Deutsch", "lb": "Lëtzebuergesch"}
METHODS = {"QLabel", "QPushButton", "QCheckBox", "QAction", "QGroupBox",
           "setToolTip", "setWindowTitle", "setTitle", "setStatusTip",
           "setPlaceholderText", "addTab", "addMenu"}
# These displayed values may also control application logic.
PROTECTED = {"Start All", "Close All", "Hide Display", "Show Display",
             "Client", "Server", "Manual", "Always", "Once", "Loop",
             "Stand Alone", "From DHCP", "UTC as Local",
             "Start", "Stop", "Play"}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def catalog(lang):
    path = Path(__file__).resolve().parent / "languages" / (lang + ".json")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not all(isinstance(k, str) and isinstance(v, str) and v for k,v in data.items()):
        raise ValueError("Invalid language file: " + str(path))
    return data

def find_package(path=None):
    if path:
        base = Path(path).expanduser().resolve()
        if base.name == "cayenue" and (base / "main.py").is_file():
            return base
        matches = list(base.glob("venv/lib/python*/site-packages/cayenue"))
    else:
        matches = list((Path.home() / "programm/Cayenue").glob("venv/lib/python*/site-packages/cayenue"))
        if not matches:
            try:
                from importlib.util import find_spec
                spec = find_spec("cayenue")
                matches = list(map(Path, spec.submodule_search_locations)) if spec and spec.submodule_search_locations else []
            except (ImportError, ValueError):
                matches = []
    if len(matches) != 1 or not (matches[0] / "main.py").is_file():
        raise ValueError("Cayenue not found; supply --path /path/to/Cayenue")
    return matches[0].resolve()

def patch(raw, translations):
    tree = ast.parse(raw.decode("utf-8"))
    offsets = [0]
    for line in raw.splitlines(keepends=True):
        offsets.append(offsets[-1] + len(line))
    edits = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = node.func.attr if isinstance(node.func, ast.Attribute) else (
            node.func.id if isinstance(node.func, ast.Name) else None)
        if name not in METHODS:
            continue
        pos = 1 if name == "addTab" else 0
        if len(node.args) <= pos:
            continue
        arg = node.args[pos]
        if not isinstance(arg, ast.Constant) or not isinstance(arg.value, str):
            continue
        original = arg.value
        key = original.strip()
        if key not in translations or key in PROTECTED or original == translations[key]:
            continue
        translated = original[:len(original)-len(original.lstrip())] + translations[key] + original[len(original.rstrip()):]
        start = offsets[arg.lineno - 1] + arg.col_offset
        end = offsets[arg.end_lineno - 1] + arg.end_col_offset
        edits.append((start, end, repr(translated).encode("utf-8")))
    for start, end, data in sorted(edits, reverse=True):
        raw = raw[:start] + data + raw[end:]
    compile(raw, "<localized Cayenue module>", "exec")
    return raw, len(edits)

def read_files(root):
    return {f.relative_to(root).as_posix(): f.read_bytes()
            for f in sorted(root.rglob("*.py"))}

def legacy_backup(root):
    # Installed as .../Cayenue/venv/lib/pythonX/site-packages/cayenue
    for parent in root.parents:
        if parent.name == "Cayenue":
            found = parent / "cayenue-original-1.0.19"
            return found if (found / "main.py").is_file() else None
    return None

def apply(lang, root, dry_run=False, force=False):
    state = root.parent / ".cayenue-i18n"
    original_dir = state / "original"
    first = not (original_dir / "main.py").is_file()
    old_backup = legacy_backup(root) if first else None
    baseline_dir = (old_backup or root) if first else original_dir
    originals = read_files(baseline_dir)
    if "main.py" not in originals:
        raise ValueError("Original Python sources are missing")
    metadata_file = state / "state.json"
    old_metadata = json.loads(metadata_file.read_text()) if metadata_file.is_file() else {}
    if not first:
        for rel, expected in old_metadata.get("original", {}).items():
            if rel in originals and sha(originals[rel]) != expected:
                raise ValueError("Original backup changed: " + rel)
    else:
        old_metadata = {}

    translations = {} if lang == "en" else catalog(lang)
    # Calculate and syntax-check every change before writing any file.
    output = {rel: patch(src, translations) for rel, src in originals.items()}
    for rel, source in originals.items():
        dest = root / rel
        if not dest.is_file():
            raise ValueError("Installed module missing: " + str(dest))
        current = dest.read_bytes()
        if current == source:
            continue
        accepted = old_metadata.get("patched", {}).get(rel) == sha(current)
        # Also recognize the earlier standalone Russian patch.
        if not accepted:
            accepted = any(patch(source, catalog(c))[0] == current
                           for c in ("ru", "fr", "de", "lb"))
        if not accepted and not force:
            raise ValueError("Unexpected local changes: " + str(dest) + ". Nothing changed. Use --force with care.")
    # Optional GUI integration is retained across CLI language changes.
    if (state / "gui-enabled").is_file():
        rel = "panels/settings/settingspanel.py"
        data, count = output[rel]
        from gui_integration import inject
        output[rel] = (inject(data), count)
    nlabels = sum(count for _, count in output.values())
    nfiles = sum(data != originals[rel] for rel, (data, _) in output.items())
    print("{}: {} translated labels in {} files".format(lang, nlabels, nfiles))
    if dry_run:
        print("Dry run: no files changed")
        return
    if first:
        original_dir.mkdir(parents=True, exist_ok=True)
        for rel, data in originals.items():
            dest = original_dir / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
    old = {rel: (root / rel).read_bytes() for rel in originals}
    changed = []
    try:
        for rel, (data, _) in output.items():
            dest = root / rel
            if data == old[rel]:
                continue
            mode = dest.stat().st_mode
            with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as handle:
                handle.write(data)
                temporary = Path(handle.name)
            try:
                os.chmod(temporary, mode)
                os.replace(temporary, dest)
                changed.append(rel)
            finally:
                temporary.unlink(missing_ok=True)
        state.mkdir(parents=True, exist_ok=True)
        metadata_file.write_text(json.dumps({
            "language": lang,
            "original": {rel: sha(data) for rel, data in originals.items()},
            "patched": {rel: sha(data) for rel, (data, _) in output.items()}
        }, indent=2), encoding="utf-8")
    except Exception:
        for rel in changed:
            (root / rel).write_bytes(old[rel])
        raise
    print("Selected: {}. Restart Cayenue.".format(LANGS[lang]))

def main(argv=None):
    parser = argparse.ArgumentParser(description="Cayenue 1.0.19 localization")
    parser.add_argument("language", nargs="?", default="auto", choices=["auto", *LANGS])
    parser.add_argument("--path", help="Path to installed Cayenue package or project root")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)
    if args.list:
        for code, name in LANGS.items():
            print("{}  {}".format(code, name))
        return 0
    try:
        root = find_package(args.path)
        if args.status:
            f = root.parent / ".cayenue-i18n/state.json"
            print("Package:", root)
            print("Selected language:", json.loads(f.read_text()).get("language", "unknown") if f.exists() else "unmanaged")
            return 0
        lang = args.language
        if lang == "auto":
            system = os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG")
            if not system:
                system = (locale.getlocale()[0] or "en")
            lang = system.split("_")[0].split(".")[0].lower()
            if lang not in LANGS:
                lang = "en"
        apply(lang, root, args.dry_run, args.force)
        return 0
    except (ValueError, OSError, SyntaxError, UnicodeError) as error:
        print("Error:", error, file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
