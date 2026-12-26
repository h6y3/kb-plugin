---
id: howto-release
title: Release a new version
type: howto
status: current
created: 2026-12-26
updated: 2026-12-26
tags: [howto, release]
---
# Release a new version

## Steps

1. Change `VERSION` in `tool/kb.py` and the `version` in `package.json` to the same number. A test
   fails if they differ.
2. Add a section for that version to `CHANGELOG.md`, with the date and what changed for users.
3. Copy the tool into this knowledge base, as in [[howto-add-a-lint-rule]].
4. Commit, push to `main`, and wait for the test workflow to pass.
5. Tag the commit `v<version>` and push the tag. pi users who pin a tag get exactly that version.

Claude Code users get the change with `claude plugin marketplace update kb-plugin` and
`claude plugin update kb@kb-plugin`. pi users get it with `pi update`. Each knowledge base then
needs its own copy refreshed, which the `kb-audit` skill does; see
[[decision-copy-the-tool-into-each-knowledge-base]].

## Check

`python3 tool/kb.py --version` prints the new number, and the tag shows on GitHub with a green
test run.

## Related

- [[component-agent-integrations]] how the two agents pick up a new version
