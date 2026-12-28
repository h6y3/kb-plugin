---
id: component-agent-integrations
title: The skills, hooks and pi extension
type: component
status: current
created: 2026-12-26
updated: 2026-12-28
tags: [claude-code, pi, skills, hooks]
covers: [skills/, hooks/, extensions/, .claude-plugin/, package.json]
---
# The skills, hooks and pi extension

These make an agent notice a knowledge base and use it well. They add no rules; they run
[[component-tool]].

- `skills/` holds four skills in the Agent Skills format, which Claude Code and pi both load:
  `kb-init`, `kb-note`, `kb-ask` and `kb-audit`. They refer to the plugin's files by a path
  relative to the skill folder, because that works in both agents. `kb-audit` also checks notes
  against the real thing and tests them on a fresh reader, which lint cannot do.
- `hooks/session_start.py` prints a short message when the working folder holds a knowledge base.
  `hooks/after_edit.py` lints after a note is edited and reports errors in that note only, since a
  half-written set of notes always has errors elsewhere.
- Both scripts take the hook's JSON on stdin, which is how Claude Code calls them through
  `hooks/hooks.json`, or a path as an argument, which is how `extensions/kb.ts` calls them in pi.
- `.claude-plugin/` makes the repo a Claude Code plugin and a one-plugin marketplace.
  `package.json` makes it a pi package.

`.claude-plugin/plugin.json` has no version on purpose. Claude Code then treats each commit as a
new version, so `claude plugin update` always picks up the latest. See [[howto-release]].

## Related

- [[overview-how-the-parts-fit]] why this layer is optional
- [[decision-copy-the-tool-into-each-knowledge-base]] what people without these still get
