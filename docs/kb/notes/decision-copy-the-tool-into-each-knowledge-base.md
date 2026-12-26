---
id: decision-copy-the-tool-into-each-knowledge-base
title: Copy the tool into each knowledge base
type: decision
status: current
created: 2026-12-26
updated: 2026-12-26
tags: [decision, distribution]
---
# Copy the tool into each knowledge base

## Context

A knowledge base is shared. It sits in a project that other people clone, or in a folder that is
synced to other machines, and it is edited by several different coding agents. Most of those
readers will not have this plugin installed, and some cannot install it.

## Decision

`init` copies `tool/kb.py` into the knowledge base as `tools/kb.py`, and writes the rules beside it
as `kb.toml` and `SYNTAX.md`. It also writes a `README.md` in the folder and a pointer in the
project's `AGENTS.md` and `CLAUDE.md`. The plugin is a convenience on top.

We rejected keeping the tool only in the plugin, because then a note could be checked only where
the plugin is installed. We rejected publishing the tool as a package to install, because that is
one more thing every reader and every CI job has to set up.

## Consequences

- [[component-tool]] has to stay one file with no dependencies and run on old Pythons.
- Copies fall behind. The session start message says when a copy is older than the plugin's, and
  the `kb-audit` skill updates it.
- A knowledge base keeps working if this repo goes away.

## Related

- [[overview-how-the-parts-fit]] the layers this decision produces
- [[component-agent-integrations]] the optional layer
