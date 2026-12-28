"""P8a: honest headlines, the theorem in words, formulas by content, calls by type, one crate at a time.

No test calls a model. The map's checks need Chrome; the others read the committed viz files.
"""

import os
import re
import subprocess
import tempfile
import unittest

from rad2v import antt_words, extract, markdown, pack, viewer
from rad2v import templates as tpl

from . import browser, iso_gates, words
from .examples import BIG, EXAMPLES, ROOT, STORIES
from .test_p6 import example
from .test_p7 import CAUSAL, WORKSPACES, proof_units, workspace


def facts(data):
    return {f["id"]: f for f in data["signals"]["facts"]}


def every():
    for name, (_, _, file, _, _) in EXAMPLES.items():
        yield name, pack.read_pack(os.path.join(STORIES, name, file))


def first_view(name):
    return "\n".join(words.before_folds(markdown.section_lines(markdown.render(workspace(name)), 1)))


class Headline(unittest.TestCase):
    """U1: a count of proved crates never stands without the code it leaves out."""

    def test_every_called_crate_outside_is_named_in_the_proof_line(self):
        """With a verdict or without one (P8b): the line names each crate outside the project that its functions call."""
        for name, data in every():
            outside = data["project"]["outside"]
            self.assertEqual(bool(outside), name != "status-rule", name)  # Its functions call only each other, and `println!`.
            topdown = [data["renderings"]["units"][b["u"]] for b in data["renderings"]["documents"]["topdown"] if b["t"] == "li"]
            line = next(u for u in topdown if u["text"].startswith("Proof: "))
            for it in outside:
                with self.subTest(project=name, crate=it["crate"]):
                    self.assertIn(f"`{it['name'] if it['origin'] == 'library' else it['crate']}`", line["text"])
                    self.assertIn(it["status"], line["ids"])

    def test_zlibs_three_outside_crates(self):
        data = workspace("zlib")
        line = proof_units(data)[0][1]["text"]
        for crate in ("third_party/adler2/checksum", "third_party/lean-zip/lean_deflate", "third_party/lean-zip/lean_inflate"):
            self.assertIn(f"`{crate}` (1 function)", line)
        self.assertNotRegex(line, r"\d+ of \d+ crates proved")

    def test_every_resolved_call_out_of_the_project_is_in_the_list(self):
        """The list is not a sample: each leaf of each process belongs to a crate that it names."""
        for name, data in every():
            origins = {it["origin"] for it in data["project"]["outside"]}
            for process in data["insights"]["tree"]["processes"]:
                for leaf in process["leaves"]:
                    self.assertIn(leaf["origin"], origins, (name, leaf["name"]))


class FirstView(unittest.TestCase):
    """U2: what a workspace's story says before any fold is opened."""

    def test_the_readmes_headings_in_order_with_their_lines(self):
        for name in WORKSPACES:
            text = first_view(name)
            found = re.findall(r"<summary>\"([^\"]+)\" \(<code>README\.md:(\d+)</code>\)</summary>", text)
            lines = [int(n) for _, n in found]
            self.assertEqual(lines, sorted(lines))
            for heading in ("The Top-Level Theorem", "What is Trusted"):
                self.assertIn(heading, [it for it, _ in found], name)

    def test_exprcs_theorem(self):
        text = first_view("exprc")
        self.assertIn("every fair run prints the text, does nothing else and exits with zero", text)
        self.assertIn("`text` is `twin.interpret expr`", text)
        self.assertRegex(text, r"`twin\.interpret` is what the function `interpret` returns")

    def test_the_variant_and_the_shared_contract(self):
        text = first_view("zlib")
        self.assertIn("`examples/zlib/BUILD.bazel:27`", text)
        self.assertIn("one of 3 crates", text)
        self.assertIn("These 3 crates state the same contract", text)
        self.assertNotIn("same theorem", text)

    def test_every_sentence_ends_in_ids_that_resolve(self):
        for name in WORKSPACES:
            known = facts(workspace(name))
            for line in first_view(name).splitlines():
                if line.startswith("- "):
                    found = re.search(r"\[((?:[A-Z]\d+(?:, )?)+)\]$", line)
                    self.assertTrue(found, line[-120:])
                    self.assertTrue(set(found.group(1).split(", ")) <= set(known))


class Conditions(unittest.TestCase):
    """U3: a template never drops a part of a clause and never adds a cause."""

    SKIPPED = {"λ", "elim", "let", "in", "result", "_"}
    WORDED = {"Ok": ("on success",), "Err": ("on failure", "on `Error."), "Unit": ("nothing is asked",)}  # Names that a template says in words.

    def kept(self, text, said):
        names = {t for kind, t, _, _ in antt_words.tokens(text) if re.match(r"[^\W_][\w.-]*$", t)} - self.SKIPPED
        return {it for it in names if not re.search(rf"(?<![\w-]){re.escape(it)}(?![\w-])", said) and not any(w in said for w in self.WORDED.get(it, ()))}

    def test_every_template_keeps_every_name_of_its_example(self):
        for ident, (_, sample) in antt_words.TEMPLATES.items():
            if sample:
                text, expected = sample
                with self.subTest(template=ident):
                    self.assertEqual(self.kept(text, expected), set())
                    self.assertIsNone(CAUSAL.search(re.sub(r"`[^`]*`|it is not so that", "", expected)))

    def test_every_worded_clause_of_the_examples_keeps_every_name(self):
        count, conditions = 0, 0
        for name, data in every():
            for fact in data["signals"]["facts"]:
                if not fact.get("clause_kind") or not fact.get("original"):
                    continue
                worded = antt_words.word(" ".join(fact["original"].split()))
                if not worded:
                    continue
                count += 1
                self.assertEqual(self.kept(fact["original"], worded[0]), set(), (name, fact["id"], fact["original"], worded[0]))
                if "body.implies" in worded[1]:
                    conditions += 1
                    self.assertIn("if ", worded[0])
        self.assertGreater(count, 300)
        self.assertGreater(conditions, 10)

    def test_decompresss_result_by_cases(self):
        text = first_view("zlib")
        line = next(it for it in text.splitlines() if "`decompress` of `zip`: When it returns" in it)
        self.assertLess(line.index("on success with `n`"), line.index("on `Error.Invalid`"))
        self.assertLess(line.index("on `Error.Invalid`"), line.index("on `Error.TooSmall`"))
        self.assertNotIn("elim", line)


class Lint(unittest.TestCase):
    """The word lint reads "what the function `f` returns, by its contract" as the source of a value, and nothing more."""

    def test_only_the_source_of_a_value_is_left_out(self):
        from rad2v import wording
        data = workspace("exprc")
        block = next(b for b in data["renderings"]["documents"]["topdown"] if b["t"] == "li")
        known = {f["name"]: f["id"] for f in data["signals"]["functions"]}
        source, writer = known["interpret"], known["write_all"]
        note = " `interpret`: what the function `interpret` returns, by its contract"
        for text, ids, count in ((f"It writes to standard output.{note}", [writer, source], 0),
                                 ("It writes to standard output", [writer, source], 1),
                                 (f"{note} and writes to standard output", [source], 1)):
            data["renderings"]["units"][block["u"]].update(text=text.replace("output. ", "output: "), ids=ids)
            found = [it for it in wording.lint_pack(data) if it["rule"] == "L4"]
            self.assertEqual(len({it["line"] for it in found}), count, text)


class Calls(unittest.TestCase):
    """U4: a call is resolved from the receiver's type and the library's source, never by name alone."""

    FILES = {
        "bazel/rules.bzl": "", "MODULE.bazel": 'module(name = "rattle")\n', "library/core/BUILD.bazel": "",
        "ws/app/BUILD.bazel": 'rattle_binary(name = "app", uses_core = False, deps = [])\n',
        "ws/app/src/main.rt": "struct Near { a: u8 }\nstruct Far { a: u8 }\nimpl Near { fn size(&self) -> u8 { 1 } }\n"
                              "impl Far { fn size(&self) -> u8 { 2 } }\nfn make() -> Far { Far { a: 1 } }\n"
                              "fn typed(it: &Near) { it.size(); }\nfn bound() { let it = make(); it.size(); }\n"
                              "fn unknown() { hidden!().size(); }\n",
    }

    def test_two_candidates_need_a_type(self):
        with tempfile.TemporaryDirectory() as folder:
            for path, text in self.FILES.items():
                full = os.path.join(folder, path)
                os.makedirs(os.path.dirname(full), exist_ok=True)
                with open(full, "w", encoding="utf-8", newline="\n") as file:
                    file.write(text)
            rows = extract.extract([os.path.join(folder, "ws")])["calls"]
        found = {it["caller"].split("|")[1]: it for it in rows if it["name"] == "size"}
        self.assertIn("Near", found["typed"]["target"])
        self.assertIn("Far", found["bound"]["target"])
        self.assertIsNone(found["unknown"]["target"])
        self.assertEqual((found["unknown"]["resolution"], found["unknown"]["candidates"]), ("ambiguous", 2))

    def test_by_name_alone_only_with_one_candidate(self):
        for name, data in every():
            for fact in data["signals"]["facts"]:
                if fact.get("rule") == "call.by name":
                    self.assertLessEqual(len(fact.get("options") or []), 1, (name, fact["id"]))

    def test_each_library_function_called_has_a_file_and_a_line(self):
        for name, data in every():
            known = facts(data)
            called = {f["target"] for f in data["signals"]["facts"] if f["kind"] == "control" and f.get("target")}
            library = {f["subject"]: f for f in data["signals"]["facts"] if f["kind"] == "function" and str(f["subject"]).startswith("library/")}
            for target in called & set(library):
                self.assertTrue(library[target]["at"][1], (name, target))
            self.assertTrue(known)

    def test_no_library_function_is_shown_by_its_id(self):
        for name, data in every():
            for process in data["insights"]["tree"]["processes"]:
                for leaf in process["leaves"]:
                    self.assertNotRegex(leaf["name"], r"(^|-)impl-", name)

    def test_a_step_after_an_ambiguous_call_is_marked(self):
        said = tpl.render("topdown.after_unsure")
        for name in WORKSPACES:
            data = workspace(name)
            known, marked = facts(data), 0
            for process in data["insights"]["tree"]["processes"]:
                for edge in process["edges"]:
                    if "after" in edge:
                        marked += 1
                        self.assertIn("ambiguous", known[edge["after"]]["text"])
            self.assertGreater(marked, 0)
            self.assertIn(said, markdown.render(data))


class Sizes(unittest.TestCase):
    """U6 and U7."""

    def test_a_large_story_is_not_tracked(self):
        listed = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "examples/stories"], cwd=ROOT, capture_output=True, text=True).stdout.split()
        for path in listed:
            full = os.path.join(ROOT, path)
            if path.endswith(".md") and os.path.exists(full):
                self.assertLessEqual(os.path.getsize(full), BIG, path)
        self.assertFalse(os.path.exists(os.path.join(STORIES, "zlib", "STORY.md")))

    def test_each_page_carries_its_datas_sha256(self):
        for name, data in every():
            with open(os.path.join(STORIES, name, "index.html"), encoding="utf-8") as file:
                page = file.read()
            self.assertIn(f'data-sha256="{viewer.digest(data)}"', page, name)
            self.assertEqual(viewer.unpack(page)[1], data, name)
            self.assertLess(len(page.encode("utf-8")), 3_000_000)

    def test_folds_read_as_markdown(self):
        text = markdown.render(example("cat"))
        for i, line in enumerate(text.splitlines()):
            if line.startswith("#"):
                self.assertEqual(text.splitlines()[i + 1], "", line)
            if line == "<details>":
                self.assertTrue(text.splitlines()[i + 1].startswith("<summary>"))
                self.assertEqual(text.splitlines()[i + 2], "")


@unittest.skipUnless(browser.available(), "needs a local Chrome and websocket-client")
class OneCrateAtATime(unittest.TestCase):
    """U5 and U1's map."""

    @classmethod
    def setUpClass(cls):
        cls.b = browser.Browser(1600, 1000)

    @classmethod
    def tearDownClass(cls):
        cls.b.close()

    ROOMS = "[...new Set([...document.querySelectorAll('#isosvg [data-iso-kind=\"room\"]')].map(e => e.dataset.k).filter(k => FUNS[k]).map(k => FUNS[k].crate))]"

    def test_far_shows_blocks_and_middle_opens_one_crate(self):
        self.b.open(iso_gates.page("zlib"))
        self.b.js("rad2vIso.go('far')")
        outside = {it["crate"] for it in workspace("zlib")["project"]["outside"]}
        self.assertEqual(set(self.b.js("[...document.querySelectorAll('#isosvg [data-k^=\"outside:\"]')].map(e => e.dataset.k.slice(8))")), outside)
        for crate in ("examples/zlib/zip", "examples/zlib/inflate"):
            room = self.b.js(f"D.signals.functions.find(f => f.crate === '{crate}' && ISO.L.rooms[f.id]).id")
            self.b.js(f"rad2vIso.activate('{room}'); rad2vIso.go('middle'); rad2vIso.settle()")
            time_left = self.b.js("new Promise(r => setTimeout(() => r(rad2vIso.open()), 300))")
            self.assertEqual(time_left, crate)
            self.assertEqual(self.b.js(self.ROOMS), [crate])
        self.assertEqual(self.b.errors(), [])

    def test_a_single_crate_project_has_no_blocks(self):
        self.b.open(iso_gates.page("cat"))
        self.assertIsNone(self.b.js("rad2vIso.open()"))

    def test_the_legend_explains_both_blocks(self):
        self.b.open(iso_gates.page("zlib"))
        text = self.b.js("document.getElementById('legend').textContent")
        for piece in ("Crate blocks", "Outside blocks", "A pipe of dashes and dots"):
            self.assertIn(piece, text)


if __name__ == "__main__":
    unittest.main()
