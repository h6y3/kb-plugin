# Security

## Reporting a problem

Please report a security problem privately through
[GitHub security advisories](https://github.com/h6y3/kb-plugin/security/advisories/new), not in a
public issue. You should get an answer within a week.

## What this project does on your machine

- `tool/kb.py` reads and writes files inside the knowledge base folder, and `AGENTS.md` and
  `CLAUDE.md` at the top of the project. It runs `git` in that project. `commit` pushes only when
  `kb.toml` sets `[git] mode = "push"`. It makes no network calls of its own.
- The plugin hooks run `python3` on two scripts in `hooks/`. They read `kb.toml` and run the
  linter. They do not send anything anywhere.

## The secret scan is a backstop

The linter rejects lines that look like tokens, passwords and private keys. It works by pattern,
so it can miss a secret and it can flag something harmless. Do not rely on it as the only thing
keeping secrets out of your notes.
