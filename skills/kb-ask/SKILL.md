---
name: kb-ask
description: Answer a question from a knowledge base that has a kb.toml, and say which notes the answer came from. Use when the user asks what is known, how something is set up, why something was decided or how to do a job, and the project has a knowledge base that may hold the answer.
---

# Answer from a knowledge base

Find the folder that holds `kb.toml`. Run the commands below from that folder.

## Steps

1. Search two ways, because either one alone misses notes.
   - By words: `python3 tools/kb.py find "<words>"`, with a few different words for the same
     thing. Narrow with `--type`, `--tag` or `--status current`.
   - By structure: open the entry note named in `kb.toml` (`start-here` unless changed), then the
     topic index that fits, and follow the links.
2. Read the notes you found in full. They are short. Then follow their `Related` links one step,
   and run `python3 tools/kb.py links <id>` to see which notes point at them; a decision note
   often explains a reference note.
3. Weigh what you read before you repeat it.
   - A `superseded` note is history. Follow its pointer to the note that replaced it.
   - A `draft` note is unverified. Say so.
   - Look at `updated` and at any "checked on" date. If the fact can go stale and is cheap to
     check, check it against the real thing before you answer.
   - If a note has `covers:` and lint warns that those files changed after the note, read the
     code and trust the code.
4. Answer the question directly, then name the notes it came from by id, like `[[deploy-runbook]]`.
   Keep what the notes say apart from what you checked or inferred yourself.
5. If the knowledge base does not hold the answer, say that plainly. Do not fill the gap from
   general knowledge without saying which part is which.
6. If you had to find the answer elsewhere, or found a note that is wrong, offer to fix the
   knowledge base with the kb-note skill, so the next reader gets it.

## Check

Every claim in the answer either names a note id or is marked as something you checked or
inferred in this session.
