#!/usr/bin/env python3
"""Session start hook: if the project holds a knowledge base, say where it is and how to use it.

Reads the hook JSON on stdin (Claude Code), or takes the working folder as an argument (pi).
"""
import importlib.util
import json
import os
import re
import sys
from pathlib import Path

SKIP = {"node_modules", "vendor", "dist", "build", "target", "venv", "__pycache__"}
PLUGIN_TOOL = Path(__file__).resolve().parent.parent / "tool" / "kb.py"


def load_tool():
    spec = importlib.util.spec_from_file_location("kb_tool", PLUGIN_TOOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def find(cwd, depth=3, limit=3):
    for d in [cwd, *cwd.parents]:
        if (d / "kb.toml").exists():
            return [d]
    found = []
    for root, dirs, files in os.walk(cwd):
        dirs[:] = sorted(x for x in dirs if not x.startswith(".") and x not in SKIP)
        if len(Path(root).relative_to(cwd).parts) >= depth:
            dirs[:] = []
        if "kb.toml" in files:
            found.append(Path(root))
            dirs[:] = []
            if len(found) == limit:
                break
    return found


def version(path):
    try:
        m = re.search(r'^VERSION = "([^"]+)"', path.read_text(encoding="utf-8"), re.M)
    except OSError:
        return None
    return m.group(1) if m else None


def main():
    try:
        tool = load_tool()
        cwd = Path(sys.argv[1] if len(sys.argv) > 1 else json.load(sys.stdin).get("cwd") or os.getcwd()).resolve()
    except (OSError, ValueError):
        return 0
    for kb in find(cwd):
        try:
            cfg = tool.parse_toml((kb / "kb.toml").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        notes = kb / cfg.get("notes_dir", "notes")
        count = len(list(notes.glob("*.md"))) if notes.is_dir() else 0
        purpose = " ".join(cfg.get("purpose", "").split())
        print(f"This project has a knowledge base, \"{cfg.get('name', kb.name)}\", at {kb} ({count} notes). {purpose}")
        print(f"When a question may be answered there, look before you answer: open {notes}/{cfg.get('entry', 'start-here')}.md "
              f"and follow the links, or run `python3 {kb}/tools/kb.py find TEXT`. Before you add or change a note, read "
              f"{kb}/SYNTAX.md. When this session settles a fact, a decision or a procedure worth keeping, offer to write it "
              "down as a note. The kb-ask, kb-note and kb-audit skills hold the details.")
        have, want = version(kb / "tools" / "kb.py"), version(PLUGIN_TOOL)
        if want and have != want:
            print(f"Its tools/kb.py is version {have or 'missing'} and the kb plugin ships {want}; the kb-audit skill updates it.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
