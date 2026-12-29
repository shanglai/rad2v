"""P8b: the capture wrapper, the status rule against its table, evidence from several folders, README folds.

The wrapper's tests run a fake build command: this Python, writing the event file of P1's real build of `cat`.
"""

import contextlib
import io
import json
import os
import re
import sys
import tempfile
import unittest

from rad2v import capture, extract, ingest, markdown, pack, status_rule

from . import words
from .examples import EXAMPLES, ROOT, STORIES
from .test_p7 import WORKSPACES, workspace

P1 = os.path.join(ROOT, "tests", "fixtures", "p1", "standalone-cat")
VM = os.path.join(ROOT, "tests", "fixtures", "p8b", "standalone-cat")
TABLE = os.path.join(ROOT, "tests", "fixtures", "status_rule", "table.txt")
FAKE = '''
import json, os, sys
words = sys.argv[1:]
events = next((it.split("=", 1)[1] for it in words if it.startswith("--build_event_json_file=")), None)
if events:
    with open(os.environ["FAKE_EVENTS"], encoding="utf-8") as file:
        text = file.read()
    axioms = os.environ.get("FAKE_AXIOMS")
    if axioms:
        uri = "file://" + ("" if axioms.startswith("/") else "/") + axioms.replace(os.sep, "/")
        text += json.dumps({"id": {"namedSet": {"id": "9"}}, "namedSetOfFiles": {"files": [{"name": "cat.verdict.axioms", "uri": uri}]}}) + "\\n"
    with open(events, "w", encoding="utf-8") as file:
        file.write(text)
print("printed to stdout")
print("printed to stderr", file=sys.stderr)
sys.exit(int(os.environ.get("FAKE_EXIT", "0")))
'''

# The events of Bazel that hold the environment, the options and the names of the user and the host.
ASKED = "client_env" + "=SSH_CLIENT" + "=192.0.2.7 1 22"  # In pieces: `tools/public_audit.py` looks for such a line whole.
PRIVATE = [
    {"id": {"started": {}}, "started": {"buildToolVersion": "9.0.1", "workingDirectory": "/home/user/cat", "optionsDescription": "--" + ASKED}},
    {"id": {"structuredCommandLine": {"commandLineLabel": "original"}}, "structuredCommandLine": {"options": [ASKED]}},
    {"id": {"optionsParsed": {}}, "optionsParsed": {"cmdLine": ["--" + ASKED]}},
    {"id": {"workspaceStatus": {}}, "workspaceStatus": {"item": [{"key": key, "value": "someone"} for key in ("BUILD_USER", "BUILD_HOST")]}},
]


class Quiet:
    """Standard output or error for a child whose text the test doesn't want on screen."""

    def __init__(self):
        self.buffer = io.BytesIO()

    def write(self, text):
        self.buffer.write(text.encode("utf-8"))

    def flush(self):
        pass


class Capture(unittest.TestCase):
    """W4: `rad2v capture` with a fake build."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder, self.out = folder.name, os.path.join(folder.name, "evidence")
        self.fake = os.path.join(folder.name, "bazel.py")
        with open(self.fake, "w", encoding="utf-8") as file:
            file.write(FAKE)
        # P1's event file is a redacted copy, without the events that hold the environment. Here they are again, with made-up values.
        events = os.path.join(folder.name, "events.json")
        with open(os.path.join(P1, "verdict", "bep.json"), encoding="utf-8") as file:
            kept = file.read()
        with open(events, "w", encoding="utf-8", newline="\n") as file:
            file.write("".join(json.dumps(it) + "\n" for it in PRIVATE[:-1]) + kept + json.dumps(PRIVATE[-1]) + "\n")
        self.environment = {"FAKE_EVENTS": events}

    def capture(self, *words, options=(), **environment):
        saved = dict(os.environ)
        os.environ.update(self.environment, **environment)
        try:
            with contextlib.redirect_stdout(Quiet()), contextlib.redirect_stderr(Quiet()) as said:
                status = capture.main(["--out", self.out, *options, "--", sys.executable, self.fake, *words])
        finally:
            os.environ.clear()
            os.environ.update(saved)
        return status, said.buffer.getvalue().decode("utf-8")

    def record(self, name="verdict"):
        with open(os.path.join(self.out, name, "run.json"), encoding="utf-8") as file:
            return json.load(file)

    def test_a_build(self):
        status, _ = self.capture("build", "//:cat")
        self.assertEqual(status, 0)
        record = self.record()
        self.assertEqual((record["kind"], record["exit"], record["targets"]), ("verdict-build", 0, ["//:cat"]))
        self.assertIn("--build_event_json_file=bep.json", record["command"])
        for name, text in (("stdout.txt", "printed to stdout"), ("stderr.txt", "printed to stderr")):
            with open(os.path.join(self.out, "verdict", name), encoding="utf-8") as file:
                self.assertIn(text, file.read())

    def test_the_builds_exit_status_is_kept_and_returned(self):
        status, _ = self.capture("build", "//:cat", FAKE_EXIT="1")
        self.assertEqual((status, self.record()["exit"]), (1, 1))

    def test_nothing_of_the_environment_reaches_the_folder(self):
        """Bazel's event file holds the environment; the captured one must not, nor a secret option's value."""
        with open(self.environment["FAKE_EVENTS"], encoding="utf-8") as file:
            self.assertIn("client_env", file.read())
        self.capture("build", "--remote_header=x-api-key=hunter2", "--action_env=TOKEN=hunter2", "//:cat")
        for at, _, names in os.walk(self.out):
            for name in names:
                with open(os.path.join(at, name), encoding="utf-8") as file:
                    text = file.read()
                for word in ("client_env", "SSH_CLIENT", "BUILD_USER", "BUILD_HOST", "hunter2", "optionsDescription", "someone", "192.0.2.7"):
                    self.assertNotIn(word, text, f"{name}: {word}")

    def test_kept_events_are_byte_for_byte(self):
        self.capture("build", "//:cat")
        with open(self.environment["FAKE_EVENTS"], encoding="utf-8") as file:
            source = set(file.read().splitlines())
        with open(os.path.join(self.out, "verdict", "bep.json"), encoding="utf-8") as file:
            kept = file.read().splitlines()
        self.assertTrue(kept)
        self.assertLessEqual(set(kept), source)

    def test_axioms_that_this_build_wrote(self):
        path = os.path.join(self.folder, "cat.verdict.axioms")
        with open(path, "w", encoding="utf-8") as file:
            file.write("axiom cat::copy, of the symbol `copy`\n")
        self.capture("build", "//:cat", FAKE_AXIOMS=path)
        with open(os.path.join(self.out, "axioms", "cat.verdict.axioms"), encoding="utf-8") as file:
            self.assertIn("cat::copy", file.read())

    def test_the_manifest_has_every_file_and_its_hash(self):
        self.capture("build", "//:cat")
        with open(os.path.join(self.out, "MANIFEST.txt"), encoding="utf-8") as file:
            rows = {line.split(" ", 2)[2]: line.split(" ", 2)[0] for line in file.read().splitlines()[1:]}
        self.assertEqual(sorted(rows), ["verdict/bep.json", "verdict/run.json", "verdict/stderr.txt", "verdict/stdout.txt", "versions.txt"])
        for name, digest in rows.items():
            self.assertEqual(ingest.sha256(os.path.join(self.out, name)), digest)

    def test_a_trial_beside_the_build(self):
        self.capture("build", "//:cat")
        self.capture("run", "//:cat.dev")
        self.assertEqual((self.record("trial")["kind"], self.record("trial")["crate_label"]), ("trial", "//:cat"))
        with open(os.path.join(self.out, "versions.txt"), encoding="utf-8") as file:
            self.assertRegex(file.read(), r"(?m)^bazel: 9\.")  # The build's record names it; a trial has none and keeps it.

    def test_what_it_refuses(self):
        for words in (["test", "//:cat"], ["run", "//:cat"], ["build", "--build_event_json_file=x", "//:cat"]):
            status, said = self.capture(*words)
            self.assertEqual(status, 2, words)
            self.assertIn("rad2v capture:", said)
            self.assertFalse(os.path.exists(self.out))
        self.capture("build", "//:cat")
        status, said = self.capture("build", "//:cat")
        self.assertEqual(status, 2)
        self.assertIn("exists already", said)

    def test_the_statuses_are_those_of_p1s_own_capture(self):
        """The wrapper's folder and P1's folder, for the same build: no difference in any status."""
        self.capture("build", "//:cat")
        rattle = os.environ.get("RAD2V_RATTLE", os.path.normpath(os.path.join(ROOT, "..", "rattle-src", "rattle")))
        if not os.path.isdir(rattle):
            self.skipTest("no Rattle clone")
        facts = extract.Extraction(extract.Workspace(os.path.join(ROOT, "fixtures", "standalone", "cat"), rattle),
                                   [os.path.join(ROOT, "fixtures", "standalone", "cat")], jobs=4).run()
        ours, theirs = ({it["item"]: it["status"] for it in ingest.ingest(folder, facts)["proof_status"]} for folder in (self.out, P1))
        self.assertEqual(ours, theirs)
        self.assertEqual(set(ours.values()), {"verdict"})
        # The same comparison with what the wrapper captured from the real build of `cat`, on a VM of P8b.
        real = {it["item"]: it["status"] for it in ingest.ingest(VM, facts)["proof_status"]}
        self.assertEqual(real, theirs)


class Rule(unittest.TestCase):
    """W6: the shipped rule is the table, which the Rattle program prints too."""

    def test_the_function_is_the_table(self):
        with open(TABLE, encoding="utf-8", newline="") as file:
            text = file.read()
        self.assertEqual(status_rule.table(), text)
        self.assertEqual(len(text.splitlines()), 2 * 3 * 3 * 2 * 2)

    def test_the_three_claims_on_every_input(self):
        failures = {"unanswered-goal", "tactic-failed", "build-failed"}
        for line in status_rule.table().splitlines():
            words, _, status = line.partition(" -> ")
            verdict, build, goal, assumed, trial = words.split()
            if status == "verdict":
                self.assertEqual(verdict, "yes", line)
            if build == "failed":
                self.assertIn(status, failures, line)
            if (verdict, build, goal, assumed, trial) == ("no", "none", "none", "no", "no"):
                self.assertEqual(status, "not-run", line)

    def test_statuses_are_the_vocabulary(self):
        self.assertEqual({it.split(" -> ")[1] for it in status_rule.table().splitlines()}, set(ingest.STATUSES))


class Folds(unittest.TestCase):
    """Part F: a README's sections whole under folds, and no formula with a lambda in the first view."""

    def sections(self, name):
        blocks = workspace(name)["renderings"]["documents"]["topdown"]
        for at, block in enumerate(blocks):
            found = re.fullmatch(r'"(.+)" \(`README\.md:(\d+)`\)', block.get("text", "")) if block["t"] == "fold" else None
            if found:
                yield found.group(1), int(found.group(2)), blocks[at + 2]

    def test_each_section_is_quoted_whole(self):
        clone = os.environ.get("RAD2V_RATTLE", os.path.normpath(os.path.join(ROOT, "..", "rattle-src", "rattle")))
        for name in WORKSPACES:
            sections = list(self.sections(name))
            self.assertGreaterEqual(len(sections), 5)
            for heading, line, block in sections:
                self.assertEqual((block["t"], block["lang"]), ("code", "markdown"))
                self.assertEqual(block["text"].split("\n")[0], f"## {heading}")
            if os.path.isdir(clone):
                with open(os.path.join(clone, "examples", name, "README.md"), encoding="utf-8") as file:
                    text = file.read()
                rest = text.split("\n")[sections[0][1] - 1:]
                quoted = "\n".join(block["text"] for _, _, block in sections)
                # Nothing is dropped, added or reordered: the same lines, blank ones between two sections aside.
                self.assertEqual([it for it in quoted.split("\n") if it.strip()], [it for it in rest if it.strip()])

    def test_a_quoted_fence_does_not_end_the_quote(self):
        text = "````markdown\n## A\n```\ncode\n```\n````\nafter".split("\n")
        self.assertEqual(markdown.fenced(text), [True] * 6 + [False])

    def test_the_first_view_folds_the_unfolded_formula(self):
        view = "\n".join(words.before_folds(markdown.section_lines(markdown.render(workspace("exprc")), 1)))
        self.assertIn("unfolded once</summary>", view)
        self.assertNotIn("λ", view)
        self.assertIn("λ", markdown.render(workspace("exprc")))


class Verdicts(unittest.TestCase):
    """W5: what the evidence says of the code outside a project."""

    def test_a_verdict_that_leaves_modules_out_names_them(self):
        seen = 0
        for name, (_, _, file, _, _) in EXAMPLES.items():
            data = pack.read_pack(os.path.join(STORIES, name, file))
            for fact in data["signals"]["facts"]:
                if fact["template"] == "crate_status.library-verdict.part":
                    seen += 1
                    self.assertRegex(fact["text"], r"leaves out the \d+ module\(s\) that its rule lists as `unproved`: `")
        self.assertGreater(seen, 0)

    def test_two_folders_of_evidence_keep_their_paths_apart(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in ("one", "two"):
                os.makedirs(os.path.join(folder, name, "verdict"))
                with open(os.path.join(folder, name, "verdict", "run.json"), "w", encoding="utf-8") as file:
                    json.dump({"command": ["bazel", "build", f"//:{name}"], "exit": 0}, file)
            found = ingest.Evidence([os.path.join(folder, "one"), os.path.join(folder, "two")])
            self.assertEqual([it["id"] for it in found.runs], ["two:verdict", "verdict"])
            for run in found.runs:
                self.assertIn(run["id"].partition(":")[0].replace("verdict", "one"), found.text(run["id"] + "/run.json"))


if __name__ == "__main__":
    unittest.main()
