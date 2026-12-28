#!/usr/bin/env python3
"""Knowledge base tool. The rules for a knowledge base come from its kb.toml.

Usage: python3 tools/kb.py [--kb DIR] <command>
  lint                              check every note (the default command)
  syntax                            rewrite SYNTAX.md from kb.toml
  new TYPE ID TITLE [--tags a,b]    start a note with the right front matter and sections
  find [TEXT] [--type T] [--tag T] [--status S]
  links ID                          show what a note links to and what links to it
  commit MESSAGE [--dry-run]        lint, list the files, then commit (and push if kb.toml says so)
  agents                            point AGENTS.md and CLAUDE.md at this knowledge base
  init DIR --profile FILE [--name N] [--purpose P] [--no-agents]
"""
import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

VERSION = "1.1.0"
HOME_URL = "https://github.com/h6y3/kb-plugin"
BLOCK_START, BLOCK_END = "<!-- kb:start -->", "<!-- kb:end -->"

BASE_KEYS = ["id", "title", "type", "status", "created", "updated", "tags"]
STATUSES = ["draft", "current", "superseded"]
LEVELS = {"error", "warn", "off"}
GIT_MODES = {"push", "commit", "off"}
DEFAULTS = {
    "name": "Knowledge base",
    "purpose": "",
    "local_rules": "",
    "notes_dir": "notes",
    "entry": "start-here",
    "max_lines": 120,
    "extra_keys": [],
    "tags": {"min": 2, "max": 5},
    "links": {"links_out": "error", "orphans": "error", "unreachable": "error"},
    "style": {"dashes": "error", "banned_words": []},
    "secrets": {"scan": True},
    "git": {"mode": "commit"},
    "types": {},
}
TYPE_DEFAULTS = {"description": "", "sections": [], "keys": [], "hub": False, "review_days": 0}

ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
KEY_RE = re.compile(r"^([a-z][a-z0-9_-]*):\s*(.*)$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
LIST_RE = re.compile(r"^\[(.*)\]$")
WIKI_RE = re.compile(r"\[\[([^\]\n]*)\]\]")
MDLINK_RE = re.compile(r"(?<!!)\[[^\]\n]*\]\(([^)\s]+)\)")
FENCE_RE = re.compile(r"^\s*(```|~~~)")
DASH_RE = re.compile("[\u2013\u2014]")
SECRET_RES = [
    (re.compile(r"\b[0-9a-fA-F]{56,}\b"), "long hex string that looks like a token"),
    (re.compile(r"(?<![A-Za-z0-9+/])(?=[A-Za-z0-9+/]*[0-9])(?=[A-Za-z0-9+/]*[a-z])(?=[A-Za-z0-9+/]*[A-Z])[A-Za-z0-9+/]{40,}={0,2}"), "long random-looking string"),
    (re.compile(r"Bearer\s+(?![<$\[{])[A-Za-z0-9._~+/-]{12,}"), "bearer token value"),
    (re.compile(r"(?i)\b(password|passwd|secret|api[_-]?key|token)\b\s*[:=]\s*[\"']?(?![<$\[{*]|\s)[^\s\"']{8,}"), "secret-like assignment"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "private key block"),
]


class ConfigError(Exception):
    pass


class Report:
    def __init__(self):
        self.errors = []
        self.warnings = []

    def err(self, f, n, msg):
        self.errors.append(f"{f}:{n}: error: {msg}")

    def warn(self, f, n, msg):
        self.warnings.append(f"{f}:{n}: warning: {msg}")

    def at(self, level, f, n, msg):
        if level == "error":
            self.err(f, n, msg)
        elif level == "warn":
            self.warn(f, n, msg)


def parse_toml(text):
    try:
        import tomllib
    except ImportError:
        return parse_toml_subset(text)
    return tomllib.loads(text)


def parse_toml_subset(text):
    """Read the part of TOML that kb.toml uses, for Python older than 3.11, which has no tomllib."""
    root = {}
    table = root
    lines = text.split("\n")
    i = 0
    while i < len(lines):
        ln = lines[i].strip()
        i += 1
        if not ln or ln.startswith("#"):
            continue
        m = re.match(r"^\[([A-Za-z0-9_.-]+)\]$", ln)
        if m:
            table = root
            for part in m.group(1).split("."):
                table = table.setdefault(part, {})
            continue
        m = re.match(r"^([A-Za-z0-9_-]+)\s*=\s*(.*)$", ln)
        if not m:
            raise ValueError(f"line {i}: cannot read {ln!r}; this Python is older than 3.11 and reads simple kb.toml files only")
        key, val = m.group(1), m.group(2)
        try:
            if val.startswith('"""'):
                buf = val[3:]
                while '"""' not in buf:
                    buf += "\n" + lines[i]
                    i += 1
                body = buf[:buf.index('"""')]
                table[key] = (body[1:] if body.startswith("\n") else body).replace('\\"', '"').replace("\\\\", "\\")
            elif val.startswith("["):
                buf = val
                while buf.count("[") > buf.count("]"):
                    buf += " " + lines[i].split(" #")[0].strip()
                    i += 1
                table[key] = json.loads(re.sub(r",\s*\]", "]", buf))
            else:
                table[key] = json.loads(val)
        except (ValueError, IndexError):
            raise ValueError(f"line {i}: cannot read the value of {key}; this Python is older than 3.11 and reads simple kb.toml files only")
    return root


def load_config(kb):
    path = kb / "kb.toml"
    if not path.exists():
        raise ConfigError(f"no kb.toml in {kb}; this folder is not a knowledge base")
    try:
        raw = parse_toml(path.read_text(encoding="utf-8"))
    except ValueError as e:
        raise ConfigError(f"kb.toml: {e}")
    for where, got, known in [("", raw, {**DEFAULTS, "profile": ""}),
                              *[(f"{k}.", raw.get(k, {}), DEFAULTS[k]) for k in ("tags", "links", "style", "secrets", "git")],
                              *[(f"types.{n}.", t, TYPE_DEFAULTS) for n, t in raw.get("types", {}).items()]]:
        for k in got:
            if k not in known:
                raise ConfigError(f"kb.toml: unknown setting {where}{k}")
    cfg = {}
    for k, v in DEFAULTS.items():
        cfg[k] = {**v, **raw.get(k, {})} if isinstance(v, dict) and k != "types" else raw.get(k, v)
    cfg["types"] = {name: {**TYPE_DEFAULTS, **t} for name, t in raw.get("types", {}).items()}
    if not cfg["types"]:
        raise ConfigError("kb.toml: define at least one note type under [types.<name>]")
    hubs = [n for n, t in cfg["types"].items() if t["hub"]]
    if not hubs:
        raise ConfigError("kb.toml: one note type must have hub = true, so the entry note has a type")
    cfg["hub"] = hubs[0]
    for k, v in cfg["links"].items():
        if v not in LEVELS:
            raise ConfigError(f"kb.toml: links.{k} must be error, warn or off")
    if cfg["style"]["dashes"] not in LEVELS:
        raise ConfigError("kb.toml: style.dashes must be error, warn or off")
    if cfg["git"]["mode"] not in GIT_MODES:
        raise ConfigError("kb.toml: git.mode must be push, commit or off")
    cfg["allowed_extra"] = set(cfg["extra_keys"]) | {k for t in cfg["types"].values() for k in t["keys"]}
    words = cfg["style"]["banned_words"]
    cfg["banned_re"] = re.compile(r"\b(" + "|".join(re.escape(w) for w in words) + r")\b", re.I) if words else None
    return cfg


def find_kb(explicit):
    if explicit:
        return Path(explicit).resolve()
    own = Path(__file__).resolve().parent.parent
    if (own / "kb.toml").exists():
        return own
    here = Path.cwd().resolve()
    for d in [here, *here.parents]:
        if (d / "kb.toml").exists():
            return d
    raise ConfigError("no kb.toml here or in any folder above; pass --kb DIR")


def git(cwd, *args):
    try:
        r = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True)
    except FileNotFoundError:
        return 1, ""
    return r.returncode, (r.stdout if r.returncode == 0 else r.stderr).strip()


def split_front_matter(lines):
    if not lines or lines[0].strip() != "---":
        return None, 0
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return lines[1:i], i + 1
    return None, 0


def read_meta(lines):
    fm, _ = split_front_matter(lines)
    meta = {}
    for ln in fm or []:
        m = KEY_RE.match(ln)
        if m:
            meta[m.group(1)] = m.group(2).strip()
    return meta


def list_items(value):
    m = LIST_RE.match(value or "")
    return [t.strip() for t in m.group(1).split(",") if t.strip()] if m else None


def strip_code(lines):
    """Return (text per line with code removed, in_fence flag per line)."""
    out, fenced, inside = [], [], False
    for ln in lines:
        if FENCE_RE.match(ln):
            inside = not inside
            out.append("")
            fenced.append(True)
            continue
        if inside:
            out.append("")
            fenced.append(True)
            continue
        out.append(re.sub(r"`[^`\n]*`", "", ln))
        fenced.append(False)
    return out, fenced


def note_files(kb, cfg):
    d = kb / cfg["notes_dir"]
    return sorted(f for f in d.iterdir() if f.is_file() and f.suffix == ".md") if d.is_dir() else []


def wiki_links(lines):
    clean, _ = strip_code(lines)
    return [(i, m.group(1).strip()) for i, ln in enumerate(clean, start=1) for m in WIKI_RE.finditer(ln)]


def lint_note(path, lines, ids, rep, links_out, cfg, project):
    name, stem = path.name, path.stem
    types = cfg["types"]
    if not ID_RE.match(stem):
        rep.err(name, 1, "file name must be lowercase words joined by hyphens, a-z 0-9 and -")
    if cfg["max_lines"] and len(lines) > cfg["max_lines"]:
        rep.err(name, len(lines), f"note has {len(lines)} lines, the limit is {cfg['max_lines']}; split it into two notes")

    fm, body_start = split_front_matter(lines)
    meta = {}
    if fm is None:
        rep.err(name, 1, "missing front matter block (--- ... ---) at the top")
    else:
        keys = []
        for i, ln in enumerate(fm, start=2):
            m = KEY_RE.match(ln)
            if not m:
                rep.err(name, i, f"front matter line is not 'key: value': {ln!r}")
                continue
            if m.group(1) in meta:
                rep.err(name, i, f"front matter key {m.group(1)!r} appears twice")
            keys.append(m.group(1))
            meta[m.group(1)] = m.group(2).strip()
        if keys[:len(BASE_KEYS)] != BASE_KEYS:
            rep.err(name, 1, f"front matter must start with {', '.join(BASE_KEYS)} in that order, found {', '.join(keys) or 'none'}")
        for k in keys[len(BASE_KEYS):]:
            if k not in BASE_KEYS and k not in cfg["allowed_extra"]:
                rep.err(name, 1, f"front matter key {k!r} is not allowed here; kb.toml lists the extra keys")
        if meta.get("id") is not None and meta["id"] != stem:
            rep.err(name, 2, f"id {meta['id']!r} must equal the file name {stem!r}")
        if meta.get("type") not in types:
            rep.err(name, 1, f"type must be one of {', '.join(sorted(types))}")
        else:
            for k in types[meta["type"]]["keys"]:
                if not meta.get(k):
                    rep.err(name, 1, f"{meta['type']} note needs a '{k}:' line with a value in the front matter")
        if meta.get("status") not in STATUSES:
            rep.err(name, 1, f"status must be one of {', '.join(sorted(STATUSES))}")
        dates = {}
        for k in ("created", "updated"):
            v = meta.get(k, "")
            if not DATE_RE.match(v):
                rep.err(name, 1, f"{k} must be YYYY-MM-DD")
                continue
            try:
                dates[k] = datetime.date.fromisoformat(v)
            except ValueError:
                rep.err(name, 1, f"{k} is not a real date: {v}")
        if len(dates) == 2:
            today = datetime.date.today()
            if dates["updated"] < dates["created"]:
                rep.err(name, 1, "updated is before created")
            if dates["updated"] > today:
                rep.warn(name, 1, "updated is in the future")
            days = types.get(meta.get("type"), {}).get("review_days", 0)
            age = (today - dates["updated"]).days
            if days and meta.get("status") == "current" and age > days:
                rep.warn(name, 1, f"last updated {age} days ago and {meta['type']} notes are checked every {days} days; "
                                  "check it against reality, then change updated")
        items = list_items(meta.get("tags", ""))
        if items is None:
            rep.err(name, 1, "tags must be a list like [one, two]")
        else:
            lo, hi = cfg["tags"]["min"], cfg["tags"]["max"]
            if not lo <= len(items) <= hi:
                rep.err(name, 1, f"use {lo} to {hi} tags, found {len(items)}")
            for t in items:
                if not ID_RE.match(t):
                    rep.err(name, 1, f"tag {t!r} must be lowercase words with hyphens")
        if "covers" in meta:
            lint_covers(name, meta, dates.get("updated"), rep, project)

    rest = lines[body_start:]
    first = next(((i, ln) for i, ln in enumerate(rest) if ln.strip()), None)
    if first is None or not first[1].startswith("# "):
        rep.err(name, body_start + 1, "the first thing after the front matter must be '# <title>'")
    else:
        h1 = first[1][2:].strip()
        if meta.get("title") is not None and meta["title"] != h1:
            rep.err(name, body_start + first[0] + 1, f"heading {h1!r} must equal the title {meta['title']!r}")
        if len(h1) > 80:
            rep.warn(name, body_start + first[0] + 1, "title is longer than 80 characters")

    if meta.get("status") == "superseded":
        if not any(re.match(r"^Superseded by \[\[[a-z0-9-]+\]\]\.\s*$", ln) for ln in rest[:6]):
            rep.err(name, body_start + 1, "superseded note needs the line 'Superseded by [[new-id]].' right after the heading")

    clean, fenced = strip_code(lines)
    headings = {m.group(1).strip() for ln, f in zip(lines, fenced) if not f
                for m in [re.match(r"^##\s+(.*)$", ln)] if m}
    for sec in types.get(meta.get("type"), {}).get("sections", []):
        if sec not in headings:
            rep.err(name, len(lines), f"{meta['type']} note needs a '## {sec}' section")

    for i, ln in enumerate(clean, start=1):
        for m in WIKI_RE.finditer(ln):
            target = m.group(1).strip()
            if target not in ids:
                rep.err(name, i, f"broken link [[{target}]]: no note with that id")
            elif target == stem:
                rep.warn(name, i, "note links to itself")
            else:
                links_out.setdefault(stem, set()).add(target)
        for m in MDLINK_RE.finditer(ln):
            href = m.group(1)
            if re.match(r"^[a-z][a-z0-9+.-]*:", href, re.I) or href.startswith("#"):
                continue
            if not (path.parent / href.split("#")[0]).resolve().exists():
                rep.err(name, i, f"broken link to file {href}")

    for i, ln in enumerate(lines, start=1):
        if DASH_RE.search(ln):
            rep.at(cfg["style"]["dashes"], name, i, "em dash or en dash; use a comma, a semicolon or two sentences")
        if cfg["secrets"]["scan"]:
            for rx, what in SECRET_RES:
                if rx.search(ln):
                    rep.err(name, i, f"possible secret ({what}); write where it lives, never the value")
                    break
        m = cfg["banned_re"].search(ln) if cfg["banned_re"] else None
        if m:
            rep.warn(name, i, f"avoid the word {m.group(1)!r}")
    return meta


def lint_covers(name, meta, updated, rep, project):
    """covers lists the files a note describes, so the note can be flagged when they change."""
    paths = list_items(meta["covers"])
    if not paths:
        rep.err(name, 1, "covers must be a list of paths like [src/app.py, src/db/]")
        return
    root, is_git = project
    for p in paths:
        if not (root / p).exists():
            rep.err(name, 1, f"covers path {p} does not exist under {root}")
            continue
        if is_git and updated:
            code, out = git(root, "log", "-1", "--format=%cs", "--", p)
            if code == 0 and DATE_RE.match(out) and out > updated.isoformat():
                rep.warn(name, 1, f"{p} changed on {out}, after this note was last updated; check the note still matches")


def render_syntax(cfg):
    types, links, style, tags = cfg["types"], cfg["links"], cfg["style"], cfg["tags"]
    hub, entry, nd = cfg["hub"], cfg["entry"], cfg["notes_dir"]
    example = next((n for n, t in types.items() if not t["hub"]), hub)
    must = {"error": "must", "warn": "should"}
    o = [f"# {cfg['name']}: syntax", "",
         "This file is written by `tools/kb.py syntax` from `kb.toml`. To change a rule, change `kb.toml`",
         "and run that command again. Do not edit this file by hand; the linter rejects a copy that does",
         "not match.", "",
         "Read this before you add or change a note. The linter enforces it. Run `python3 tools/kb.py lint`",
         "from this folder and fix every error before you finish.", ""]
    if cfg["purpose"].strip():
        o += [cfg["purpose"].strip(), ""]
    o += ["## Layout", "",
          "    kb.toml            the rules for this knowledge base",
          "    SYNTAX.md          this file",
          "    tools/kb.py        the linter and helper commands",
          f"    {nd + '/':<18} every note, flat, one .md file each", "",
          "Notes are flat. Structure comes from links and from index notes, never from folders.", "",
          "## One idea per note", "",
          "A note makes one point that can be understood alone. If you need \"and\" in the title, write two",
          "notes and link them. Write full sentences in plain words, the way you would explain it to a",
          "teammate. State facts that were checked, and say when they were checked."
          + (f" A note has at most {cfg['max_lines']} lines." if cfg["max_lines"] else "")]
    o += ["", "## File name and id", "",
          "The file name is the id: `lowercase-words-joined-by-hyphens.md`, using only `a-z`, `0-9` and `-`.",
          "The id never changes after the note is linked from another note, so choose it carefully. Rename a",
          "note by creating the new one, marking the old one `superseded`, and linking the two.", "",
          "## Front matter", "",
          "Every note starts with this block, with these keys in this order:", "",
          "    ---", "    id: example-note", "    title: A short title that says the point",
          f"    type: {example}", "    status: current", "    created: 2026-01-31", "    updated: 2026-01-31",
          "    tags: [one-tag, another-tag]", "    ---", "",
          "- `id` equals the file name without `.md`.",
          "- `title` is the same text as the first heading, `# <title>`, directly after the block.",
          "- `type` is one of:"]
    o += [f"  - `{n}`: {t['description']}" for n, t in types.items()]
    o += ["- `status` is one of `draft`, `current`, `superseded`.",
          "- `created` and `updated` are `YYYY-MM-DD`, and `updated` is not before `created`. Change `updated`",
          "  whenever the note changes or is checked again against reality.",
          f"- `tags` is a list of lowercase words with hyphens. Use {tags['min']} to {tags['max']}."]
    if cfg["allowed_extra"]:
        o += ["", "Extra keys go after `tags`, one per line:", ""]
        for k in sorted(cfg["allowed_extra"]):
            need = [n for n, t in types.items() if k in t["keys"]]
            who = f"required on {', '.join(f'`{n}`' for n in need)} notes" if need else "optional"
            what = ("a list of the files or folders the note describes, as paths from the top of the project, "
                    "like `[src/app.py, src/db/]`. The linter checks they exist and warns when one changed in git "
                    "after `updated`") if k == "covers" else "free text"
            o += [f"- `{k}`: {who}; {what}."]
    reviewed = [(n, t["review_days"]) for n, t in types.items() if t["review_days"]]
    if reviewed:
        o += ["", "Some notes go out of date. The linter warns when a `current` note of these types has not been",
              "updated for longer than this: " + ", ".join(f"`{n}` {d} days" for n, d in reviewed) + "."]
    o += ["", "## Body", "", "After the heading, write the note. Required sections by type:", "",
          "| Type | Required `##` sections |", "|---|---|"]
    for n, t in types.items():
        secs = ", ".join(f"`{s}`" for s in t["sections"]) or "none"
        o += [f"| `{n}` | {secs}{', but every line that lists a note links it' if t['hub'] else ''} |"]
    o += ["", "A note with status `superseded` has a line `Superseded by [[new-id]].` right after the heading.", "",
          "## Links", "",
          "Link to other notes with `[[id]]`, the id only, no `.md`, no path. Write the link where it helps",
          "the reader, and say why. A `Related` section lists the closest notes, one per line, each with a",
          "few words saying how it relates.", "",
          "- Every `[[id]]` must match a note that exists."]
    if links["links_out"] != "off":
        o += [f"- Every note except one of type `{hub}` {must[links['links_out']]} contain at least one link out."]
    if links["orphans"] != "off":
        o += [f"- Every note except `{entry}` {must[links['orphans']]} be linked from at least one other note."]
    if links["unreachable"] != "off":
        o += [f"- Every note {must[links['unreachable']]} be reachable from `{entry}` by following links."]
    o += ["- Links to the web are written as normal Markdown links. Links to other files by relative path",
          "  are checked too and must exist.", "",
          "## Entry points", "",
          f"`{entry}` is the note every reader opens first. Its type is `{hub}`, and it links to the `{hub}`",
          f"note of each topic. Add a new topic by writing its `{hub}` note and linking it from `{entry}`.", "",
          "## What never goes in a note", "",
          "- Secrets: tokens, passwords, API keys, private keys, one-time codes. Write where the secret",
          "  lives and how to rotate it, never the value."
          + (" The linter rejects long hex or base64 strings," if cfg["secrets"]["scan"] else ""),
          ]
    if cfg["secrets"]["scan"]:
        o += ["  `Bearer <value>`, `password:` followed by a value, and key blocks."]
    o += ["- Customer data or anything about a person that the next reader does not need.", "",
          "## Writing style", "",
          "- Plain words and full sentences. Normal connecting words."]
    if style["dashes"] != "off":
        o += ["- No em dashes or en dashes. Use a comma, a semicolon or two sentences."]
    if style["banned_words"]:
        o += ["- Avoid filler words and hype. The linter warns on the list in `kb.toml`."]
    o += ["- Do not bold every key term. Do not end with a summary that repeats the note.",
          "- Use code formatting for commands, paths, host names and values.", "",
          "## Commands", "",
          "Run these from this folder.", "",
          "- `python3 tools/kb.py lint` checks every note. Errors fail the run, warnings do not. Each line",
          "  is `file:line: message`.",
          "- `python3 tools/kb.py new TYPE ID \"Title\" --tags a,b` starts a note with the right front matter",
          "  and sections for its type.",
          "- `python3 tools/kb.py find TEXT --type T --tag T --status S` lists matching notes. Every part",
          "  is optional.",
          "- `python3 tools/kb.py links ID` shows what a note links to and what links to it.",
          "- `python3 tools/kb.py syntax` rewrites this file after `kb.toml` changes.",
          "- `python3 tools/kb.py agents` writes a short pointer to this knowledge base into the project's",
          "  `AGENTS.md` and `CLAUDE.md`, so any coding agent finds it.", "",
          "## Adding a note, step by step", "",
          f"1. Pick the id and check that `{nd}/<id>.md` does not exist. Search first with `find`, because",
          "   the point may already be written down.",
          "2. Run `new`, then write the body for the type.",
          f"3. Link out to at least one note, and link to the new note from a note of type `{hub}` or from",
          "   a closely related note.",
          "4. Set `status` to `current` once the note is true and checked.",
          "5. Run `python3 tools/kb.py lint`. Fix errors. Read the warnings and fix those that apply.",
          "6. If you changed an existing note, update its `updated` date.", "",
          "## Committing", ""]
    mode = cfg["git"]["mode"]
    if mode == "off":
        o += ["This knowledge base is not committed by the tool. Lint before you finish."]
    else:
        o += ["Anyone or any agent who changes anything here commits in the same sitting, so the history never",
              "falls behind the notes. Run `python3 tools/kb.py commit \"why the change was made\"`. It lints,",
              "refuses to commit if there are errors, and commits only the files of this knowledge base."
              + (" Then it pushes." if mode == "push" else ""),
              "Write the message for a reader years from now: say what changed and why, in plain words, with",
              "no mention of which tool or model wrote it."]
    if cfg["local_rules"].strip():
        o += ["", "## Rules for this knowledge base", "", cfg["local_rules"].strip()]
    return "\n".join(o) + "\n"


def run_lint(kb, cfg, out=print):
    notes_dir = kb / cfg["notes_dir"]
    rep = Report()
    syntax = kb / "SYNTAX.md"
    if not syntax.exists():
        rep.err("SYNTAX.md", 1, "missing; run 'python3 tools/kb.py syntax'")
    elif syntax.read_text(encoding="utf-8") != render_syntax(cfg):
        rep.err("SYNTAX.md", 1, "does not match kb.toml; run 'python3 tools/kb.py syntax'")
    if not notes_dir.is_dir():
        out(f"no notes directory at {notes_dir}")
        return 1
    for f in sorted(notes_dir.iterdir()):
        if f.is_dir():
            rep.err(f.name, 1, f"notes are flat; no folders inside {cfg['notes_dir']}/")
        elif f.suffix != ".md" and f.name != ".DS_Store":
            rep.err(f.name, 1, f"only .md files belong in {cfg['notes_dir']}/")
    notes = note_files(kb, cfg)
    ids = {f.stem for f in notes}
    code, top = git(kb, "rev-parse", "--show-toplevel")
    project = (Path(top), True) if code == 0 and top else (kb, False)
    links_out, metas = {}, {}
    for f in notes:
        lines = f.read_text(encoding="utf-8").split("\n")
        metas[f.stem] = lint_note(f, lines, ids, rep, links_out, cfg, project)

    entry = cfg["entry"]
    if entry not in ids:
        rep.err(f"{entry}.md", 1, "missing: the entry note every reader opens first")
    elif metas[entry].get("type") != cfg["hub"]:
        rep.err(f"{entry}.md", 1, f"the entry note must have type {cfg['hub']}")
    incoming = {i: set() for i in ids}
    for src, dsts in links_out.items():
        for d in dsts:
            incoming[d].add(src)
    for i in sorted(ids):
        is_hub = cfg["types"].get(metas[i].get("type"), {}).get("hub", False)
        if not is_hub and not links_out.get(i):
            rep.at(cfg["links"]["links_out"], f"{i}.md", 1, "no links out; link to at least one related note")
        if i != entry and not incoming[i]:
            rep.at(cfg["links"]["orphans"], f"{i}.md", 1,
                   "orphan: no other note links here; link it from an index or a related note")
    if entry in ids:
        seen, stack = {entry}, [entry]
        while stack:
            for d in links_out.get(stack.pop(), ()):
                if d not in seen:
                    seen.add(d)
                    stack.append(d)
        for i in sorted(ids - seen):
            rep.at(cfg["links"]["unreachable"], f"{i}.md", 1, f"not reachable from {entry} by following links")

    for line in rep.warnings + rep.errors:
        out(line)
    out(f"{len(notes)} notes, {len(rep.errors)} errors, {len(rep.warnings)} warnings")
    return 1 if rep.errors else 0


def cmd_syntax(kb, cfg, args):
    (kb / "SYNTAX.md").write_text(render_syntax(cfg), encoding="utf-8")
    print(f"wrote {kb / 'SYNTAX.md'}")
    return 0


def note_text(cfg, type_, id_, title, tags, status="draft", body=""):
    today = datetime.date.today().isoformat()
    t = cfg["types"][type_]
    head = [f"id: {id_}", f"title: {title}", f"type: {type_}", f"status: {status}",
            f"created: {today}", f"updated: {today}", f"tags: [{', '.join(tags)}]"]
    head += [f"{k}:" for k in t["keys"]]
    parts = ["---", *head, "---", f"# {title}", ""] + ([body] if body else [])
    for s in t["sections"]:
        parts += [f"## {s}", ""]
    return "\n".join(parts).rstrip("\n") + "\n"


def cmd_new(kb, cfg, args):
    if args.type not in cfg["types"]:
        print(f"type must be one of {', '.join(sorted(cfg['types']))}")
        return 2
    if not ID_RE.match(args.id):
        print("id must be lowercase words joined by hyphens, a-z 0-9 and -")
        return 2
    path = kb / cfg["notes_dir"] / f"{args.id}.md"
    if path.exists():
        print(f"{path} already exists; change that note or pick another id")
        return 1
    tags = [t.strip() for t in args.tags.split(",") if t.strip()]
    path.write_text(note_text(cfg, args.type, args.id, args.title, tags), encoding="utf-8")
    print(f"wrote {path} as a draft; write the body, link it, then run lint")
    return 0


def cmd_find(kb, cfg, args):
    needle = (args.text or "").lower()
    n = 0
    for f in note_files(kb, cfg):
        lines = f.read_text(encoding="utf-8").split("\n")
        meta = read_meta(lines)
        if args.type and meta.get("type") != args.type:
            continue
        if args.status and meta.get("status") != args.status:
            continue
        if args.tag and args.tag not in (list_items(meta.get("tags", "")) or []):
            continue
        hit = next((ln.strip() for ln in lines if needle in ln.lower()), None) if needle else ""
        if hit is None:
            continue
        n += 1
        print(f"{f.stem}  [{meta.get('type', '?')}, {meta.get('status', '?')}, {meta.get('updated', '?')}]  {meta.get('title', '')}")
        if hit and hit != f"title: {meta.get('title', '')}":
            print(f"    {hit[:160]}")
    print(f"{n} notes")
    return 0


def cmd_links(kb, cfg, args):
    files = {f.stem: f for f in note_files(kb, cfg)}
    if args.id not in files:
        print(f"no note with id {args.id}")
        return 1
    graph = {i: {t for _, t in wiki_links(f.read_text(encoding="utf-8").split("\n"))} for i, f in files.items()}
    title = lambda i: read_meta(files[i].read_text(encoding="utf-8").split("\n")).get("title", "") if i in files else "(missing)"
    print("links to:")
    for t in sorted(graph[args.id]):
        print(f"  {t}  {title(t)}")
    print("linked from:")
    for i in sorted(i for i, ts in graph.items() if args.id in ts):
        print(f"  {i}  {title(i)}")
    return 0


def pending_files(kb):
    """What a commit of this knowledge base would take, as (word, path from the top of the repo)."""
    code, out = git(kb, "status", "--porcelain", "-z", "--no-renames", "--untracked-files=all", "--", ".")
    if code != 0:
        return code, out
    files = []
    for entry in filter(None, out.split("\0")):
        state, path = entry.strip().split(None, 1)
        files.append(("deleted" if "D" in state else "new" if state[0] in "?A" else "changed", path))
    return 0, files


def cmd_commit(kb, cfg, args):
    mode = cfg["git"]["mode"]
    if mode == "off":
        print("git.mode is off in kb.toml, so there is nothing to commit; lint with 'python3 tools/kb.py lint'")
        return 1
    code, _ = git(kb, "rev-parse", "--show-toplevel")
    if code != 0:
        print("not a git checkout; make the commit on the machine that has the repo")
        return 1
    if run_lint(kb, cfg) != 0:
        print("lint errors; nothing committed")
        return 1
    code, files = pending_files(kb)
    if code != 0:
        print(files)
        return 1
    if not files:
        print("nothing to commit")
        return 0
    print("would commit:" if args.dry_run else "committing:")
    for word, path in files:
        print(f"  {word:<7}  {path}")
    if args.dry_run:
        print("dry run, nothing committed")
        return 0
    git(kb, "add", "-A", "--", ".")
    if git(kb, "diff", "--cached", "--quiet", "--", ".")[0] == 0:
        print("nothing to commit")
        return 0
    code, out = git(kb, "commit", "-q", "-m", args.message, "--", ".")
    if code != 0:
        print(out)
        return 1
    if mode == "push":
        code, out = git(kb, "push", "-q", "origin", "HEAD")
        if code != 0:
            print(f"committed, but the push failed: {out}")
            return 1
    print(git(kb, "log", "--oneline", "-1")[1])
    return 0


def project_root(kb):
    code, top = git(kb, "rev-parse", "--show-toplevel")
    return Path(top) if code == 0 and top else kb


def agents_block(kb, cfg, root):
    rel = os.path.relpath(kb, root).replace(os.sep, "/")
    pre = "" if rel == "." else rel + "/"
    where = f"in `{pre}`" if pre else "in this folder"
    nd, entry = cfg["notes_dir"], cfg["entry"]
    return "\n".join([
        BLOCK_START,
        "## Knowledge base",
        "",
        f"This project keeps what it knows {where}, as small Markdown notes that link to each other.",
        f"A link written `[[some-id]]` means the file `{pre}{nd}/some-id.md`.",
        "",
        f"- Before you answer a question about this project, look there. Start at `{pre}{nd}/{entry}.md`",
        f"  and follow the links, or run `python3 {pre}tools/kb.py find \"words\"`.",
        f"- Before you add or change a note, read `{pre}SYNTAX.md`. Afterwards run",
        f"  `python3 {pre}tools/kb.py lint` and fix every error.",
        "- When you learn something the next reader will need, such as a decision, a fix or a checked",
        "  fact, write it down as a note.",
        "",
        "The tool needs Python 3.9 or newer and nothing else. No plugin has to be installed.",
        BLOCK_END,
    ])


def put_block(path, block):
    """Write the block into a file, replacing an earlier copy of it. Returns what was done."""
    if not path.exists():
        path.write_text(block + "\n", encoding="utf-8")
        return "wrote"
    text = path.read_text(encoding="utf-8")
    if BLOCK_START in text and BLOCK_END in text:
        new = text[:text.index(BLOCK_START)] + block + text[text.index(BLOCK_END) + len(BLOCK_END):]
        if new == text:
            return "left"
        path.write_text(new, encoding="utf-8")
        return "updated"
    path.write_text(text.rstrip("\n") + "\n\n" + block + "\n", encoding="utf-8")
    return "added to"


def cmd_agents(kb, cfg, args):
    """Agents that have no plugin read AGENTS.md or CLAUDE.md, so that is where the pointer goes."""
    root = project_root(kb)
    block = agents_block(kb, cfg, root)
    print(f"{put_block(root / 'AGENTS.md', block)} {root / 'AGENTS.md'}")
    claude = root / "CLAUDE.md"
    if not claude.exists():
        claude.write_text("@AGENTS.md\n", encoding="utf-8")
        print(f"wrote {claude}, which imports AGENTS.md")
    else:
        text = claude.read_text(encoding="utf-8")
        if BLOCK_START in text or "AGENTS.md" not in text:
            print(f"{put_block(claude, block)} {claude}")
    return 0


def readme_text(cfg):
    nd, entry, mode = cfg["notes_dir"], cfg["entry"], cfg["git"]["mode"]
    commit = ("4. Commit with `python3 tools/kb.py commit \"what changed and why\"`. It lints first"
              + (" and pushes after.\n" if mode == "push" else ".\n")) if mode != "off" else ""
    return (f"# {cfg['name']}\n\n{cfg['purpose'].strip()}\n\n"
            f"This folder is a knowledge base: small Markdown notes in `{nd}/` that link to each other. A link\n"
            f"written `[[some-id]]` means the file `{nd}/some-id.md`.\n\n"
            "## Reading it\n\n"
            f"Start at [{nd}/{entry}.md]({nd}/{entry}.md) and follow the links. To search, run\n"
            "`python3 tools/kb.py find \"words\"` from this folder. To see what links to a note, run\n"
            "`python3 tools/kb.py links some-id`.\n\n"
            "## Changing it\n\n"
            "1. Read [SYNTAX.md](SYNTAX.md). It holds the rules for notes here.\n"
            "2. Start a note with `python3 tools/kb.py new TYPE ID \"Title\" --tags a,b`, or edit one that exists.\n"
            "3. Run `python3 tools/kb.py lint` and fix every error.\n"
            f"{commit}\n"
            "You can do all of this by hand, in any editor, or with any coding agent. The tool is one file,\n"
            "`tools/kb.py`, and needs Python 3.9 or newer and nothing else.\n\n"
            "## Where the tool comes from\n\n"
            f"`tools/kb.py` is a copy from <{HOME_URL}>. The rules it enforces here are in `kb.toml`. That\n"
            "project also has an optional plugin for Claude Code and pi that tells the agent about this\n"
            "knowledge base at the start of a session and lints notes as they are edited. To update the tool,\n"
            "replace `tools/kb.py` with the newer file and run `python3 tools/kb.py syntax`.\n")


def toml_str(s):
    return s.replace("\\", "\\\\").replace('"', '\\"')


def cmd_init(args):
    kb = Path(args.dir).resolve()
    if (kb / "kb.toml").exists():
        print(f"{kb} is already a knowledge base")
        return 1
    profile = Path(args.profile).read_text(encoding="utf-8")
    name = args.name or kb.name
    purpose = args.purpose or f"This knowledge base holds what is known about {name}."
    (kb / "tools").mkdir(parents=True, exist_ok=True)
    (kb / "kb.toml").write_text(profile.replace("{name}", toml_str(name)).replace("{purpose}", toml_str(purpose)), encoding="utf-8")
    shutil.copyfile(Path(__file__).resolve(), kb / "tools" / "kb.py")
    cfg = load_config(kb)
    (kb / cfg["notes_dir"]).mkdir(exist_ok=True)
    body = (f"{purpose}\n\nEvery note follows the rules in `SYNTAX.md` at the top of this folder; run\n"
            "`python3 tools/kb.py lint` before you finish.\n\nTopics:\n")
    entry = kb / cfg["notes_dir"] / f"{cfg['entry']}.md"
    tags = ["entry", "index"][:max(cfg["tags"]["min"], 1)]
    if not entry.exists():
        entry.write_text(note_text(cfg, cfg["hub"], cfg["entry"], "Start here", tags, status="current", body=body), encoding="utf-8")
    cmd_syntax(kb, cfg, args)
    if not (kb / "README.md").exists():
        (kb / "README.md").write_text(readme_text(cfg), encoding="utf-8")
    if not args.no_agents:
        cmd_agents(kb, cfg, args)
    return run_lint(kb, cfg)


def main(argv=None):
    p = argparse.ArgumentParser(prog="kb.py", description="Knowledge base tool.")
    p.add_argument("--kb", help="the knowledge base folder; found from the script or the current folder if left out")
    p.add_argument("--version", action="version", version=VERSION)
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("lint")
    sub.add_parser("syntax")
    sub.add_parser("agents")
    s = sub.add_parser("new"); s.add_argument("type"); s.add_argument("id"); s.add_argument("title"); s.add_argument("--tags", default="")
    s = sub.add_parser("find"); s.add_argument("text", nargs="?"); s.add_argument("--type"); s.add_argument("--tag"); s.add_argument("--status")
    s = sub.add_parser("links"); s.add_argument("id")
    s = sub.add_parser("commit"); s.add_argument("message"); s.add_argument("--dry-run", action="store_true")
    s = sub.add_parser("init"); s.add_argument("dir"); s.add_argument("--profile", required=True); s.add_argument("--name"); s.add_argument("--purpose")
    s.add_argument("--no-agents", action="store_true", help="do not write the pointer into AGENTS.md and CLAUDE.md")
    args = p.parse_args(argv)
    try:
        if args.cmd == "init":
            return cmd_init(args)
        kb = find_kb(args.kb)
        cfg = load_config(kb)
    except ConfigError as e:
        print(e, file=sys.stderr)
        return 2
    if args.cmd in (None, "lint"):
        return run_lint(kb, cfg)
    return {"syntax": cmd_syntax, "new": cmd_new, "find": cmd_find, "links": cmd_links, "commit": cmd_commit, "agents": cmd_agents}[args.cmd](kb, cfg, args)


if __name__ == "__main__":
    sys.exit(main())
