import datetime
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KB = ROOT / "tool" / "kb.py"
PROFILES = ROOT / "profiles"
SECTIONS = {"reference": "## Related\n", "decision": "## Why\nx\n## Undo\nx\n## Related\n",
            "runbook": "## Steps\nx\n## Check\nx\n## Related\n", "bootstrap": "## Steps\nx\n## Check\nx\n## Related\n",
            "index": "", "component": "## Related\n", "quote": "", "fact": "## Related\n"}


def note(id_, type_="reference", body="", links="", title=None, status="current", tags="[alpha, beta]",
         updated="2026-12-12", extra=""):
    title = title or id_.replace("-", " ")
    return (f"---\nid: {id_}\ntitle: {title}\ntype: {type_}\nstatus: {status}\ncreated: 2026-12-12\n"
            f"updated: {updated}\ntags: {tags}\n{extra}---\n# {title}\n\n{body}\n{SECTIONS[type_]}{links}\n")


def kb_cmd(kb, *args, script=KB):
    r = subprocess.run([sys.executable, str(script), "--kb", str(kb), *args], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def sh(cwd, *args):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, check=True).stdout


def make(d, files, profile="operations", edit=None, review=False):
    """review=False drops the preset's review_days, so notes with a fixed date do not start to warn as time passes."""
    kb = Path(d)
    text = (PROFILES / f"{profile}.toml").read_text().replace("{name}", "Test").replace("{purpose}", "For tests.")
    if not review:
        text = re.sub(r"(?m)^review_days = .*\n", "", text)
    (kb / "notes").mkdir(parents=True, exist_ok=True)
    (kb / "kb.toml").write_text(edit(text) if edit else text)
    for name, body in files.items():
        (kb / "notes" / name).write_text(body)
    kb_cmd(kb, "syntax")
    return kb


def run(files, profile="operations", edit=None, review=False):
    with tempfile.TemporaryDirectory() as d:
        return kb_cmd(make(d, files, profile, edit, review), "lint")


def good():
    return {
        "start-here.md": note("start-here", "index", body="See [[host-a]]."),
        "host-a.md": note("host-a", body="Needs [[host-b]].", links="- [[host-b]] the peer\n"),
        "host-b.md": note("host-b", body="Back to [[host-a]].", links="- [[host-a]] the other\n"),
    }


class LintTests(unittest.TestCase):
    def fails(self, files, text, **kw):
        code, out = run(files, **kw)
        self.assertEqual(code, 1, out)
        self.assertIn(text, out)

    def test_good_passes(self):
        code, out = run(good())
        self.assertEqual(code, 0, out)

    def test_broken_wiki_link(self):
        f = good(); f["host-a.md"] = note("host-a", body="See [[nope]] and [[host-b]].")
        self.fails(f, "broken link [[nope]]")

    def test_broken_file_link(self):
        f = good(); f["host-a.md"] = note("host-a", body="See [x](missing.md) and [[host-b]].")
        self.fails(f, "broken link to file missing.md")

    def test_missing_front_matter(self):
        f = good(); f["host-a.md"] = "# host a\n\nSee [[host-b]].\n"
        self.fails(f, "missing front matter")

    def test_id_mismatch(self):
        f = good(); f["host-a.md"] = note("host-a", body="[[host-b]]").replace("id: host-a", "id: other")
        self.fails(f, "must equal the file name")

    def test_title_mismatch(self):
        f = good(); f["host-a.md"] = note("host-a", body="[[host-b]]").replace("# host a", "# something else")
        self.fails(f, "must equal the title")

    def test_orphan(self):
        f = good(); f["lonely.md"] = note("lonely", body="See [[host-a]].")
        self.fails(f, "orphan")

    def test_unreachable_cluster(self):
        f = good()
        f["x-one.md"] = note("x-one", body="[[x-two]]"); f["x-two.md"] = note("x-two", body="[[x-one]]")
        self.fails(f, "not reachable from start-here")

    def test_no_links_out(self):
        f = good(); f["host-b.md"] = note("host-b", body="No links here.")
        self.fails(f, "no links out")

    def test_missing_section(self):
        f = good(); f["host-a.md"] = note("host-a", "runbook", body="[[host-b]]").replace("## Check\nx\n", "")
        self.fails(f, "needs a '## Check' section")

    def test_bad_enum_and_tags(self):
        f = good(); f["host-a.md"] = note("host-a", body="[[host-b]]", status="done", tags="[One]")
        code, out = run(f); self.assertEqual(code, 1); self.assertIn("status must be", out); self.assertIn("use 2 to 5 tags", out)

    def test_dash(self):
        f = good(); f["host-a.md"] = note("host-a", body="Fast \u2014 and good. [[host-b]]")
        self.fails(f, "em dash")

    def test_secrets(self):
        for bad in ("a" * 64, "Zk3" + "Qm9x" * 12, "Authorization: Bearer abcdefghijklmnop12345", "password: hunter2hunter2", "-----BEGIN OPENSSH PRIVATE KEY-----"):
            f = good(); f["host-a.md"] = note("host-a", body=f"[[host-b]]\n{bad}")
            code, out = run(f); self.assertEqual(code, 1, bad); self.assertIn("possible secret", out, bad)

    def test_placeholders_and_hashes_allowed(self):
        f = good(); f["host-a.md"] = note("host-a", body="[[host-b]]\nAuthorization: Bearer $TOK\npassword: <from the manager>\ncommit 31a3db50e9b875f4087607c248dcfb5035642770")
        code, out = run(f); self.assertEqual(code, 0, out)

    def test_too_long(self):
        f = good(); f["host-a.md"] = note("host-a", body="[[host-b]]\n" + "line\n" * 130)
        self.fails(f, "the limit is 120")

    def test_superseded_needs_pointer(self):
        f = good(); f["host-a.md"] = note("host-a", body="[[host-b]]", status="superseded")
        self.fails(f, "Superseded by")

    def test_banned_word_warns_only(self):
        f = good(); f["host-a.md"] = note("host-a", body="A robust setup. [[host-b]]")
        code, out = run(f); self.assertEqual(code, 0, out); self.assertIn("warning", out)

    def test_bad_file_name_and_stray_file(self):
        f = good(); f["Bad_Name.md"] = note("bad-name", body="[[host-a]]"); f["notes.txt"] = "x"
        code, out = run(f); self.assertEqual(code, 1); self.assertIn("lowercase words", out); self.assertIn("only .md", out)


class ConfigTests(unittest.TestCase):
    def test_type_comes_from_config(self):
        f = good(); f["host-a.md"] = note("host-a", "fact", body="[[host-b]]")
        code, out = run(f); self.assertEqual(code, 1); self.assertIn("type must be one of", out)
        code, out = run(f, profile="general"); self.assertIn("host-b.md:1: error: type must be", out)
        self.assertNotIn("host-a.md:1: error: type must be", out)

    def test_levels_can_be_relaxed(self):
        f = good(); f["lonely.md"] = note("lonely", body="Fast \u2014 alone.")
        relax = lambda t: (t.replace('links_out = "error"', 'links_out = "off"').replace('orphans = "error"', 'orphans = "warn"')
                           .replace('unreachable = "error"', 'unreachable = "off"').replace('dashes = "error"', 'dashes = "off"'))
        code, out = run(f, edit=relax)
        self.assertEqual(code, 0, out); self.assertIn("lonely.md:1: warning: orphan", out); self.assertNotIn("dash", out)

    def test_required_extra_key(self):
        f = {"start-here.md": note("start-here", "index", body="[[q]]"), "q.md": note("q", "quote", body="Words.", tags="[x]")}
        code, out = run(f, profile="commonplace"); self.assertEqual(code, 1, out); self.assertIn("needs a 'source:' line", out)
        f["q.md"] = note("q", "quote", body="Words \u2014 exactly.", tags="[x]", extra="source: A Book, p. 3\n")
        code, out = run(f, profile="commonplace"); self.assertEqual(code, 0, out)

    def test_unknown_extra_key_rejected(self):
        f = good(); f["host-a.md"] = note("host-a", body="[[host-b]]", extra="owner: me\n")
        code, out = run(f); self.assertEqual(code, 1); self.assertIn("key 'owner' is not allowed", out)

    def test_review_days_warns_on_old_current_notes(self):
        old = (datetime.date.today() - datetime.timedelta(days=400)).isoformat()
        f = good(); f["host-a.md"] = note("host-a", "fact", body="[[host-b]]").replace("created: 2026-12-12", "created: 2020-01-01").replace("updated: 2026-12-12", f"updated: {old}")
        f["host-b.md"] = note("host-b", "fact", body="[[host-a]]").replace("2026-12-12", datetime.date.today().isoformat())
        code, out = run(f, profile="general", review=True)
        self.assertEqual(code, 0, out); self.assertIn("host-a.md:1: warning: last updated 400 days ago", out); self.assertNotIn("host-b.md:1: warning", out)

    def test_syntax_file_must_match_config(self):
        with tempfile.TemporaryDirectory() as d:
            kb = make(d, good())
            (kb / "SYNTAX.md").write_text("edited by hand")
            code, out = kb_cmd(kb, "lint"); self.assertEqual(code, 1); self.assertIn("SYNTAX.md:1: error: does not match kb.toml", out)
            kb_cmd(kb, "syntax")
            self.assertEqual(kb_cmd(kb, "lint")[0], 0)

    def test_bad_config_is_reported(self):
        code, out = run(good(), edit=lambda t: t.replace('orphans = "error"', 'orphans = "loud"'))
        self.assertEqual(code, 2); self.assertIn("links.orphans must be", out)
        code, out = run(good(), edit=lambda t: t + '\n[types.extra]\nsection = ["A"]\n')
        self.assertEqual(code, 2); self.assertIn("unknown setting types.extra.section", out)


class OldPythonTests(unittest.TestCase):
    @unittest.skipIf(sys.version_info < (3, 11), "needs tomllib to compare against")
    def test_subset_reader_agrees_with_tomllib(self):
        import importlib.util
        import tomllib
        spec = importlib.util.spec_from_file_location("kb", KB); kb = importlib.util.module_from_spec(spec); spec.loader.exec_module(kb)
        extra = 'local_rules = """\nSay \\"hi\\" to `x`.\nSecond line.\n"""\n'
        for p in sorted(PROFILES.glob("*.toml")):
            text = p.read_text().replace('local_rules = ""\n', extra)
            self.assertEqual(kb.parse_toml_subset(text), tomllib.loads(text), p.name)
        self.assertIn('Say "hi" to `x`.\nSecond line.', kb.parse_toml_subset(extra)["local_rules"])
        with self.assertRaises(ValueError):
            kb.parse_toml_subset("when = 2026-01-01T00:00:00Z\n")


class ReviewTests(unittest.TestCase):
    def test_operations_asks_for_a_check_of_facts_and_procedures_after_60_days(self):
        old = (datetime.date.today() - datetime.timedelta(days=61)).isoformat()
        recent = (datetime.date.today() - datetime.timedelta(days=59)).isoformat()
        def files(day):
            f = {"start-here.md": note("start-here", "index", body="[[fact]] [[steps]] [[choice]]")}
            f["fact.md"] = note("fact", body="[[start-here]]")
            f["steps.md"] = note("steps", "runbook", links="- [[start-here]]\n")
            f["choice.md"] = note("choice", "decision", links="- [[start-here]]\n")
            return {k: v.replace("2026-12-12", day) for k, v in f.items()}
        for day, warned in ((old, True), (recent, False)):
            with tempfile.TemporaryDirectory() as d:
                code, out = kb_cmd(make(d, files(day), review=True), "lint")
                self.assertEqual(code, 0, out)
                for name in ("fact.md", "steps.md"):
                    self.assertEqual(any(name in ln and "days ago" in ln for ln in out.split("\n")), warned, out)
                self.assertFalse(any("choice.md" in ln for ln in out.split("\n")), out)


class CoversTests(unittest.TestCase):
    def repo(self, d, updated):
        root = Path(d)
        sh(root, "git", "init", "-q")
        (root / "src").mkdir(); (root / "src" / "app.py").write_text("x = 1\n")
        f = {"start-here.md": note("start-here", "index", body="[[app]]"),
             "app.md": note("app", "component", body="See [[start-here]].", updated=updated, extra="covers: [src/app.py]\n")}
        kb = make(root / "docs" / "kb", f, profile="codebase")
        return root, kb

    def commit(self, root, date):
        sh(root, "git", "add", "-A")
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "c"], cwd=root, check=True,
                       env={**os.environ, "GIT_COMMITTER_DATE": f"{date}T12:00:00", "GIT_AUTHOR_DATE": f"{date}T12:00:00"})

    def test_code_changed_after_note_warns(self):
        with tempfile.TemporaryDirectory() as d:
            root, kb = self.repo(d, "2026-12-12"); self.commit(root, "2026-12-20")
            code, out = kb_cmd(kb, "lint")
            self.assertEqual(code, 0, out); self.assertIn("src/app.py changed on 2026-12-20, after this note", out)

    def test_code_older_than_note_is_quiet(self):
        with tempfile.TemporaryDirectory() as d:
            root, kb = self.repo(d, "2026-12-12"); self.commit(root, "2026-12-01")
            code, out = kb_cmd(kb, "lint")
            self.assertEqual(code, 0, out); self.assertIn("0 warnings", out)

    def test_missing_covers_path_is_an_error(self):
        with tempfile.TemporaryDirectory() as d:
            root, kb = self.repo(d, "2026-12-12"); (root / "src" / "app.py").unlink()
            code, out = kb_cmd(kb, "lint")
            self.assertEqual(code, 1, out); self.assertIn("covers path src/app.py does not exist", out)

    def test_component_needs_covers(self):
        f = {"start-here.md": note("start-here", "index", body="[[app]]"), "app.md": note("app", "component", body="[[start-here]]")}
        code, out = run(f, profile="codebase"); self.assertEqual(code, 1); self.assertIn("needs a 'covers:' line", out)


class CommandTests(unittest.TestCase):
    def test_init_gives_a_clean_kb_for_every_profile(self):
        for p in sorted(PROFILES.glob("*.toml")):
            with tempfile.TemporaryDirectory() as d:
                kb = Path(d) / "kb"
                code, out = kb_cmd(kb, "init", str(kb), "--profile", str(p), "--name", 'My "notes"', "--purpose", "What we know.")
                self.assertEqual(code, 0, f"{p.name}: {out}")
                self.assertIn('My "notes"', (kb / "SYNTAX.md").read_text())
                code, out = kb_cmd(kb, "lint", script=kb / "tools" / "kb.py")
                self.assertEqual(code, 0, f"{p.name}: {out}")
                self.assertEqual(kb_cmd(kb, "init", str(kb), "--profile", str(p))[0], 1)

    def test_init_keeps_notes_that_are_already_there(self):
        with tempfile.TemporaryDirectory() as d:
            kb = Path(d) / "kb"; (kb / "notes").mkdir(parents=True)
            for name, text in good().items():
                (kb / "notes" / name).write_text(text)
            code, out = kb_cmd(kb, "init", str(kb), "--profile", str(PROFILES / "operations.toml"))
            self.assertEqual(code, 0, out); self.assertIn("3 notes, 0 errors", out)
            self.assertEqual((kb / "notes" / "start-here.md").read_text(), good()["start-here.md"])

    def test_init_explains_itself_to_people_and_agents_without_the_plugin(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve(); sh(root, "git", "init", "-q")
            (root / "CLAUDE.md").write_text("# Project\n\nBuild with make.\n")
            kb = root / "docs" / "kb"
            code, out = kb_cmd(kb, "init", str(kb), "--profile", str(PROFILES / "codebase.toml"), "--name", "Widget wiki", "--purpose", "How widgets work.")
            self.assertEqual(code, 0, out)
            readme = (kb / "README.md").read_text()
            for part in ("# Widget wiki", "How widgets work.", "[notes/start-here.md](notes/start-here.md)", "python3 tools/kb.py lint", "Python 3.9"):
                self.assertIn(part, readme)
            agents = (root / "AGENTS.md").read_text()
            for part in ("in `docs/kb/`", "`docs/kb/notes/start-here.md`", "python3 docs/kb/tools/kb.py find", "`docs/kb/SYNTAX.md`", "No plugin has to be installed"):
                self.assertIn(part, agents)
            claude = (root / "CLAUDE.md").read_text()
            self.assertTrue(claude.startswith("# Project\n\nBuild with make.\n\n<!-- kb:start -->")); self.assertIn("docs/kb/SYNTAX.md", claude)
            self.assertFalse((kb / "AGENTS.md").exists())

    def test_agents_pointer_is_rewritten_in_place_and_keeps_other_text(self):
        with tempfile.TemporaryDirectory() as d:
            kb = Path(d).resolve() / "kb"
            kb_cmd(kb, "init", str(kb), "--profile", str(PROFILES / "general.toml"))
            self.assertEqual((kb / "CLAUDE.md").read_text(), "@AGENTS.md\n")
            self.assertIn("in this folder", (kb / "AGENTS.md").read_text()); self.assertIn("`notes/start-here.md`", (kb / "AGENTS.md").read_text())
            (kb / "AGENTS.md").write_text("# Rules\n\nBe kind.\n\n" + (kb / "AGENTS.md").read_text() + "\nAfter.\n")
            (kb / "kb.toml").write_text((kb / "kb.toml").read_text().replace('entry = "start-here"', 'entry = "home"'))
            (kb / "notes" / "start-here.md").rename(kb / "notes" / "home.md")
            code, out = kb_cmd(kb, "agents"); self.assertEqual(code, 0, out); self.assertIn("updated", out)
            text = (kb / "AGENTS.md").read_text()
            self.assertTrue(text.startswith("# Rules\n\nBe kind.\n\n<!-- kb:start -->")); self.assertTrue(text.endswith("<!-- kb:end -->\n\nAfter.\n"))
            self.assertIn("`notes/home.md`", text); self.assertEqual(text.count("kb:start"), 1)
            self.assertEqual((kb / "CLAUDE.md").read_text(), "@AGENTS.md\n")
            self.assertIn("left", kb_cmd(kb, "agents")[1])

    def test_init_can_leave_agent_files_and_an_existing_readme_alone(self):
        with tempfile.TemporaryDirectory() as d:
            kb = Path(d).resolve() / "kb"; kb.mkdir(); (kb / "README.md").write_text("mine\n")
            code, out = kb_cmd(kb, "init", str(kb), "--profile", str(PROFILES / "general.toml"), "--no-agents")
            self.assertEqual(code, 0, out); self.assertEqual((kb / "README.md").read_text(), "mine\n")
            self.assertFalse((kb / "AGENTS.md").exists()); self.assertFalse((kb / "CLAUDE.md").exists())

    def test_vendored_copy_finds_its_own_kb(self):
        with tempfile.TemporaryDirectory() as d:
            kb = Path(d) / "kb"
            kb_cmd(kb, "init", str(kb), "--profile", str(PROFILES / "general.toml"))
            r = subprocess.run([sys.executable, str(kb / "tools" / "kb.py")], capture_output=True, text=True, cwd="/")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr); self.assertIn("1 notes, 0 errors", r.stdout)

    def test_new_scaffolds_a_draft_that_lints_once_linked(self):
        with tempfile.TemporaryDirectory() as d:
            kb = make(d, good())
            code, out = kb_cmd(kb, "new", "runbook", "restart-it", "Restart it", "--tags", "ops,restart")
            self.assertEqual(code, 0, out)
            text = (kb / "notes" / "restart-it.md").read_text()
            for part in ("status: draft", "tags: [ops, restart]", "# Restart it\n\n## Steps\n\n## Check\n\n## Related\n"):
                self.assertIn(part, text)
            self.assertIn("restart-it.md:1: error: no links out", kb_cmd(kb, "lint")[1])
            (kb / "notes" / "restart-it.md").write_text(text + "- [[host-a]] the host\n")
            (kb / "notes" / "host-a.md").write_text(good()["host-a.md"] + "- [[restart-it]] how to restart\n")
            self.assertEqual(kb_cmd(kb, "lint")[0], 0)
            self.assertEqual(kb_cmd(kb, "new", "runbook", "restart-it", "Again")[0], 1)
            self.assertEqual(kb_cmd(kb, "new", "nope", "x", "X")[0], 2)

    def test_find_and_links(self):
        with tempfile.TemporaryDirectory() as d:
            f = good(); f["host-b.md"] = note("host-b", "runbook", body="Back to [[host-a]]. Uses Caddy.", tags="[web, lan]")
            kb = make(d, f)
            code, out = kb_cmd(kb, "find", "caddy"); self.assertIn("host-b  [runbook, current, 2026-12-12]", out); self.assertIn("1 notes", out)
            self.assertIn("1 notes", kb_cmd(kb, "find", "--tag", "web")[1])
            out = kb_cmd(kb, "find", "--type", "reference", "--status", "current")[1]
            self.assertIn("host-a  [reference", out); self.assertIn("1 notes", out)
            self.assertIn("0 notes", kb_cmd(kb, "find", "--type", "reference", "--status", "draft")[1])
            self.assertIn("0 notes", kb_cmd(kb, "find", "nothing-like-this")[1])
            code, out = kb_cmd(kb, "links", "host-a")
            self.assertEqual(out.split("linked from:")[0].count("host-b"), 1); self.assertIn("start-here", out.split("linked from:")[1])

    def test_commit_takes_only_the_kb_and_refuses_on_errors(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            sh(root, "git", "init", "-q"); sh(root, "git", "config", "user.name", "t"); sh(root, "git", "config", "user.email", "t@t")
            kb = make(root / "docs" / "kb", good(), profile="general",
                      edit=lambda t: t.replace("[types.fact]", "[types.reference]"))
            (root / "code.py").write_text("unrelated\n"); sh(root, "git", "add", "code.py")
            code, out = kb_cmd(kb, "commit", "Add the first notes")
            self.assertEqual(code, 0, out)
            self.assertIn("docs/kb/notes/host-a.md", sh(root, "git", "show", "--stat", "--format=%s"))
            self.assertNotIn("code.py", sh(root, "git", "show", "--stat", "--format=%s"))
            self.assertIn("A  code.py", sh(root, "git", "status", "--short"))
            self.assertIn("nothing to commit", kb_cmd(kb, "commit", "again")[1])
            (kb / "notes" / "host-a.md").write_text("broken")
            code, out = kb_cmd(kb, "commit", "bad"); self.assertEqual(code, 1); self.assertIn("nothing committed", out)

    def test_commit_lists_its_files_and_dry_run_changes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            sh(root, "git", "init", "-q"); sh(root, "git", "config", "user.name", "t"); sh(root, "git", "config", "user.email", "t@t")
            kb = make(root / "docs" / "kb", good(), edit=lambda t: t.replace('mode = "push"', 'mode = "commit"'))
            self.assertEqual(kb_cmd(kb, "commit", "First")[0], 0)
            (root / "code.py").write_text("unrelated\n")
            (kb / "notes" / "host-a.md").write_text(note("host-a", body="Changed. [[host-b]]", links="- [[host-b]] the peer\n"))
            (kb / "README.md").write_text("x\n"); kb_cmd(kb, "commit", "Readme"); (kb / "README.md").unlink()
            (kb / "notes" / "host-a.md").write_text(note("host-a", body="Again. [[host-b]]", links="- [[host-b]] the peer\n"))
            (kb / "caf\u00e9 list.txt").write_text("a stray file\n")
            before = sh(root, "git", "status", "--porcelain"), sh(root, "git", "rev-parse", "HEAD")
            want = ["  changed  docs/kb/notes/host-a.md", "  deleted  docs/kb/README.md", "  new      docs/kb/caf\u00e9 list.txt"]
            code, out = kb_cmd(kb, "commit", "Second", "--dry-run")
            self.assertEqual(code, 0, out); self.assertIn("nothing committed", out); self.assertNotIn("code.py", out)
            for line in want:
                self.assertIn(line, out.split("\n"))
            self.assertEqual(before, (sh(root, "git", "status", "--porcelain"), sh(root, "git", "rev-parse", "HEAD")))
            code, out = kb_cmd(kb, "commit", "Second")
            self.assertEqual(code, 0, out)
            for line in want:
                self.assertIn(line, out.split("\n"))
            self.assertIn("nothing to commit", kb_cmd(kb, "commit", "Third", "--dry-run")[1])

    def test_commit_outside_git_and_with_git_off(self):
        with tempfile.TemporaryDirectory() as d:
            kb = make(d, good())
            env_code, out = kb_cmd(kb, "commit", "x")
            if "not a git checkout" not in out:
                self.skipTest("temp dir is inside a git repo")
            self.assertEqual(env_code, 1)
        with tempfile.TemporaryDirectory() as d:
            kb = make(d, good(), edit=lambda t: t.replace('mode = "push"', 'mode = "off"'))
            code, out = kb_cmd(kb, "commit", "x"); self.assertEqual(code, 1); self.assertIn("git.mode is off", out)


class PluginTests(unittest.TestCase):
    def hook(self, name, payload):
        r = subprocess.run([sys.executable, str(ROOT / "hooks" / name)], input=json.dumps(payload), capture_output=True, text=True)
        return r.returncode, r.stdout, r.stderr

    def test_versions_agree(self):
        tool = re.search(r'^VERSION = "([^"]+)"', KB.read_text(), re.M).group(1)
        self.assertEqual(json.loads((ROOT / "package.json").read_text())["version"], tool)
        self.assertIn(f"## {tool} ", (ROOT / "CHANGELOG.md").read_text())
        self.assertNotIn("version", json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text()))

    def test_manifests_and_skills_are_well_formed(self):
        json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
        hooks = json.loads((ROOT / "hooks" / "hooks.json").read_text())["hooks"]
        self.assertEqual(set(hooks), {"SessionStart", "PostToolUse"})
        pkg = json.loads((ROOT / "package.json").read_text())["pi"]
        self.assertTrue(all((ROOT / p).exists() for p in pkg["extensions"] + pkg["skills"]))
        for skill in ("kb-init", "kb-note", "kb-ask", "kb-audit"):
            text = (ROOT / "skills" / skill / "SKILL.md").read_text()
            self.assertTrue(text.startswith(f"---\nname: {skill}\ndescription: "), skill)
            self.assertNotRegex(text, "[\u2013\u2014]")
            self.assertNotIn("CLAUDE_PLUGIN_ROOT", text)

    def test_session_start_announces_a_kb_below_the_project(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            code, out, _ = self.hook("session_start.py", {"cwd": str(root)})
            self.assertEqual((code, out), (0, ""))
            kb = root / "docs" / "kb"
            kb_cmd(kb, "init", str(kb), "--profile", str(PROFILES / "codebase.toml"), "--name", "Widget wiki")
            code, out, _ = self.hook("session_start.py", {"cwd": str(root)})
            self.assertEqual(code, 0); self.assertIn(f'"Widget wiki", at {kb} (1 notes)', out); self.assertNotIn("is version", out)
            (kb / "tools" / "kb.py").write_text('VERSION = "0.0.1"\n')
            self.assertIn("Its tools/kb.py is version 0.0.1", self.hook("session_start.py", {"cwd": str(kb / "notes")})[1])
            r = subprocess.run([sys.executable, str(ROOT / "hooks" / "session_start.py"), str(root)], capture_output=True, text=True, stdin=subprocess.DEVNULL)
            self.assertIn('"Widget wiki"', r.stdout)

    def test_after_edit_reports_only_the_edited_note(self):
        with tempfile.TemporaryDirectory() as d:
            kb = make(Path(d).resolve(), good())
            edited = kb / "notes" / "host-a.md"
            payload = {"tool_name": "Edit", "tool_input": {"file_path": str(edited)}}
            self.assertEqual(self.hook("after_edit.py", payload)[0], 0)
            (kb / "notes" / "host-b.md").write_text("broken")
            self.assertEqual(self.hook("after_edit.py", payload)[0], 0)
            edited.write_text(note("host-a", body="See [[nope]]."))
            code, _, err = self.hook("after_edit.py", payload)
            self.assertEqual(code, 2); self.assertIn("host-a.md:12: error: broken link [[nope]]", err); self.assertNotIn("host-b.md", err.split("\n", 1)[1])
            r = subprocess.run([sys.executable, str(ROOT / "hooks" / "after_edit.py"), str(edited)], capture_output=True, text=True, stdin=subprocess.DEVNULL)
            self.assertEqual(r.returncode, 2); self.assertIn("broken link [[nope]]", r.stderr)
            self.assertEqual(self.hook("after_edit.py", {"tool_input": {"file_path": str(kb / "README.md")}})[0], 0)
            self.assertEqual(self.hook("after_edit.py", {"tool_input": {"file_path": "/tmp/elsewhere.md"}})[0], 0)


if __name__ == "__main__":
    unittest.main()
