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
   in `<plugin>/profiles/`, and bring the settings across. `kb.toml` never changes by itself, so
   also look there for new settings that lint does not ask for, such as `review_days`.
2. Run `python3 tools/kb.py lint`. Fix every error. Errors are mechanical: broken links, missing
   sections, orphans, a secret that slipped in.
3. Go through the warnings. They are where the knowledge has gone wrong, not the format.
   - "last updated N days ago": check the note against the real thing. If it still holds, change
     `updated`. If not, fix it or supersede it.
   - "changed on DATE, after this note was last updated": read the diff of the covered files
     since that date and bring the note in line with the code.
4. Compare the notes with the real thing. Lint knows only dates and covered files, so a note about
   a machine, a service or an outside system can be wrong without a warning.
   - Assume each note is out of date. For every address, name, port, path, version and command in
     it, look at the live system, the code or the source, with commands that only read.
   - Look from the other side too: list what is really there, and find what no note names.
   - Correct what is wrong. Set `updated` only on notes you checked, and say in the note what you
     checked and when.
   - Mark a fact you could not check as not checked. Do not repeat it as true, and do not run a
     step that changes something only to test a note.
5. Look for what lint cannot see.
   - `python3 tools/kb.py find --status draft`: finish each draft or remove it.
   - `python3 tools/kb.py find --status superseded`: check each one points at its replacement
     and that nothing but history still links to it (`python3 tools/kb.py links <id>`).
   - Notes that say the same thing twice. Keep one and supersede the other.
   - Notes near the line limit or with "and" in the title. Split them.
   - Indexes that have grown past a screen. Split them by topic and link the new index from the
     entry note.
   - Gaps: things the project plainly has that no note describes. List them for the user; do
     not invent notes for things you have not checked.
6. Test the notes on a fresh reader. Write about ten questions a newcomer would really ask, and
   give them to an agent that has not seen your work and may read only this folder. Ask for the
   notes it used, and for contradictions and unclear sentences. If you cannot start another agent,
   answer from the notes alone and say so in the report. Compare the answers with what you saw in
   step 4, and fix the notes where an answer was wrong, missing or hard to find.
7. Run `python3 tools/kb.py commit "<what the audit changed and why>" --dry-run` and read the list
   of files. If it is right, run the same command without `--dry-run`. Where the folder is not a git
   checkout, tell the user where the commit has to be made.

## Check

Lint prints 0 errors, every remaining warning has been looked at and is either fixed or named in
your report with the reason it stays, and the two `--version` commands print the same version. The
fresh reader's answers match the real thing. The report names what could not be checked.
