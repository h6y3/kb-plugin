---
id: howto-add-a-lint-rule
title: Add or change a lint rule
type: howto
status: current
created: 2026-12-26
updated: 2026-12-26
tags: [howto, linter, tests]
---
# Add or change a lint rule

## Steps

1. Write a test in `tests/test_kb.py` that builds a small knowledge base which breaks the rule and
   asserts on the message. Run `python3 tests/test_kb.py` and watch it fail.
2. Add the check in `lint_note` or `run_lint` in `tool/kb.py`. If people should be able to turn
   it off or soften it, add a setting to `DEFAULTS` and report through `rep.at(level, ...)`.
3. Say what is wrong and what to do about it in the message. An agent reads it and acts on it.
4. State the rule in `render_syntax`, so `SYNTAX.md` tells the reader before the linter does. The
   reason is in [[decision-write-syntax-from-config]].
5. If you added a setting, add it to every file in `profiles/`, see [[component-presets]], and to
   the settings table in `README.md`.
6. Copy the tool into this knowledge base and rewrite its syntax file:
   `cp tool/kb.py docs/kb/tools/kb.py && python3 docs/kb/tools/kb.py syntax`.

## Check

`python3 tests/test_kb.py` passes on Python 3.9 and on a current Python, and
`python3 docs/kb/tools/kb.py lint` prints 0 errors.

## Related

- [[component-tool]] the file being changed
- [[howto-release]] what to do once the change is in
