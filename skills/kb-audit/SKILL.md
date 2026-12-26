---
name: kb-audit
description: Check the health of a knowledge base that has a kb.toml, and update its copy of the tool. Use when the user asks to audit, review, clean up or update a knowledge base, when notes may have gone stale, or when the session start message says its tools/kb.py is older than the plugin's.
---

# Audit a knowledge base

Find the folder that holds `kb.toml`. Run the commands below from that folder. Report what you
find before you change notes; fix the mechanical things without asking.

The plugin's own copy of the tool is `tool/kb.py`, two folders up from the folder this skill is
in. It is written `<plugin>/tool/kb.py` below; replace `<plugin>` with that path.

## Steps

1. Update the tool if it is behind. Compare the two versions:

       python3 tools/kb.py --version
       python3 "<plugin>/tool/kb.py" --version

   If they differ, copy the plugin's file over the local one and rewrite the syntax file:

       cp "<plugin>/tool/kb.py" tools/kb.py
       python3 tools/kb.py syntax
       python3 tools/kb.py agents

   If lint now reports an unknown or missing setting, compare `kb.toml` with the profile it names,
   in `<plugin>/profiles/`, and bring the settings across.
2. Run `python3 tools/kb.py lint`. Fix every error. Errors are mechanical: broken links, missing
   sections, orphans, a secret that slipped in.
3. Go through the warnings. They are where the knowledge has gone wrong, not the format.
   - "last updated N days ago": check the note against the real thing. If it still holds, change
     `updated`. If not, fix it or supersede it.
   - "changed on DATE, after this note was last updated": read the diff of the covered files
     since that date and bring the note in line with the code.
4. Look for what lint cannot see.
   - `python3 tools/kb.py find --status draft`: finish each draft or remove it.
   - `python3 tools/kb.py find --status superseded`: check each one points at its replacement
     and that nothing but history still links to it (`python3 tools/kb.py links <id>`).
   - Notes that say the same thing twice. Keep one and supersede the other.
   - Notes near the line limit or with "and" in the title. Split them.
   - Indexes that have grown past a screen. Split them by topic and link the new index from the
     entry note.
   - Gaps: things the project plainly has that no note describes. List them for the user; do
     not invent notes for things you have not checked.
5. Commit with `python3 tools/kb.py commit "<what the audit changed and why>"`.

## Check

Lint prints 0 errors, every remaining warning has been looked at and is either fixed or named in
your report with the reason it stays, and the two `--version` commands print the same version.
