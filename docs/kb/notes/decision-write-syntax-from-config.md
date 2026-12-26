---
id: decision-write-syntax-from-config
title: Write SYNTAX.md from kb.toml
type: decision
status: current
created: 2026-12-26
updated: 2026-12-26
tags: [decision, docs]
---
# Write SYNTAX.md from kb.toml

## Context

Agents follow the rules they are told, and the linter enforces the rules it is coded with. When
the two were written separately, by hand, they could drift, and an agent would be told one thing
and failed for another. With rules now different in every knowledge base, a single hand-written
rules file is not possible at all.

## Decision

`kb.toml` is the only place rules are set. `python3 tools/kb.py syntax` writes `SYNTAX.md` from
it, and `lint` fails when `SYNTAX.md` is not exactly what the tool would write. Rules that only
this knowledge base has, which the tool cannot enforce, go in the `local_rules` setting and are
added at the end of the file.

## Consequences

- Nobody edits `SYNTAX.md` by hand. A hand edit fails lint.
- A change to the wording in `render_syntax` in [[component-tool]] makes every existing
  `SYNTAX.md` out of date, so updating the tool always ends with running `syntax`.
- The text has to read well for any set of note types, so it cannot use examples from one field.

## Related

- [[component-presets]] where the rules start
- [[howto-add-a-lint-rule]] the steps that keep the two in step
