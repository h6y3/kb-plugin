---
name: kb-note
description: Add or change notes in a knowledge base that has a kb.toml. Use when the user says to write something down, record a decision, document how something works, save a quote or an idea, update a note, or when a session has settled a fact, a fix or a procedure that should outlive it.
---

# Write to a knowledge base

Find the knowledge base first: the folder that holds `kb.toml`, in the project or above the
current folder. If there is none, use the kb-init skill. Run the commands below from that folder.

## Steps

1. Read `SYNTAX.md`. It is written from this knowledge base's own rules, so it is the authority
   on note types, required sections and extra front matter keys. Do not rely on memory of another
   knowledge base.
2. Search before you write: `python3 tools/kb.py find "<words>"`. If a note already makes the
   point, change that note and set its `updated` date. Do not write a second note that says the
   same thing.
3. Split what you have into one idea per note. A machine, a decision, a procedure and a fact are
   four notes that link to each other.
4. Start each new note with `python3 tools/kb.py new TYPE ID "Title" --tags a,b`. The id is
   permanent once other notes link to it, so name the thing, not the moment: `decision-use-postgres`, not
   `notes-from-tuesday`.
5. Write the body in plain, full sentences for a reader with no memory of this session. Say what
   is true now, how it was checked and on what date. Keep secret values out; write where the
   secret lives.
6. Link it in both directions. Link out where it helps the reader and say why. Add a line for the
   new note to the index it belongs to, or to its closest related note.
7. Set `status: current` once the note is true and checked. Leave `draft` on anything you could
   not verify, and say in the note what is unverified.
8. To replace a note, write the new one, set the old one to `superseded`, and put
   `Superseded by [[new-id]].` under its heading. Do not delete or rename a note that is linked.
9. Run `python3 tools/kb.py lint` and fix every error. Read the warnings; fix the ones that apply.
10. Commit with `python3 tools/kb.py commit "<what changed and why>"` unless `SYNTAX.md` says this
    knowledge base is not committed by the tool.

## What is worth a note

Write down what the next reader could not work out from the code or the thing itself: why a
choice was made and what was rejected, a procedure that took effort to get right, a fact that was
checked, a fault and its cause. Skip what is obvious from reading the source, and skip a diary of
what was done today.

## Check

Lint prints 0 errors, every new note is reachable from the entry note, and
`python3 tools/kb.py links <id>` shows at least one note linking to each new note.
