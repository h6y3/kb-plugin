# kb-plugin developer notes

How kb-plugin is built and why, for anyone who changes it. It is also a working example of a knowledge base made with the codebase preset.

This folder is a knowledge base: small Markdown notes in `notes/` that link to each other. A link
written `[[some-id]]` means the file `notes/some-id.md`.

## Reading it

Start at [notes/start-here.md](notes/start-here.md) and follow the links. To search, run
`python3 tools/kb.py find "words"` from this folder. To see what links to a note, run
`python3 tools/kb.py links some-id`.

## Changing it

1. Read [SYNTAX.md](SYNTAX.md). It holds the rules for notes here.
2. Start a note with `python3 tools/kb.py new TYPE ID "Title" --tags a,b`, or edit one that exists.
3. Run `python3 tools/kb.py lint` and fix every error.
4. Commit with `python3 tools/kb.py commit "what changed and why"`. It lints first.

You can do all of this by hand, in any editor, or with any coding agent. The tool is one file,
`tools/kb.py`, and needs Python 3.9 or newer and nothing else.

## Where the tool comes from

`tools/kb.py` is a copy from <https://github.com/h6y3/kb-plugin>. The rules it enforces here are in `kb.toml`. That
project also has an optional plugin for Claude Code and pi that tells the agent about this
knowledge base at the start of a session and lints notes as they are edited. To update the tool,
replace `tools/kb.py` with the newer file and run `python3 tools/kb.py syntax`.
