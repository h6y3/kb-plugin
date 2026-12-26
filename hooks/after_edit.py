#!/usr/bin/env python3
"""After-edit hook: when a note or kb.toml was edited, lint and report that file's errors.

Reads the hook JSON on stdin (Claude Code), or takes the edited file as an argument (pi).
"""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

PLUGIN_TOOL = Path(__file__).resolve().parent.parent / "tool" / "kb.py"


def load_tool():
    spec = importlib.util.spec_from_file_location("kb_tool", PLUGIN_TOOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    try:
        tool = load_tool()
        raw = sys.argv[1] if len(sys.argv) > 1 else (json.load(sys.stdin).get("tool_input") or {}).get("file_path")
    except (OSError, ValueError):
        return 0
    if not raw:
        return 0
    path = Path(raw).resolve()
    kb = next((d for d in path.parents if (d / "kb.toml").exists()), None)
    if kb is None:
        return 0
    try:
        notes = kb / tool.parse_toml((kb / "kb.toml").read_text(encoding="utf-8")).get("notes_dir", "notes")
    except (OSError, ValueError):
        notes = kb / "notes"
    is_config = path == kb / "kb.toml"
    if not is_config and notes not in path.parents:
        return 0
    tool = kb / "tools" / "kb.py"
    r = subprocess.run([sys.executable, str(tool if tool.exists() else PLUGIN_TOOL), "--kb", str(kb), "lint"],
                       capture_output=True, text=True)
    if r.returncode == 0:
        return 0
    if r.returncode == 2:
        print(r.stderr.strip(), file=sys.stderr)
        return 2
    prefix = "SYNTAX.md:" if is_config else f"{path.name}:"
    mine = [ln for ln in r.stdout.splitlines() if ln.startswith(prefix) and ": error:" in ln]
    if not mine:
        return 0
    print(f"The knowledge base linter found problems in {path.name}. Fix them before you finish; other notes may "
          f"have errors too, so run `python3 {kb}/tools/kb.py lint` at the end.", file=sys.stderr)
    print("\n".join(mine[:20]), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
