---
name: kb-init
description: Set up a new knowledge base in a folder or inside a code repo, with its rules, linter and first notes. Use when the user wants to start a knowledge base, a wiki, project docs, a maintenance manual or a commonplace book, or wants an existing pile of docs turned into one.
---

# Set up a knowledge base

A knowledge base here is a folder of small Markdown notes that link to each other, a `kb.toml`
that holds its rules, a `SYNTAX.md` written from those rules, and its own copy of the tool at
`tools/kb.py`. The copy matters: any agent, any machine and any CI job can lint and commit with
plain `python3`, with or without this plugin.

The plugin's own copy of the tool is `tool/kb.py`, two folders up from the folder this skill is
in. It is written `<plugin>/tool/kb.py` below; replace `<plugin>` with that path.

## Steps

1. Settle where it lives. Ask only if the request and the project do not say.
   - Its own folder or repo, when the knowledge is not about one codebase.
   - A folder inside a code repo, by default `docs/kb`, when it documents that code.
2. Pick the profile that fits. Each is a starting point; the note types can be changed afterwards.

   | Profile | For | Note types |
   |---|---|---|
   | `general` | facts and knowledge on any subject | index, fact, concept, howto, decision, question |
   | `operations` | machines, networks and services you run | index, bootstrap, reference, decision, runbook |
   | `manual` | maintaining equipment: a car, a house, a machine | index, equipment, procedure, schedule, troubleshooting, part, record |
   | `codebase` | a wiki for a code repo, kept beside the code | index, overview, component, decision, howto, runbook, reference |
   | `commonplace` | quotes, ideas and sources collected over time | index, quote, idea, source |

3. Create it. The purpose is one or two sentences saying what it covers and who reads it.

       python3 "<plugin>/tool/kb.py" init <dir> \
         --profile "<plugin>/profiles/<profile>.toml" \
         --name "<name>" --purpose "<purpose>"

4. Open `<dir>/kb.toml` and fit it to the user. Add, rename or drop note types. Set `[git] mode`:
   `push` for its own repo with a remote, `commit` inside a code repo, `off` where there is no
   git. Put rules that belong to this knowledge base only in `local_rules`. Then run
   `python3 tools/kb.py syntax` from the folder.
5. Write the first real notes now, because an empty knowledge base does not get used. Take them
   from what already exists: a README, old docs, a wiki export, this conversation. Write one note
   per idea and link them; do not paste a long document in as one note. Follow the kb-note skill.
6. Check that people and agents without this plugin can find and use it. `init` already wrote a
   `README.md` in the folder for people, and a short pointer in the project's `AGENTS.md` and
   `CLAUDE.md` for agents. Read both and tell the user what was added. If the user does not want
   those two files touched, run `init` with `--no-agents`. After `kb.toml` changes the folder
   names, run `python3 tools/kb.py agents` again.

7. For a `codebase` knowledge base, offer to add `python3 <dir>/tools/kb.py lint` to CI.
8. Run `python3 tools/kb.py lint`, then `python3 tools/kb.py commit "<why>"` unless git mode is off.

## Check

`python3 <dir>/tools/kb.py lint` prints 0 errors, the entry note links to at least one topic
index that links to real notes, and the project's `AGENTS.md` names the folder.
