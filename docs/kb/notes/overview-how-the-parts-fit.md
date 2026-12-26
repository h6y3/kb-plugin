---
id: overview-how-the-parts-fit
title: How the parts fit together
type: overview
status: current
created: 2026-12-26
updated: 2026-12-26
tags: [architecture, overview]
---
# How the parts fit together

A knowledge base is a folder with four things in it: `kb.toml` holds its rules, `SYNTAX.md` states
those rules in words, `tools/kb.py` enforces them, and `notes/` holds the notes. Nothing outside
that folder is needed to read it, change it or check it.

This repo makes those folders and keeps them healthy. It has three layers, and each one works
without the layers after it.

1. The tool, [[component-tool]]. It is one Python file. `init` copies it into a new knowledge
   base, and from then on the copy is what runs.
2. The presets, [[component-presets]]. Each is a `kb.toml` to start from. `init` copies one in.
3. The agent integrations, [[component-agent-integrations]]. They make Claude Code and pi notice a
   knowledge base and know how to use it. They call the tool; they hold no rules of their own.

Someone who clones a project and has none of this installed still gets layer 1 and the rules,
because they travel with the project. The reason is in
[[decision-copy-the-tool-into-each-knowledge-base]].

## Related

- [[start-here]] the entry point
- [[decision-write-syntax-from-config]] how the rules reach the reader
