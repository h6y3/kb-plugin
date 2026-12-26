# Contributing

Thanks for wanting to help. Bug reports, fixes, new presets and clearer wording are all welcome.

## Before you start

For anything larger than a small fix, open an issue first and say what you want to change and
why. It saves you from writing something that does not fit.

## Setup

You need Python 3.9 or newer and git. There is nothing to install.

    git clone https://github.com/h6y3/kb-plugin
    cd kb-plugin
    python3 tests/test_kb.py

## Rules for a change

- `tool/kb.py` stays one file with no dependencies beyond the Python standard library, and it
  must run on Python 3.9. People copy this file into their own repos, so it has to stand alone.
- Write the test first and watch it fail, then make it pass. Every lint rule and every command has
  a test in `tests/test_kb.py`.
- A change to what the tool does needs a new `VERSION` in `tool/kb.py`, the same number in
  `package.json`, and a line in `CHANGELOG.md`.
- After you change `tool/kb.py`, copy it to `docs/kb/tools/kb.py` and run
  `python3 docs/kb/tools/kb.py syntax`. CI checks that the two files match.
- If you change how something works, update the note for it in `docs/kb/notes/`. That folder is
  this project's own knowledge base, and `docs/kb/SYNTAX.md` holds its rules.
- Error and warning text is read by people and by agents. Say what is wrong and what to do about
  it, in plain words.

## Adding a preset

A preset is one file in `profiles/`. Copy the closest one, change the note types, and add the
name to the table in `README.md` and in `skills/kb-init/SKILL.md`. The test that runs `init` for
every preset picks the new file up without further changes.

## Sending the change

Open a pull request against `main`. Say what the change does and why, and how you checked it. CI
runs the tests on Python 3.9, 3.11 and 3.13.

By contributing you agree that your work is released under the MIT license in `LICENSE`.
