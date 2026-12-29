"""P8c: the ends that come after an early return, comments of fields, printing macros, redacted copies, the public audit, the demo.

No test needs a network, a clone of Rattle or evidence from outside this repository.
"""

import base64
import contextlib
import gzip
import io
import json
import os
import re
import subprocess
import tempfile
import unittest

from rad2v import __version__, demo, extract, markdown, pack, templates as tpl, viewer
from tools import public_audit, redact

from .examples import EXAMPLES, ROOT, STORIES

LIBRARY = """
#[macro_export]
macro_rules! say { ($($each:tt)*) => { $crate::written!($($each)*) }; }
#[macro_export]
macro_rules! written { ($template:expr) => { builtin # print_nl $crate::out }; }
#[macro_export]
macro_rules! forked { () => { builtin # print $crate::out }; (1) => { builtin # print $crate::other }; }
macro_rules! hidden { () => { builtin # print $crate::out }; }
pub mod out;
pub mod other;
"""
BEGIN = "pub struct Arguments { a: u8 }\nimpl Arguments { pub fn begin() -> Self { Arguments { a: 1 } } }\n"
MAIN = """
/// What is known.
struct Known {
    /// How sure it is.
    sure: u8,
    other: u8,
}

/// A colour.
enum Colour {
    /// The warm one.
    Red,
    Blue,
}

fn early(a: u8, b: u8) -> u8 {
    if a == 1 { return 10; }
    if b == 2 { return 20; }
    30
}

fn many(a: u8) -> u8 {
    match a {
        1 => return 10,
        2 => return 20,
        3 => return 30,
        4 => return 40,
        _ => {}
    }
    50
}

fn chosen(it: Colour) -> u8 {
    match it {
        Colour::Red => return 1,
        _ => {}
    }
    2
}

fn tried(it: Option<u8>) -> Option<u8> {
    let held = it?;
    Some(held)
}

fn calls(a: u8) -> u8 {
    many(a);
    chosen(Colour::Red);
    tried(None);
    early(a, a)
}

fn main() {
    say!("one");
    forked!();
    hidden!();
    calls(1);
}
"""
FILES = {
    "bazel/rules.bzl": "", "MODULE.bazel": 'module(name = "rattle")\n', "library/core/BUILD.bazel": "",
    "library/std/BUILD.bazel": 'rattle_library(name = "std")\n', "library/std/src/lib.rt": LIBRARY,
    "library/std/src/out.rt": BEGIN, "library/std/src/other.rt": BEGIN,
    "ws/app/BUILD.bazel": 'rattle_binary(name = "app", deps = ["//library/std"])\n', "ws/app/src/main.rt": MAIN,
}


def write(folder, files):
    for path, text in files.items():
        full = os.path.join(folder, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "wb") as file:
            file.write(text if isinstance(text, bytes) else text.encode("utf-8"))


class Small(unittest.TestCase):
    """X1, on a made-up crate and library."""

    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        write(folder.name, FILES)
        cls.calls = extract.extract([os.path.join(folder.name, "ws")])["calls"]
        cls.data = pack.build(os.path.join(folder.name, "ws", "app"), rattle=folder.name, jobs=1).to_pack()
        cls.story = markdown.render(cls.data)

    def ends(self, name):
        return re.findall(rf"(?m)^- `{name}` ends with (.*) \[[^\]]*\]$", self.story)

    def test_an_end_after_early_returns(self):
        self.assertEqual(self.ends("early"), ["`10` when `a == 1`.", "`20` when `a == 1` is false, when `b == 2`.", "`30` when `a == 1` is false, when `b == 2` is false."])

    def test_a_long_condition_points_at_the_returns_above(self):
        self.assertEqual(self.ends("many")[-1], "`50` if none of the returns above happened.")
        facts = [it for it in self.data["signals"]["facts"] if it.get("template") == "control.end" and it.get("subject", "").endswith("|many")]
        self.assertEqual(sorted(facts[-1]["basis"]), sorted(it["id"] for it in facts[:-1]))  # It cites the four ends that it speaks of.

    def test_an_end_after_an_arm_that_returned(self):
        self.assertEqual(self.ends("chosen")[-1], "`2` when `match it` takes another arm than `Colour::Red`.")

    def test_an_end_after_a_question_mark(self):
        self.assertEqual(self.ends("tried")[-1], "`Some(held)` if the `?` exit above did not happen.")

    def test_no_end_is_said_to_come_always_when_one_comes_before(self):
        known, count = {it["id"]: it for it in self.data["signals"]["facts"]}, 0
        for name, sk in self.data["signals"]["control"].items():
            for end in sk["ends"]:
                if end.get("earlier"):
                    count += 1
                    text = known[sk["facts"][end["id"]]]["text"]
                    self.assertRegex(text, r"(?: when | if |after )", (name, text))
        self.assertGreaterEqual(count, 3)

    def test_the_line_on_calls_only_with_a_call(self):
        lines = {it.split("`")[1]: it for it in self.story.splitlines() if "has no other end" in it}
        self.assertNotIn("a call in it may still panic", lines["early"])
        self.assertNotIn("a call in it may still panic", lines["chosen"])
        self.assertIn("a call in it may still panic", lines["calls"])

    def test_comments_of_fields_and_variants(self):
        found = {it["original"]: it for it in self.data["signals"]["facts"] if it["kind"] == "comment"}
        for text, member in (("How sure it is.", "Known.sure"), ("The warm one.", "Colour.Red")):
            self.assertEqual(found[text]["template"], "comment.member")
            line = next(it for it in self.story.splitlines() if it.startswith(f"- `{member}`"))
            self.assertIn(text, line)
            self.assertIn("(author's words)", line)
            self.assertIn(found[text]["id"], line)

    def test_a_printing_macro_leads_to_the_library(self):
        found = {it["name"].split("::")[-1].rstrip("!"): it for it in self.calls if it["kind"] == "macro"}
        self.assertEqual(found["say"]["resolution"], "by macro")
        self.assertTrue(found["say"]["target"].startswith("library/std|out-"), found["say"]["target"])

    def test_a_macro_that_cant_be_followed_stays_unresolved(self):
        found = {it["name"].split("::")[-1].rstrip("!"): it for it in self.calls if it["kind"] == "macro"}
        for name in ("forked", "hidden"):  # One prints in two ways; the other isn't exported.
            self.assertIsNone(found[name]["target"], name)


class Committed(unittest.TestCase):
    def data(self, name):
        return pack.read_pack(os.path.join(STORIES, name, EXAMPLES[name][2]))

    def test_build_failed_names_its_earlier_ends(self):
        with open(os.path.join(STORIES, "status-rule", "STORY.md"), encoding="utf-8") as file:
            line = next(it for it in file if "ends with `Status::BuildFailed`" in it)
        self.assertIn("none of the arms `Goal::Unanswered`, `Goal::TacticFailed`", line)
        self.assertIn("`let Build::Failed = evidence.build`", line)

    def test_a_redacted_files_hash_says_so(self):
        for name in EXAMPLES:
            data = self.data(name)
            text = markdown.render(data)
            for fact in data["signals"]["facts"]:
                proof = fact.get("proof") or {}
                if proof.get("sha256"):
                    row = next(it for it in text.splitlines() if it.startswith(f"| {fact['id']} |"))
                    self.assertEqual("redacted copy" in row, bool(proof.get("redacted")), (name, row))
        self.assertIn(", redacted copy)", markdown.render(self.data("cat")))

    def test_the_fixtures_name_their_redacted_files(self):
        for folder in ("p1/standalone-cat", "p6/cat-broken"):
            at = os.path.join(ROOT, "tests", "fixtures", *folder.split("/"))
            with open(os.path.join(at, "REDACTED.txt"), encoding="utf-8") as file:
                names = file.read().splitlines()[1:]
            self.assertTrue(names)
            for name in names:
                self.assertTrue(os.path.isfile(os.path.join(at, name)), name)


class Audit(unittest.TestCase):
    """X2: each kind of text is found where it is planted, and never printed. The texts are written in pieces, since the audit reads this file."""

    PLANTED = {
        "environment": "client_env" + "=PATH=/bin", "home-path": "/home/" + "someone/x", "windows-path": "C:" + "\\Users" + "\\someone\\x",
        "cloud-project": "purple-river-" + "123456", "bucket": "gs:" + "//my-bucket/x", "service-account": "writer" + "@my-project.iam.gserviceaccount.com",
        "key-file": "anthropic" + ".key", "machine": "host" + "\\someone@host", "fingerprint": "SHA256" + ":" + "Ab1" * 14 + "x",
        "email": "someone" + "@mail.net", "api-key": "sk-" + "ant-" + "x" * 20, "private-key": "-----BEGIN " + "OPENSSH PRIVATE KEY-----",
        "ipv4": "8.8" + ".4.4",
    }
    NEUTRAL = ("/home/builder/x /home/user/x C:\\Users\\you\\x gs://example-bucket/x x@users.noreply.github.com noreply@github.com 127.0.0.1 192.0.2.1 "
               "10.0.0.1 git@github.com version 6.6.87.2 _bazel_builder/x example-project")

    def said(self, *arguments):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
            status = public_audit.main([*arguments, "--evidence", self.evidence])
        return status, out.getvalue()

    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.repo, self.evidence = os.path.join(folder.name, "repo"), os.path.join(folder.name, "evidence")
        self.address = "9.9" + ".9.10"
        write(self.evidence, {"a/bep.json": '{"x":["--client' + '_env=SSH_CLIENT' + '\\u003d' + self.address + ' 1 22","--client' + '_env=USER\\u003dzaphod"]}'})
        write(self.repo, {"clean.txt": self.NEUTRAL, "LICENSE": "legal" + "@owner.org"})
        self.git("init", "-q")
        self.commit("first")

    def git(self, *words):
        people = ["-c", "user.name=x", "-c", "user.email=x@users.noreply.github.com", "-c", "core.autocrlf=false", "-c", "commit.gpgsign=false"]
        return subprocess.run(["git", "-C", self.repo, *people, *words], capture_output=True, check=True, text=True).stdout

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)

    def test_a_clean_repository(self):
        for what in ("tree", "history", "folder"):
            folder = self.repo if what != "folder" else os.path.dirname(os.path.join(self.repo, "clean.txt"))
            if what != "folder":
                self.assertEqual(self.said(what, folder)[0], 0, self.said(what, folder)[1])

    def test_each_planted_kind_is_found_and_not_shown(self):
        for name, text in self.PLANTED.items():
            write(self.repo, {"planted.txt": f"a {text} b"})
            self.git("add", "-A")
            status, said = self.said("tree", self.repo)
            self.assertEqual(status, 1, name)
            self.assertIn(f"  {name}: planted.txt (1)", said)
            self.assertNotIn(text, said)

    def test_the_owners_address_and_name_come_from_the_evidence(self):
        write(self.repo, {"planted.txt": f"from {self.address} and /srv/zaphod/x"})
        self.git("add", "-A")
        status, said = self.said("tree", self.repo)
        self.assertEqual(status, 1)
        for name in ("owner's address", "owner's name in a path"):
            self.assertIn(f"  {name}: planted.txt (1)", said)
        self.assertNotIn(self.address, said)
        self.assertNotIn("zaphod", said)

    def test_packed_and_escaped_content(self):
        text = self.PLANTED["email"].encode()
        page = b'<script type="application/json" id="data" data-encoding="gzip-base64">' + base64.b64encode(gzip.compress(b"x" * 90 + text, mtime=0)) + b"</script>"
        for name, raw in (("a.gz", gzip.compress(text, mtime=0)), ("a.html", page)):
            write(self.repo, {name: raw})
            self.git("add", "-A")
            self.assertIn(f"  email: {name} (1)", self.said("tree", self.repo)[1])
        write(self.repo, {"b.json": '["client' + '_env\\u003dHOME"]'})
        self.git("add", "-A")
        self.assertIn("  environment: b.json (1)", self.said("tree", self.repo)[1])

    def test_a_deleted_file_and_an_author_are_found_in_the_history(self):
        write(self.repo, {"planted.txt": self.PLANTED["email"]})
        self.commit("second")
        added = self.git("rev-parse", "--short", "HEAD").strip()
        os.remove(os.path.join(self.repo, "planted.txt"))
        self.commit("third")
        self.assertEqual(self.said("tree", self.repo)[0], 0)
        status, said = self.said("history", self.repo)
        self.assertEqual(status, 1)
        self.assertRegex(said, rf"email: planted\.txt \(1\) in .*{added}")
        self.assertNotIn(self.PLANTED["email"], said)

    def test_a_check_that_cant_run_is_said(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(public_audit.main(["tree", self.repo, "--evidence", self.evidence + "-gone"]), 2)

    def test_redaction_leaves_nothing_and_keeps_files_valid(self):
        folder = os.path.join(self.repo, "run")
        kept = json.dumps({"id": {"pattern": {}}, "x": "/home/" + "zaphod/run"})
        data = {"format": "x", "at": "/home/" + "zaphod/run"}
        write(folder, {"bep.json": kept + "\n" + json.dumps({"id": {"optionsParsed": {}}, "x": self.PLANTED["environment"]}) + "\n",
                       "a.gz": gzip.compress(json.dumps(data).encode(), mtime=0), "b.txt": "nothing\n"})
        pairs = [(b"/home/" + b"zaphod", b"/home/builder")]
        self.assertEqual(redact.evidence(folder, folder, pairs), ["a.gz", "bep.json"])
        with open(os.path.join(folder, "bep.json"), encoding="utf-8") as file:
            self.assertEqual([json.loads(it)["x"] for it in file], ["/home/builder/run"])
        self.assertEqual(redact.evidence(folder, folder, pairs), [])
        self.git("add", "-A")
        self.assertEqual(self.said("tree", self.repo)[0], 0)

    def test_a_pages_hash_follows_its_data(self):
        page = viewer.page(pack.read_pack(os.path.join(STORIES, "cat", "cat.rad2v"))).encode("utf-8")
        clean = redact.redact(page, [(b"write_all", b"write_any")])
        _, data = viewer.unpack(clean.decode("utf-8"))
        self.assertIn(f'data-sha256="{viewer.digest(data)}"'.encode(), clean)


class Demo(unittest.TestCase):
    """X5, from the checkout; the report has the run from an installed wheel."""

    def test_the_demo_writes_pages_that_load_nothing(self):
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()) as said:
            self.assertEqual(demo.main(["--out", os.path.join(folder, "pages")]), 0)
            index = said.getvalue().splitlines()[-1]
            with open(index, encoding="utf-8") as file:
                linked = re.findall(r'href="([^"]+)"', file.read())
            self.assertEqual(linked, [f"{name}.html" for name, _ in demo.SHOWN])
            for name in linked:
                with open(os.path.join(os.path.dirname(index), name), encoding="utf-8") as file:
                    self.assertNotRegex(file.read(), r'(?:src|href)="https?://')

    def test_the_shipped_files_are_small(self):
        self.assertLess(sum(os.path.getsize(demo.source(name)) for name, _ in demo.SHOWN), 500_000)

    def test_one_version(self):
        with open(os.path.join(ROOT, "pyproject.toml"), encoding="utf-8") as file:
            self.assertIn(f'\nversion = "{__version__}"\n', file.read())


if __name__ == "__main__":
    unittest.main()
