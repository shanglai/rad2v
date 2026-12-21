"""P2's tests: templates (A2), the contradiction lint (A3) and meaning (A1). The story gates K4/K5 moved to test_p3.

    python -m unittest tests.test_story_p2

The story tests read the committed fixture `fixtures/standalone/cat` and need Rattle's clone
(`RAD2V_RATTLE`, default `../rattle-src/rattle`) for its library; they are skipped without it. The
evidence folder (`RAD2V_EVIDENCE`) is used when present. K4 runs the CLI twice in subprocesses with
different `PYTHONHASHSEED` values and compares bytes.
"""

import glob
import json
import os
import subprocess
import sys
import tempfile
import unittest

from rad2v import lint
from rad2v import templates as tpl

from . import story_check

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CAT = os.path.join(ROOT, "fixtures", "standalone", "cat")
RATTLE = os.environ.get("RAD2V_RATTLE", os.path.join(ROOT, "..", "rattle-src", "rattle"))
EVIDENCE = os.environ.get("RAD2V_EVIDENCE", os.path.join(ROOT, "..", "rattle-evidence", "p1-2026-12-21", "evidence"))
STORIES = os.path.join(ROOT, "examples", "stories")
HAVE_RATTLE = os.path.isdir(os.path.join(RATTLE, "library"))


class Templates(unittest.TestCase):
    def test_every_template_renders_its_example(self):
        self.assertGreater(len(tpl.T), 60)
        for ident, entry in tpl.T.items():
            fields, expected = entry["example"]
            with self.subTest(template=ident):
                self.assertIn(entry["kind"], tpl.KINDS)
                self.assertEqual(tpl.render(ident, **fields), expected)

    def test_trivial_bodies_get_a_meaning_and_others_stay_original(self):
        self.assertEqual(tpl.clause_sentence("panics_only_if", "⊥")[0], "clause.panics_only_if.never")
        self.assertEqual(tpl.clause_sentence("always io", "⊤")[0], "clause.always io.trivial")
        ident, text = tpl.clause_sentence("ensures", "Copying (ι in) (ι out)")
        self.assertEqual(ident, "clause.ensures")
        self.assertIn("Copying (ι in) (ι out)", text)
        self.assertEqual(tpl.clause_sentence("weird kind", "x")[0], "clause.other")


def subject(**fields):
    base = {"name": "main", "behavior": "total", "panics": "never", "status": "verdict", "has_io_clause": True, "io": "confined"}
    base.update(fields)
    return base


class Lint(unittest.TestCase):
    # P1 probe entry 1 (reports/P1-llm-probe.md): zlib/sized `main`, behavior may-panic-may-not-end,
    # contract `always io { ⊤ }`. The sentence is false and must be rejected.
    PROBE_1 = ("This function guarantees that it will always complete its execution without violating any "
               "input or output constraints [C1].")

    def test_p1_probe_entry_1_is_rejected(self):
        sized = subject(behavior="may-panic-may-not-end", panics="may", status="verdict")
        rules = [it[0] for it in lint.check(self.PROBE_1, [sized], {"names_files": False})]
        self.assertIn("L1", rules)

    def test_negation_is_not_a_claim(self):
        loops = subject(behavior="may-not-end")
        self.assertEqual(lint.check("It does not terminate when the input never ends [C1].", [loops], {}), [])
        self.assertEqual(lint.check("It is not proved [S1].", [subject(status="not-run")], {}), [])

    def test_each_rule(self):
        cases = [
            ("L1", "It always returns [C1].", subject(behavior="may-not-end")),
            ("L2", "It never panics [C1].", subject(panics="may")),
            ("L3", "This function is verified [S1].", subject(status="assumed")),
            ("L4", "It reads from standard input [C1].", subject(has_io_clause=False)),
            ("L5", "A file copying utility [A1].", subject()),
        ]
        for rule, sentence, who in cases:
            with self.subTest(rule=rule):
                self.assertEqual([it[0] for it in lint.check(sentence, [who], {"names_files": False})], [rule])
                fine = {"L1": subject(), "L2": subject(), "L3": subject(), "L4": subject(), "L5": subject()}[rule]
                project = {"names_files": rule == "L5"}
                self.assertEqual(lint.check(sentence, [fine], project), [])

    def test_file_descriptor_words_and_cited_originals(self):
        self.assertEqual(lint.check("It writes to file 1 [C1].", [subject()], {"names_files": False}), [])
        self.assertEqual(lint.check("It owns the file [D2].", [subject()], {"names_files": False},
                                    originals=["-- An open file: no `File`."]), [])

    def test_template_wording_is_not_a_claim(self):
        quiet = subject(has_io_clause=False)
        for sentence in ("rad2v reads `encode`'s IO as confined: it does no IO beyond what its clauses allow [R1].",
                         "The author says, of the file `specs/Lib.antt`: \"What it claims.\" [A1]",
                         "Each source file is read once [R2]."):
            with self.subTest(sentence=sentence):
                self.assertEqual(lint.check(sentence, [quiet], {"names_files": False}), [])

    def test_names_files(self):
        self.assertTrue(lint.names_files(["let f = File::open(path);"]))
        self.assertFalse(lint.names_files(["io-read 0 buf"]))


# P2's story tests (K4, K5, the viewer) read `story.json`, retired in P3: their successors, on the
# viz file, are in `tests/test_p3.py` (M0, M5, M7).


if __name__ == "__main__":
    unittest.main()
