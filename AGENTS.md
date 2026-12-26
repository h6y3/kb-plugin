<!-- kb:start -->
## Knowledge base

This project keeps what it knows in `docs/kb/`, as small Markdown notes that link to each other.
A link written `[[some-id]]` means the file `docs/kb/notes/some-id.md`.

- Before you answer a question about this project, look there. Start at `docs/kb/notes/start-here.md`
  and follow the links, or run `python3 docs/kb/tools/kb.py find "words"`.
- Before you add or change a note, read `docs/kb/SYNTAX.md`. Afterwards run
  `python3 docs/kb/tools/kb.py lint` and fix every error.
- When you learn something the next reader will need, such as a decision, a fix or a checked
  fact, write it down as a note.

The tool needs Python 3.9 or newer and nothing else. No plugin has to be installed.
<!-- kb:end -->
