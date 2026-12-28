---
id: component-presets
title: The presets in profiles/
type: component
status: current
created: 2026-12-26
updated: 2026-12-28
tags: [presets, config]
covers: [profiles/]
---
# The presets in profiles/

Each file in `profiles/` is a complete `kb.toml` with `{name}` and `{purpose}` left for `init` to
fill in. There are five: `general`, `operations`, `manual`, `codebase` and `commonplace`.

A preset sets the note types with their required sections and extra front matter keys, how strict
the link rules are, the style rules, and whether `commit` pushes. After `init` the file belongs to
the knowledge base, and its owner changes it freely. The tool never reads `profiles/` again.

`operations` asks for a new check of `reference` and `runbook` notes after 60 days, sooner than the
other presets, because a machine can change while its note stays the same.

Keep top level settings above the first `[table]` line in a preset. In TOML a key written after a
table header belongs to that table, and [[component-tool]] rejects it as an unknown setting.

A new preset needs no code. Add the file, and the test that runs `init` for every preset covers
it. Then add it to the tables in `README.md` and `skills/kb-init/SKILL.md`.

## Related

- [[component-tool]] reads these files
- [[component-agent-integrations]] the `kb-init` skill lists the presets for the user
