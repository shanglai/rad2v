"""P7: a Proof tab anyone can read, the claim check on trial, the library's status, what leaves the machine, workspaces.

No test calls a model. The page checks need Chrome; the workspace checks read the committed viz files.
"""

import copy
import io
import json
import os
import re
import subprocess
import tempfile
import unittest
from unittest import mock

from rad2v import claims, llm, markdown, pack, proof

from . import browser, prose
from .test_p3 import ROOT, SCHEMA, STORIES
from .test_p6 import FILES, example

BLIND = os.path.join(ROOT, "tests", "claims", "blind")
WORKSPACES = {"zlib": "zlib", "exprc": "exprc"}
CAUSAL = re.compile(r"\b(because|so|therefore|thus|hence|caused?|causes|due to|why|leads? to|results? in)\b", re.I)


def workspace(name):
    folder = os.path.join(STORIES, name)
    found = [it for it in sorted(os.listdir(folder)) if ".rad2v" in it] if os.path.isdir(folder) else []
    return pack.read_pack(os.path.join(folder, found[0])) if found else None


def proof_units(data):
    units = data["renderings"]["units"]
    return [(b, units[u]) for b in data["renderings"]["documents"]["proof"] for u in ([b["u"]] if "u" in b else []) + b.get("rows", [])]


def visible(lines):
    """The words a reader sees before opening a fold: no ids, no link targets."""
    text = re.sub(r"<details>.*?</details>", "", "\n".join(lines), flags=re.S)
    text = re.sub(r"\]\(#[^)]*\)", "]", re.sub(r"\[([A-Z]\d+(, )?)+\]", "", text))
    text = re.sub(r"[|#-]+", " ", re.sub(r"\| [A-Z]\d+(, [A-Z]\d+)* \|$", "|", text, flags=re.M))
    return len(re.findall(r"\S*\w\S*", text))


def shown_lines(lines):
    """A Markdown section's lines that show before any fold is opened."""
    count, depth = 0, 0
    for line in lines:
        if line.strip() == "<details>":
            count, depth = count + (depth == 0), depth + 1
        elif line.strip() == "</details>":
            depth -= 1
        elif depth == 0:
            count += 1
    return count


class ProofTab(unittest.TestCase):
    """S1 and S2, on the committed viz files."""

    def test_no_promise_is_repeated_across_a_crates_rows(self):
        for name in FILES:
            for b, _ in [(b, u) for b, u in proof_units(example(name)) if b["t"] == "table"]:
                units, seen = example(name)["renderings"]["units"], {}
                for r in b["rows"]:
                    body = re.sub(r"^(?:Proved|Assumed[^:]*|Not proved.*?Its contract states): ", "", units[r]["cells"][1])
                    for sentence in re.split(r"(?<=\.) (?=[A-Z])", body):
                        if not sentence.startswith(("It needs", "Nothing of its own", "What is said above")):
                            seen.setdefault(sentence, []).append(r)
                self.assertEqual({k: v for k, v in seen.items() if len(v) > 1 and "above" not in k}, {}, name)

    def test_the_caveats_come_once(self):
        for name in FILES:
            data = example(name)
            quotes = [u for _, u in proof_units(data) if any(i[0] == "Q" for i in u["ids"])]
            self.assertEqual(len(quotes), 6, name)
            heads = [b["text"] for b in data["renderings"]["documents"]["proof"] if b["t"] == "h"]
            self.assertEqual(heads.count(proof.CAVEATS), 1)

    def test_every_unfolded_name_says_how(self):
        for name in FILES:
            ids = {f["id"]: f for f in example(name)["signals"]["facts"]}
            for _, unit in proof_units(example(name)):
                for word, ident, how in unit.get("names", []):
                    self.assertIn(how, ("template", "author", "original"))
                    if how == "original":
                        self.assertIn("no plain wording yet", " ".join(unit.get("cells", []) + [unit.get("text", "")] + unit.get("more", [])))
                    if ident:
                        self.assertIn(ident, ids)

    def test_every_sentence_has_ids_and_no_model_words_it(self):
        for name in FILES:
            for _, unit in proof_units(example(name)):
                self.assertTrue(unit["ids"])
                self.assertNotEqual(unit.get("source"), "model")

    def test_cats_words_and_lines(self):
        lines = markdown.section_lines(markdown.render(example("cat")), 3)
        self.assertLessEqual(visible(lines), 400)

    def test_rows_are_short(self):
        """At most two sentences of what is proved, then the needs."""
        for name in FILES:
            for b, unit in proof_units(example(name)):
                if b["t"] == "table":
                    self.assertLessEqual(unit["cells"][1].count(" It needs"), 1)

    def test_a_missing_item_is_two_facts_side_by_side(self):
        units = [u for _, u in proof_units(example("cat-broken")) if "side by side" in u.get("text", "")]
        self.assertEqual(len(units), 1)
        text = units[0]["text"]
        self.assertIn("abort-allowed", text)
        self.assertIn("src/main.rt:48", text)
        self.assertIsNone(CAUSAL.search(text), text)
        self.assertEqual({i[0] for i in units[0]["ids"]}, {"S", "X"})
        described = [u for _, u in proof_units(example("cat-broken")) if "The compiler's line:" in u.get("text", "")]
        self.assertIn("MissingFieldsOfARecord", described[0]["text"])


class Trial(unittest.TestCase):
    """S3: the claim check marks and never replaces, and a contract's names are not calls."""

    FACTS = {
        "C1": {"kind": "contract", "text": "Its `for` clause (named `x86-64-v4+vbmi2+vnni+vpopcntdq`): `specs.in_avx512 width64`.", "original": "specs.in_avx512 width64", "subject": "F1", "clause_kind": "for", "clause_name": "x86-64-v4+vbmi2+vnni+vpopcntdq"},
        "C2": {"kind": "contract", "text": "Its `for` clause (named `x86-64-v3`): `specs.copy`.", "original": "specs.copy", "subject": "F1", "clause_kind": "for", "clause_name": "x86-64-v3"},
        "C13": {"kind": "contract", "text": "The caller must ensure, before the call (named `clones_equal`): `specs.IsEquality T-Clone.is_clone`.", "original": "specs.IsEquality T-Clone.is_clone", "subject": "F1", "clause_kind": "requires", "clause_name": "clones_equal"},
        "C7": {"kind": "contract", "text": "The caller must ensure, before the call (named `twice`): `W-Write.Allows ((W-Write.written writer.old).bytes ++ specs.greetings)`.",
               "original": "W-Write.Allows ((W-Write.written writer.old).bytes ++ specs.greetings)", "subject": "F1", "clause_kind": "requires", "clause_name": "twice"},
    }

    def verdict(self, sentence, cited, claim):
        ctx = claims._finish(copy.deepcopy(self.FACTS), {"F1": {"name": "f", "behavior": "total", "panics": "never", "io": "confined", "status": "verdict", "calls": ["g"], "opaque": False}})
        for f in ctx["functions"].values():
            f["io_clause"] = f["spec"] = False
        return claims.judge(ctx, sentence, cited, [{"subject": "F1", "conditional": False, "says": sentence, **claim}])[0]

    def test_p6s_four_false_alarms(self):
        for sentence, cited, claim in (
            ("The `for` clause is named `x86-64-v4+vbmi2+vnni+vpopcntdq` and reads `specs.in_avx512 width64`. [C1]", ["C1"], {"label": "does-io"}),
            ("The caller must ensure, before each call named `clones_equal`, that `specs.IsEquality T-Clone.is_clone` holds.", ["C13"], {"label": "calls", "callee": "clones_equal"}),
            ("The `for` clause named `x86-64-v3` uses `specs.copy` [C2].", ["C2"], {"label": "calls", "callee": "specs.copy"}),
            ("Before each call named `twice`, the caller must ensure `W-Write.Allows ((W-Write.written writer.old).bytes ++ specs.greetings)` [C7].", ["C7"], {"label": "calls", "callee": "twice"}),
        ):
            with self.subTest(sentence=sentence):
                self.assertNotEqual(self.verdict(sentence, cited, claim), claims.CONTRADICTED)

    def test_a_real_wrong_call_and_real_io_still_show(self):
        self.assertEqual(self.verdict("It calls `h`. [C2]", ["C2"], {"label": "calls", "callee": "h"}), claims.CONTRADICTED)
        self.assertEqual(self.verdict("It writes `specs.copy` to standard output. [C2]", ["C2"], {"label": "does-io"}), claims.CONTRADICTED)

    def test_no_verdict_rejects_a_feature(self):
        """Whatever the labels, `check_sections` changes no text and no feature's verdict."""
        data = copy.deepcopy(example("vec"))
        data.pop("model", None)
        slots = [f for f in data["insights"]["features"] if f.get("model_slot")][:3]
        section = {"google": {"provider": "google", "model": "x", "features": {f["id"]: {
            "verdict": "accepted", "text": "It is only assumed.", "ids": f["basis"][:1], "raw": f"It is only assumed [{f['basis'][0]}]."} for f in slots}}}
        before = {k: (v["verdict"], v["text"]) for k, v in section["google"]["features"].items()}
        answer = lambda client, ctx, rows: ([[{"label": "is-assumed", "subject": f["part"], "conditional": False}] for f in slots], 0)
        with mock.patch.object(claims, "label", side_effect=answer):
            checks = claims.check_sections(data, section, "out/llm_cache", 0.0, {"GOOGLE_API_KEY": "x"})
        self.assertIn(claims.CONTRADICTED, {it["verdict"] for it in checks})
        self.assertEqual({k: (v["verdict"], v["text"]) for k, v in section["google"]["features"].items()}, before)


@unittest.skipUnless(os.path.isdir(BLIND), "no blind set")
class Blind(unittest.TestCase):
    """S4. No test here says how many sentences got which verdict."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(BLIND, "sentences.md"), encoding="utf-8") as file:
            cls.page = file.read()
        cls.checker = prose.load(os.path.join(BLIND, "checker.json"))

    def test_200_numbered_sentences_with_facts(self):
        self.assertEqual([int(it) for it in re.findall(r"(?m)^## (\d+)$", self.page)], list(range(1, 201)))
        for entry in re.split(r"(?m)^## \d+$", self.page)[1:]:
            self.assertEqual(len(re.findall(r"(?m)^> ", entry)), 1)
            self.assertRegex(entry, r"(?m)^- \[[A-Z]\d+\] |It cites no fact\.")

    def test_no_verdict_writer_or_label(self):
        for word in ("not-established", "not established", "contradicted", "haiku", "gemini", "flash", "claude", "anthropic", "google", "word lint", "labelled", "does-io", "is-proved", "never-panics"):
            self.assertNotIn(word, self.page.lower())
        self.assertNotRegex(self.page, r"(?i)\bsupported\b")

    def test_three_verdict_sets_under_the_same_numbers(self):
        numbers = {str(n) for n in range(1, 201)}
        self.assertEqual(set(self.checker["word_lint"]["verdicts"]), numbers)
        self.assertEqual(set(self.checker["haiku"]["verdicts"]), numbers)
        self.assertTrue(set(self.checker["flash_lite"]["verdicts"]) < numbers)


class Disclosure(unittest.TestCase):
    """S7: nothing is sent without `--llm`, and the notice comes before the first call."""

    ROWS = [{"provider": "anthropic", "model": llm.HAIKU, "for": "wording 2 feature(s)", "usd": 0.0012}]

    def test_the_notice(self):
        out = io.StringIO()
        self.assertTrue(llm.disclose(self.ROWS, 0.25, yes=True, out=out))
        for piece in ("anthropic", llm.HAIKU, "0.0012 USD", "contracts", "source excerpts", "free-tier"):
            self.assertIn(piece, out.getvalue())

    def test_it_waits_and_can_stop(self):
        def closed():
            raise EOFError
        self.assertTrue(llm.disclose(self.ROWS, 0.25, ask=lambda: "", out=io.StringIO()))
        for ask in (lambda: "no", closed):
            out = io.StringIO()
            self.assertFalse(llm.disclose(self.ROWS, 0.25, ask=ask, out=out))
            self.assertIn("nothing was sent", out.getvalue())

    def test_the_notice_prints_before_the_first_call(self):
        """A fake provider that records what stderr held when it was called."""
        with tempfile.TemporaryDirectory() as folder:
            client, err, seen = llm.Client("anthropic", folder, 1.0), io.StringIO(), []

            def fake(system, prompt):
                seen.append(err.getvalue())
                return "words", {"input": 1, "output": 1}
            with mock.patch.object(llm, "_told", set()), mock.patch.object(client, "_anthropic", fake), \
                    mock.patch.object(client, "estimate", return_value=0.001), mock.patch("sys.stderr", err):
                client.ask("s", "p")
            self.assertIn("sending to anthropic", seen[0])

    def test_a_build_without_llm_makes_no_client(self):
        with mock.patch.object(llm, "Client", side_effect=AssertionError("a model client was made")):
            self.assertEqual(pack.worded(None, mock.Mock(llm="")), (None, []))

    def test_a_build_with_llm_stops_when_the_answer_is_not_enter(self):
        given = mock.Mock(llm="anthropic", budget=0.25, yes=False, cache="out/llm_cache")
        with mock.patch("rad2v.wording.estimate", return_value=self.ROWS), mock.patch("builtins.input", return_value="n"), \
                mock.patch("sys.stderr", io.StringIO()), mock.patch.object(llm, "Client", side_effect=AssertionError("called")):
            with mock.patch.object(llm.disclose, "__defaults__", (False, lambda: "n", None)):
                self.assertRaises(SystemExit, pack.worded, None, given)

    def test_the_readme_says_so(self):
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as file:
            text = file.read()
        for piece in ("What leaves your machine", "--llm", "--yes", "free-tier", "enterprise"):
            self.assertIn(piece, text)


class Library(unittest.TestCase):
    """S5: the Proof tab's sentence and the map's outline read the same fact."""

    def test_each_leaf_has_the_status_that_the_proof_tab_cites(self):
        for name in FILES:
            data = example(name)
            facts = {f["id"]: f for f in data["signals"]["facts"]}
            cited = {i for _, u in proof_units(data) for i in u["ids"]}
            for process in data["insights"]["tree"]["processes"]:
                for leaf in process["leaves"]:
                    self.assertEqual(facts[leaf["status"]]["kind"], "status")
                    if leaf["origin"] == "library":
                        self.assertIn(leaf["status"], cited, (name, leaf["name"]))
                        self.assertTrue(facts[leaf["status"]]["value"].startswith("library-"))


class Workspace(unittest.TestCase):
    """S6 and S10 on the committed workspaces."""

    def test_each_validates_and_its_story_is_the_files(self):
        import jsonschema
        with open(SCHEMA, encoding="utf-8") as file:
            validator = jsonschema.Draft202012Validator(json.load(file))
        for name in WORKSPACES:
            data = workspace(name)
            with self.subTest(project=name):
                self.assertIsNotNone(data)
                self.assertEqual([it.message[:200] for it in validator.iter_errors(data)], [])
                with open(os.path.join(STORIES, name, "STORY.md"), encoding="utf-8", newline="") as file:
                    self.assertEqual(markdown.render(data), file.read())

    def test_the_top_down_story_is_short_and_names_every_crate(self):
        for name in WORKSPACES:
            data = workspace(name)
            lines = markdown.section_lines(markdown.render(data), 1)
            self.assertLessEqual(shown_lines(lines), 90, name)
            text = "\n".join(lines)
            for crate in data["project"]["crates"]:
                self.assertIn(f"`{data['project']['labels'][crate]}` (", text)

    def test_folds_are_balanced(self):
        for name in WORKSPACES:
            for key, blocks in workspace(name)["renderings"]["documents"].items():
                depth = 0
                for b in blocks:
                    depth += {"fold": 1, "end": -1}.get(b["t"], 0)
                    self.assertGreaterEqual(depth, 0)
                self.assertEqual(depth, 0, (name, key))

    def test_the_first_proof_line_counts_the_crates(self):
        for name in WORKSPACES:
            data = workspace(name)
            first = proof_units(data)[0][1]["text"]
            self.assertRegex(first, rf"^Proof: \d+ of {len(data['project']['crates'])} crates proved")


class QuotedWords(unittest.TestCase):
    """The standing lint skips an author's quoted words, and nothing beside them."""

    def test_only_the_quote_is_skipped(self):
        from rad2v import wording
        data = example("vec")
        block = next(b for b in data["renderings"]["documents"]["topdown"] if b["t"] == "li")
        note = next(f for f in data["signals"]["facts"] if f["kind"] == "comment")
        note["original"] = "It reads standard input."
        for text, count in ((f"\"{note['original']}\" (author's words)", 0), (f"\"{note['original']}\" (author's words) It writes to standard output", 1),
                            (f"\"{note['original']}\"", 1)):
            data["renderings"]["units"][block["u"]].update(text=text, ids=[note["id"]])
            found = [it for it in wording.lint_pack(data) if it["rule"] == "L4"]
            self.assertEqual(len({it["line"] for it in found}), count, text)


class Reexports(unittest.TestCase):
    """A call by a name that another crate re-exports goes to the function itself (Part D)."""

    FILES = {
        "bazel/rules.bzl": "", "MODULE.bazel": 'module(name = "rattle")\n', "library/core/BUILD.bazel": "",
        "ws/app/BUILD.bazel": 'rattle_binary(name = "app", uses_core = False, deps = ["//ws/kit"])\n',
        "ws/app/src/main.rt": "use kit::near;\nfn main() { kit::decode(1); near(2); kit::hidden(3); kit::round(4) }\n",
        "ws/kit/BUILD.bazel": 'rattle_library(name = "kit", uses_core = False, deps = [])\n',
        "ws/kit/src/lib.rt": "mod inner;\npub use inner::{decode, deep as near};\npub use crate::round;\npub fn other() {}\n",
        "ws/kit/src/inner.rt": "pub fn decode(a: u8) {}\npub fn deep(a: u8) {}\nfn hidden(a: u8) {}\n",
    }

    def test_followed_but_never_guessed(self):
        import tempfile
        from rad2v import extract
        with tempfile.TemporaryDirectory() as folder:
            for path, text in self.FILES.items():
                full = os.path.join(folder, path)
                os.makedirs(os.path.dirname(full), exist_ok=True)
                with open(full, "w", encoding="utf-8", newline="\n") as file:
                    file.write(text)
            facts = extract.extract([os.path.join(folder, "ws")])
        found = {it["name"]: it["target"] for it in facts["calls"]}
        self.assertEqual(found, {"kit::decode": "ws/kit|inner-decode", "near": "ws/kit|inner-deep", "kit::hidden": None, "kit::round": None})


if __name__ == "__main__":
    unittest.main()
