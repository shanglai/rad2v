"""P6: claim labels on prose, the generated diagnostic catalog, the Proof section in plain English, format 0.3.

No test calls a model: the claim checks replay the labels recorded in `tests/claims/`. Checks against
Rattle's clone or P1's evidence are skipped when those folders are absent; the browser checks need Chrome.
"""

import copy
import glob
import json
import os
import re
import unittest
from unittest import mock

from rad2v import catalog, claims, ingest, llm, markdown, pack, proof, wording

from . import browser, prose
from .test_p3 import EVIDENCE, RATTLE, ROOT, SCHEMA, STORIES

FIXTURE = os.path.join(ROOT, "tests", "fixtures", "p6", "cat-broken")
FILES = {"cat": "cat/cat.rad2v", "vec": "vec/vec.rad2v", "zlib-compress": "zlib-compress/compress.rad2v", "cat-broken": "cat-broken/cat-broken.rad2v"}
BLOCKS = ("What was checked", "What that means, function by function", ("What the proof rests on", "What a proof would rest on"), "What it does not tell you")
# What each provider's recorded run gets wrong: named here, so that a change shows.
MISSED = {"anthropic": ["cat06", "vec01", "vec02"], "google": ["cat06", "vec01", "vec02"]}


def example(name):
    return pack.read_pack(os.path.join(STORIES, FILES[name]))


class Claims(unittest.TestCase):
    def test_the_set(self):
        rows = prose.load(prose.SET)
        self.assertGreaterEqual(len(rows), 40)
        self.assertGreaterEqual(sum(r["verdict"] == claims.SUPPORTED for r in rows), 15)
        for row in rows:
            self.assertLessEqual(set(row["labels"]), set(claims.LABELS), row["id"])

    def test_recorded_labels_replayed(self):
        """The verdict is code's: recorded labels and facts always give the same one."""
        rows, contexts = prose.load(prose.SET), prose.load(prose.CONTEXTS)
        for provider in ("anthropic", "google"):
            with self.subTest(provider=provider):
                said = prose.load(os.path.join(ROOT, "tests", "claims", f"labels.{provider}.json"))
                self.assertEqual(said["model"], llm.TIERS[provider]["fast"]["model"])
                result = prose.score(prose.judged(rows, contexts, [said["claims"][r["id"]] for r in rows]))
                self.assertEqual(sorted(result["missed"]), MISSED[provider])
                self.assertGreaterEqual(result["recall"], 0.89)
                self.assertGreaterEqual(result["precision"], 0.89)

    def checked(self, sentence, claim):
        """check_sections on one made-up wording of vec's first model slot, with the labels given."""
        data = copy.deepcopy(example("vec"))
        data.pop("model", None)
        feature = next(f for f in data["insights"]["features"] if f.get("model_slot"))
        text = f"{sentence} [{feature['basis'][0]}]."
        section = {"google": {"provider": "google", "model": "x", "features": {feature["id"]: {"verdict": "accepted", "text": sentence + ".", "ids": feature["basis"][:1], "raw": text}}}}
        answer = [[{"subject": feature["part"], "conditional": False, "says": sentence, **claim}] if claim else None]
        with mock.patch.object(claims, "label", return_value=(answer, 0)):
            data["prose_checks"] = claims.check_sections(data, section, "out/llm_cache", 0.0, {"GOOGLE_API_KEY": "x"})
        data["model"] = section
        return data, feature, section["google"]["features"][feature["id"]]

    def test_contradicted_is_kept_and_marked(self):
        """P7: the claim check is on trial, so its verdict marks a sentence and never replaces it."""
        data, feature, row = self.checked("It is only assumed", {"label": "is-assumed"})
        self.assertEqual([it["verdict"] for it in data["prose_checks"]], [claims.CONTRADICTED])
        self.assertEqual(row["verdict"], "accepted")
        self.assertNotIn("raw", row)
        shown = markdown.render(data, "google")
        self.assertIn(f"It is only assumed ({markdown.CONTRADICTED})", shown)
        self.assertIn(f"1 kept but marked \"{markdown.CONTRADICTED}\"", shown)
        self.assertNotIn("It is only assumed", markdown.render(data))

    def test_not_established_is_kept_and_marked(self):
        data, feature, row = self.checked("It is a fine function", None)
        self.assertEqual([it["verdict"] for it in data["prose_checks"]], ["not-established"])
        self.assertEqual(row["verdict"], "accepted")
        self.assertIn(f"It is a fine function ({markdown.NOT_ESTABLISHED})", markdown.render(data, "google"))
        self.assertNotIn("It is a fine function", markdown.render(data))


class Catalog(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = catalog.Catalog()

    def test_p1s_two_named_forms(self):
        for message, code, name in (("`main` has goals that proofs/ doesn't answer", "prover::Error::Unanswered", "main"),
                                    ("`write_all` has goals that its tactic doesn't prove", "prover::Error::TacticFailed", "write_all")):
            found = self.catalog.classify(message)
            self.assertEqual((found["code"], found["names"]), (code, [name]))

    def test_unknown_text_stays_unclassified(self):
        self.assertEqual(self.catalog.classify("a text no compiler wrote zq")["code"], "unclassified")

    @unittest.skipUnless(os.path.isdir(RATTLE), "no Rattle clone")
    def test_unclassified_line_is_stored_with_its_text(self):
        with open(os.path.join(FIXTURE, "verdict", "stderr.txt"), encoding="utf-8") as file:
            text = re.sub(r"(?m)^error: .*$", "error: a text no compiler wrote zq", file.read())
        real = ingest.Evidence.text
        with mock.patch.object(ingest.Evidence, "text", lambda self, at: text if at.endswith("stderr.txt") else real(self, at)):
            data = pack.build(os.path.join(ROOT, "fixtures", "standalone", "cat"), FIXTURE, RATTLE, 1, None, variant=True).to_pack()
        failed = [f for f in data["signals"]["facts"] if f["kind"] == "status" and "a text no compiler wrote zq" in f["text"]]
        self.assertEqual({f["code"] for f in failed}, {"unclassified"})
        shown = [u["text"] for u in data["renderings"]["units"].values() if "rad2v does not know" in u.get("text", "")]
        self.assertEqual(len(shown), 1)
        self.assertIn("a text no compiler wrote zq", shown[0])

    def test_a_statuss_words_do_not_come_from_the_table(self):
        self.assertLessEqual(set(ingest.CODE_STATUS), {it["code"] for it in self.catalog.rows})

    @unittest.skipUnless(os.path.isdir(RATTLE), "no Rattle clone")
    def test_the_table_names_the_clones_commit(self):
        self.assertEqual(self.catalog.commit, catalog.pinned_commit(RATTLE))


class Proof(unittest.TestCase):
    """N8 on the committed viz files."""

    def test_the_structure_of_each_crate(self):
        for name in FILES:
            data = example(name)
            units, facts = data["renderings"]["units"], {f["id"]: f for f in data["signals"]["facts"]}
            blocks, crates = data["renderings"]["documents"]["proof"], 0
            # The last level-3 heading is Rattle's own caveats: once per project (P7).
            starts = [i for i, b in enumerate(blocks) if b["t"] == "h" and b["level"] == 3]
            self.assertEqual([blocks[i]["text"] for i in starts if blocks[i]["text"] == proof.CAVEATS], [proof.CAVEATS])
            self.assertEqual(blocks[starts[-1]]["text"], proof.CAVEATS)
            for start, end in zip(starts, starts[1:]):
                part, crates = blocks[start:end], crates + 1
                with self.subTest(project=name, crate=part[0].get("text")):
                    heads = [b["text"] for b in part if b["t"] == "h" and b["level"] == 4]
                    self.assertEqual(len(heads), 4)
                    for want, got in zip(BLOCKS, heads):
                        self.assertIn(got, want if isinstance(want, tuple) else (want,))
                    self.assertEqual(sum("fold" in b for b in part), 1)
                    for b in part:
                        for u in ([b["u"]] if "u" in b else []) + b.get("rows", []):
                            self.assertTrue(units[u]["ids"], u)
                            self.assertLessEqual(set(units[u]["ids"]), set(facts))
                    rows = [units[u] for b in part if b["t"] == "table" for u in b["rows"]]
                    for row in rows:
                        self.assertRegex(row["cells"][1], r"^(Proved|Not proved|Assumed)")
                        self.assertTrue(row["cells"][2].strip())
                        self.assertNotRegex(" ".join(row["cells"]), r"bazel|sha256|Exit status|\.json|stderr")
            self.assertEqual(crates, len(data["project"]["crates"]))
            rows = [units[u]["nodes"][0] for b in blocks if b["t"] == "table" for u in b["rows"]]
            self.assertEqual(sorted(rows), sorted(f["id"] for f in data["signals"]["functions"]))

    def test_no_word_lint_violation_and_no_model(self):
        for name in FILES:
            data = example(name)
            self.assertEqual(wording.lint_pack(data), [], name)
            shown = {u for b in data["renderings"]["documents"]["proof"] for u in ([b["u"]] if "u" in b else []) + b.get("rows", [])}
            self.assertFalse([u for u in shown if data["renderings"]["units"][u].get("source") == "model"], name)

    def test_what_is_not_claimed_follows_the_axes(self):
        for name in FILES:
            data = example(name)
            units = data["renderings"]["units"]
            cell = {units[u]["nodes"][0]: units[u]["cells"][2] for b in data["renderings"]["documents"]["proof"] if b["t"] == "table" for u in b["rows"]}
            for f in data["signals"]["functions"]:
                self.assertEqual("hat it ends" in cell[f["id"]], "may-not-end" in f["behavior"], f["name"])

    def test_a_broken_build(self):
        data = example("cat-broken")
        by_name = {f["name"]: f for f in data["signals"]["functions"]}
        self.assertEqual({f["status"] for f in by_name.values()}, {"build-failed"})
        units = data["renderings"]["units"]
        said = {units[u]["nodes"][0]: units[u]["cells"][1] for b in data["renderings"]["documents"]["proof"] if b["t"] == "table" for u in b["rows"]}
        self.assertIn("the compiler's error names this function", said[by_name["main"]["id"]])
        self.assertNotIn("names this function", said[by_name["copy"]["id"]])
        codes = {f.get("code") for f in data["signals"]["facts"] if f["kind"] == "status" and f.get("value") == "build-failed"}
        self.assertIn("antt::Finding::MissingFieldsOfARecord", codes)

    @unittest.skipUnless(os.path.isdir(RATTLE), "no Rattle clone")
    def test_quotes_are_rattles_bytes(self):
        texts = {}
        for name in FILES:
            data = example(name)
            quotes = [f for f in data["signals"]["facts"] if f["kind"] == "toolchain"]
            self.assertTrue(0 < len(quotes) <= 6)
            for fact in quotes:
                path, line = data["files"][fact["at"][0]]["path"], fact["at"][1]
                if path not in texts:
                    with open(os.path.join(RATTLE, "..", path[8:]) if path.startswith("@rattle/") else os.path.join(RATTLE, path), "rb") as file:
                        texts[path] = file.read()
                quote = fact["original"].encode("utf-8")
                self.assertIn(quote, b"\n".join(texts[path].split(b"\n")[line - 1:]))
                self.assertIn(quote, fact["text"].encode("utf-8"))


class Format(unittest.TestCase):
    def test_every_example_validates(self):
        try:
            import jsonschema
        except ImportError:
            self.skipTest("jsonschema is not installed")
        with open(SCHEMA, encoding="utf-8") as file:
            validator = jsonschema.Draft202012Validator(json.load(file))
        for name in FILES:
            self.assertEqual([it.message[:200] for it in validator.iter_errors(example(name))], [], name)

    def test_the_story_comes_from_the_file_alone(self):
        for name in FILES:
            with open(os.path.join(STORIES, name, "STORY.md"), encoding="utf-8", newline="") as file:
                self.assertEqual(markdown.render(example(name)), file.read(), name)


PAGE = """(() => { const out = {}; showTab('proof');
  out.folded = [...document.querySelectorAll('details.fold')].map(d => d.open); out.rows = {};
  for (const [fn, u] of Object.entries(PROOFROW)) { selectUnit(u, true); rad2vIso.settle && rad2vIso.settle();
    const lit = [...document.querySelectorAll('#isoworld .pillar.hl, #isoworld .pillar.sel')].map(e => Object.keys(ISO.els).find(k => ISO.els[k] === e).slice(7)), p = ISO.els['pillar:' + fn];
    out.rows[fn] = {lit, cls: p.getAttribute('class'), title: titleOf('pillar:' + fn), cell: UNITS[u].cells[1], selected: selKey()}; }
  return JSON.stringify(out); })()"""


@unittest.skipUnless(browser.available(), "no Chrome or websocket-client")
class Page(unittest.TestCase):
    def test_a_proof_row_selects_its_function_and_lights_its_pillar(self):
        b = browser.Browser(1600, 1000)
        try:
            for name in ("cat-broken", "vec"):
                b.open(os.path.join(STORIES, name, "index.html"))
                found = json.loads(b.js(PAGE))
                self.assertEqual(set(found["folded"]), {False})
                for fn, row in found["rows"].items():
                    self.assertEqual((row["lit"], row["selected"]), ([fn], fn))
                    self.assertIn(row["cell"].replace("`", "")[:60], row["title"])
                    self.assertEqual("st-failed" in row["cls"], name == "cat-broken")
                self.assertEqual(b.errors(), [])
        finally:
            b.close()


if __name__ == "__main__":
    unittest.main()
