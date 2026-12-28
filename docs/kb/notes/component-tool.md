---
id: component-tool
title: The tool, tool/kb.py
type: component
status: current
created: 2026-12-26
updated: 2026-12-28
tags: [tool, linter, python]
covers: [tool/kb.py, tests/test_kb.py]
---
# The tool, tool/kb.py

`tool/kb.py` reads `kb.toml` and does everything else from it: `lint`, `syntax`, `new`, `find`,
`links`, `commit`, `agents` and `init`. Run it with `--help` for the list.

- It is one file and uses only the Python standard library. It must run on Python 3.9, which has
  no `tomllib`, so `parse_toml_subset` reads the part of TOML that `kb.toml` uses. A test checks
  that reader against `tomllib` for every preset.
- It finds its knowledge base in this order: `--kb DIR`, then the folder above its own `tools/`
  folder if that holds a `kb.toml`, then the current folder and the folders above it.
- `load_config` rejects settings it does not know, so a misspelled key fails loudly.
- `render_syntax` writes `SYNTAX.md`; see [[decision-write-syntax-from-config]].
- `commit` adds and commits only paths inside the knowledge base, so it is safe inside a code
  repo that has other changes staged. It prints the files first, and `--dry-run` stops there.
- `agents` writes a marked block into `AGENTS.md` and `CLAUDE.md` at the top of the project. It
  replaces its own block on a later run and leaves the rest of the file alone.

The tests are in `tests/test_kb.py` and run the tool as a subprocess against temporary folders,
the same way a user runs it. To change a rule, follow [[howto-add-a-lint-rule]].

## Related

- [[component-presets]] the files it reads its rules from
- [[overview-how-the-parts-fit]] where the tool sits among the parts
