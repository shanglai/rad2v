"""Tests on small made-up sources. They need no clone of Rattle.

    python -m unittest
"""

import ast
import json
import os
import re
import tempfile
import unittest

from rad2v import toolchain, antt, bazel, extract, ingest, llm, metrics, store
from rad2v.contracts import effective_mark, is_functional
from rad2v.lexer import Source
from rad2v.parser import FileParser, Scope

from .gates import hide, offsets
from .replay import Replay

MAIN = """#![total]
mod shapes;
ghost { from Rattle.demo.specs use Small };

/// fn not_this() in a comment, and "é" to shift the bytes
#[partial]
fn main() -> u8
    ensures { result ≡ specs.seven }
{
    helper(3)
}

fn helper(x: u8) -> u8
    requires bound { Small x }
    ensures { result ≡ specs.lost }
{ x + 4 }

pub fn bare() { helper(1); }

#[test]
fn checks() { bare(); }
"""
SHAPES = """
pub trait Area {
    fn area(&self) -> u8 ensures { result ≡ 1 };
}
struct Dot;
impl Area for Dot {
    fn area(&self) -> u8 { self.one() }
}
impl Dot {
    fn one(&self) -> u8 { 1 }
}
"""
FILES = {
    "MODULE.bazel": "",
    "demo/BUILD.bazel": 'rattle_binary(name = "demo", unproved_tests = ["shapes"])\n',
    "demo/src/main.rt": MAIN,
    "demo/src/shapes.rt": SHAPES,
    "demo/specs/Lib.antt": "pub seven : ℕ\nseven = 7\n\npub Small : ℕ → Type\nSmall n = n < base\n\n"
    "base : ℕ\nbase = 9\n\npub unused : ℕ\nunused = 0\n",
    "demo/proofs/Lib.antt": "from Rattle.demo.crate.needs use main-needs, gone-needs\n"
    "pub main : main-needs\nmain = record { returns = λ _. tt }\n\n"
    "pub gone : gone-needs\ngone = ?\n",
}


def parse(text):
    return FileParser(text, Scope([], [])).run()


class Demo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as folder:
            for path, text in FILES.items():
                full = os.path.join(folder, path)
                os.makedirs(os.path.dirname(full), exist_ok=True)
                with open(full, "w", encoding="utf-8", newline="\n") as file:
                    file.write(text)
            cls.facts = extract.extract([os.path.join(folder, "demo")])
            cls.again = extract.extract([os.path.join(folder, "demo")])
        cls.rows = {it["item"].split("|")[1]: it for it in cls.facts["functions"]}

    def subjects(self, rule):
        return sorted(it["subject"] for it in self.facts["review_prompts"] if it["rule"] == rule)

    def test_spans_are_bytes(self):
        item = next(it for it in self.facts["items"] if it["name"] == "helper")
        self.assertTrue(MAIN.encode("utf-8")[item["start"]:].startswith(b"fn helper"))

    def test_axes(self):
        axes = {name: (row["claim"], row["behavior"]) for name, row in self.rows.items()}
        self.assertEqual(axes["main"], ("functional", "may-panic-may-not-end"))
        self.assertEqual(axes["bare"], ("safe", "total"))
        # `unproved_tests` lists `shapes`, so no build proves it.
        self.assertEqual(axes["shapes-impl-Area-for-Dot-area"], ("none", "total"))
        self.assertEqual(self.rows["shapes-impl-Area-for-Dot-area"]["contract_source"], "trait")

    def test_every_axis_value_has_a_rule(self):
        self.assertTrue(all("REFERENCE.md:" in text for text in metrics.CLAIMS.values()))
        self.assertTrue(all("REFERENCE.md:" in text for text in metrics.BEHAVIORS.values()))
        rows = [{"panics": p, "ends": e} for p in ("never", "may", "conditional") for e in ("always", "may", "conditional")]
        self.assertEqual({metrics.behavior(it) for it in rows}, set(metrics.BEHAVIORS))

    def test_partial_cancels_total(self):
        self.assertEqual(self.rows["main"]["behavior"], "may-panic-may-not-end")
        self.assertEqual(self.rows["main"]["deductions"], [])

    def test_findings(self):
        self.assertEqual(self.subjects("D01"), ["bare"])
        self.assertEqual(self.subjects("D02"), ["specs.lost"])
        self.assertEqual(self.subjects("D03"), ["unused"])
        self.assertEqual(self.subjects("D05"), ["gone"])
        self.assertIn("helper", self.subjects("D06"))
        self.assertEqual(self.subjects("D07"), ["shapes"])
        self.assertEqual(self.subjects("D08"), [])

    def test_every_rule_has_a_category(self):
        self.assertEqual(set(metrics.CATEGORY_OF), set(metrics.RULES))
        found = {it["subject"]: it["category"] for it in self.facts["review_prompts"]}
        self.assertEqual((found["bare"], found["gone"]), ("missing contract", "broken link"))

    def test_spec_outside_contracts_is_hidden(self):
        # D06 is hidden by default too since P2 (steering's answer to P1's questions).
        for it in self.facts["review_prompts"]:
            self.assertEqual(it["shown"], it["rule"] not in metrics.HIDDEN_BY_DEFAULT)

    def test_process(self):
        steps = [it for it in self.facts["process_steps"] if it["process"].endswith("|checks")]
        self.assertEqual([it["item"].split("|")[1] for it in steps], ["checks", "bare", "helper"])
        self.assertEqual(self.rows["bare"]["tests"], 1)

    def test_same_output_twice(self):
        self.assertEqual(store.canonical_json(self.facts), store.canonical_json(self.again))


LIBRARY_CORE = """pub trait Drop {
    fn drop(&mut self) ensures { ⊤ };
}
pub trait Show {
    fn show(&self) -> u8;
}
pub struct Cell;
impl Cell {
    pub fn new() -> Cell ensures { ⊤ } { Cell }
}
"""
APP = """use core::Drop;
struct Guard;
impl Drop for Guard {
    fn drop(&mut self) {}
}
impl Show for Guard {
    fn show(&self) -> u8 { 1 }
}
impl Odd for Guard {
    fn odd(&self) {}
}
fn main() { let c = Cell::new(); }
"""
OUTSIDE = {
    "rattle/library/core/BUILD.bazel": 'rattle_library(name = "core", uses_core = False)\n',
    "rattle/library/core/src/lib.rt": LIBRARY_CORE,
    "rattle/bazel/rules.bzl": "",
    "project/MODULE.bazel": 'bazel_dep(name = "rattle")\nlocal_path_override(module_name = "rattle", path = "../rattle")\n',
    "project/BUILD.bazel": 'rattle_binary(name = "app", deps = ["@rattle//library/core"])\n',
    "project/src/main.rt": APP,
}


class Outside(unittest.TestCase):
    """A project in its own Bazel module, with Rattle's library elsewhere."""

    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as folder:
            for path, text in OUTSIDE.items():
                full = os.path.join(folder, path)
                os.makedirs(os.path.dirname(full), exist_ok=True)
                with open(full, "w", encoding="utf-8", newline="\n") as file:
                    file.write(text)
            cls.facts = extract.extract([os.path.join(folder, "project")])
        cls.rows = {it["item"]: it for it in cls.facts["functions"]}

    def test_library_is_found_and_marked(self):
        crates = {it["id"]: it["origin"] for it in self.facts["crates"]}
        self.assertEqual(crates, {".": "project", "@rattle/rattle/library/core": "library"})
        self.assertEqual({it["origin"] for it in self.facts["items"] if it["crate"] != "."}, {"library"})

    def test_library_trait_gives_contract(self):
        drop = self.rows[".|impl-Drop-for-Guard-drop"]
        self.assertEqual(drop["contract_source"], "trait")
        self.assertIn("library-trait", drop["deductions"])
        self.assertEqual(self.rows[".|impl-Show-for-Guard-show"]["contract_source"], "trait without clauses")
        self.assertEqual(self.rows[".|impl-Odd-for-Guard-odd"]["contract_source"], "external trait")

    def test_library_call_resolves(self):
        call = next(it for it in self.facts["calls"] if it["name"] == "Cell::new")
        self.assertEqual(call["target"], "@rattle/rattle/library/core|impl-Cell-new")

    def test_totals_leave_out_library(self):
        self.assertEqual([it["crate"] for it in self.facts["crate_metrics"]], ["."])
        self.assertFalse([it for it in self.facts["review_prompts"] if it["crate"] != "."])


def write_run(folder, about, stdout="", stderr="", bep=None):
    os.makedirs(folder, exist_ok=True)
    for name, text in (("stdout.txt", stdout), ("stderr.txt", stderr)):
        with open(os.path.join(folder, name), "w", encoding="utf-8", newline="\n") as file:
            file.write(text)
    if bep is not None:
        with open(os.path.join(folder, "bep.json"), "w", encoding="utf-8", newline="\n") as file:
            file.write("\n".join(json.dumps(it) for it in bep) + "\n")
    with open(os.path.join(folder, "run.json"), "w", encoding="utf-8", newline="\n") as file:
        json.dump({"command": ["bazel", "build"], "cwd": "~", **about}, file)


class Ingesting(unittest.TestCase):
    """Proof status from captured output: the evidence's forms, as Rattle's source prints them."""

    @classmethod
    def setUpClass(cls):
        files = dict(FILES)
        files["demo/BUILD.bazel"] = 'rattle_binary(name = "demo")\nrattle_binary(name = "other", root = "src/other.rt")\n'
        files["demo/src/other.rt"] = "fn main() ensures { ⊤ } { }\n"
        with tempfile.TemporaryDirectory() as folder:
            for path, text in files.items():
                full = os.path.join(folder, path)
                os.makedirs(os.path.dirname(full), exist_ok=True)
                with open(full, "w", encoding="utf-8", newline="\n") as file:
                    file.write(text)
            cls.facts = extract.extract([os.path.join(folder, "demo")], library=False)
        cls.folder = tempfile.mkdtemp()
        stderr = ("ERROR: /w/demo/BUILD.bazel:2:14: RattleVerdict //demo:other failed: (Exit 1)\n"
                  "error: `main` has goals that proofs/ doesn't answer\n  --> demo/src/other.rt:1:1\n")
        bep = [{"id": {"targetCompleted": {"label": "//demo:demo"}}, "completed": {"success": True}},
               {"id": {"targetCompleted": {"label": "//demo:other"}}, "completed": {"success": False}}]
        write_run(os.path.join(cls.folder, "corpus", "verdicts"),
                  {"kind": "verdict-build", "exit": 1, "targets": ["//demo:demo", "//demo:other"]}, stderr=stderr, bep=bep)
        os.makedirs(os.path.join(cls.folder, "corpus", "axioms", "demo"))
        with open(os.path.join(cls.folder, "corpus", "axioms", "demo", "demo.verdict.axioms"), "w", encoding="utf-8") as file:
            file.write("Axioms of demo\naxiom demo::helper, of the symbol helper\n")
        cls.tables = ingest.ingest(cls.folder, cls.facts)
        cls.status = {(it["crate"], it["item"].split("|", 1)[1]): it for it in cls.tables["proof_status"]}

    def test_statuses(self):
        found = {key: it["status"] for key, it in self.status.items()}
        self.assertEqual(found[("demo:demo", "main")], "verdict")
        self.assertEqual(found[("demo:demo", "helper")], "assumed")
        self.assertEqual(found[("demo:other", "main")], "unanswered-goal")

    def test_provenance(self):
        row = next(it for it in self.status.values() if it["status"] == "unanswered-goal")
        self.assertEqual((row["file"], row["line"]), ("corpus/verdicts/stderr.txt", 2))
        self.assertEqual(len(row["sha256"]), 64)
        self.assertIn("bazel build", row["command"])

    def test_same_output_twice(self):
        again = ingest.ingest(self.folder, self.facts)
        saved = dict(store.TABLES)
        try:
            store.TABLES.clear(); store.TABLES.update(ingest.TABLES)
            self.assertEqual(store.canonical_json(self.tables), store.canonical_json(again))
        finally:
            store.TABLES.clear(); store.TABLES.update(saved)

    def test_incompatible_target_is_not_run(self):
        folder = tempfile.mkdtemp()
        stderr = ("Target //demo:demo is incompatible and cannot be built, but was explicitly requested.\n"
                  "ERROR: command succeeded, but not all targets were analyzed\n")
        bep = [{"id": {"targetConfigured": {"label": "//demo:demo"}}, "aborted": {"reason": "ANALYSIS_FAILURE"}},
               {"id": {"targetCompleted": {"label": "//demo:demo"}}, "aborted": {}}]
        write_run(os.path.join(folder, "verdicts"), {"kind": "verdict-build", "exit": 1, "targets": ["//demo:demo"]},
                  stderr=stderr, bep=bep)
        tables = ingest.ingest(folder, self.facts)
        crate = next(it for it in tables["crate_status"] if it["crate"] == "demo:demo")
        self.assertEqual((crate["outcome"], crate["line"]), ("incompatible", 1))
        rows = [it for it in tables["proof_status"] if it["crate"] == "demo:demo"]
        self.assertTrue(rows and all(it["status"] == "not-run" and "incompatible" in it["reason"] for it in rows))


FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures", "p1", "standalone-cat")
CAT = os.path.join(os.path.dirname(__file__), "..", "fixtures", "standalone", "cat")


class RealEvidence(unittest.TestCase):
    """Real output of P1's VM for the standalone `cat`: its verdict build, and a variant that must fail.
    Needs Rattle's folder, from `fixtures/standalone/cat/user.bazelrc`; skipped without it."""

    @classmethod
    def setUpClass(cls):
        from rad2v.workspace import find_rattle
        rattle = find_rattle(CAT)
        if not rattle or not os.path.isdir(os.path.join(rattle, "library", "std")):
            raise unittest.SkipTest("no Rattle folder for fixtures/standalone/cat")
        cls.facts = extract.extract([CAT], rattle=rattle)

    def test_verdict(self):
        evidence = ingest.Evidence(FIXTURES)
        evidence.runs = [it for it in evidence.runs if it["id"] == "verdict"]
        tables = ingest.Ingest(evidence, self.facts).run()
        self.assertEqual(sorted((it["item"], it["status"]) for it in tables["proof_status"]),
                         [(".|copy", "verdict"), (".|main", "verdict"), (".|write_all", "verdict")])

    def test_variant_build_gives_no_status(self):
        evidence = ingest.Evidence(FIXTURES)
        evidence.runs = [it for it in evidence.runs if it["id"] == "variants/304"]
        tables = ingest.Ingest(evidence, self.facts).run()
        self.assertTrue(all(it["status"] == "not-run" for it in tables["proof_status"]))

    def test_failed_variant_read_as_a_verdict_is_not_proved(self):
        evidence = ingest.Evidence(FIXTURES)
        evidence.runs = [it for it in evidence.runs if it["id"] == "variants/304"]
        for run in evidence.runs:
            run["about"] = {**run["about"], "kind": "verdict-build"}
        tables = ingest.Ingest(evidence, self.facts).run()
        self.assertEqual({it["status"] for it in tables["proof_status"]}, {"build-failed"})
        self.assertIn("omega", tables["crate_status"][0]["detail"])


VERDICT_WORDS = re.compile(r"\b(wrong|incorrect|bugs?)\b", re.I)


class Wording(unittest.TestCase):
    """No user-facing text calls the analysed program wrong: review prompts are questions."""

    def test_no_verdict_words_in_code_strings(self):
        folder = os.path.join(os.path.dirname(__file__), "..", "rad2v")
        found = []
        quoted = {text for _, text in toolchain.QUOTES}  # Rattle's authors' own sentences, about their tool.
        for name in sorted(os.listdir(folder)):
            if name.endswith(".py"):
                with open(os.path.join(folder, name), encoding="utf-8") as file:
                    tree = ast.parse(file.read())
                for node in ast.walk(tree):
                    if isinstance(node, ast.Constant) and isinstance(node.value, str):
                        if VERDICT_WORDS.search(node.value) and node.value not in quoted:
                            found.append((name, node.lineno, node.value[:60]))
        self.assertEqual(found, [])

    def test_no_verdict_words_in_outputs_or_readme(self):
        if not hasattr(Demo, "facts"):  # When this test runs alone.
            Demo.setUpClass()
        text = store.canonical_json(Demo.facts)
        rows = [it for it in Demo.facts["review_prompts"]]
        self.assertEqual([it for it in rows if VERDICT_WORDS.search(it["detail"] + it["category"])], [])
        readme = os.path.join(os.path.dirname(__file__), "..", "README.md")
        with open(readme, encoding="utf-8") as file:
            self.assertEqual(VERDICT_WORDS.findall(file.read()), [])
        self.assertTrue(text)


class Parts(unittest.TestCase):
    def test_level_bound_is_no_clause(self):
        item = parse("fn f<level l>() where l >= { m + 1 } ensures { ⊤ } {}").items[0]
        self.assertEqual([it["kind"] for it in item["clauses"]], ["ensures"])

    def test_closure_clauses(self):
        kinds = [it["kind"] for it in parse("fn f() { g(|x: u8| requires { x < 1 } { x }); }").items]
        self.assertEqual(sorted(kinds), ["closure", "fn"])

    def test_broken_file_is_reported(self):
        self.assertTrue(parse("fn f( {").diagnostics)

    def test_functional(self):
        def clause(kind, text):
            return [{"kind": kind, "text": text}]

        self.assertFalse(is_functional(clause("ensures", " ⊤ ")))
        self.assertFalse(is_functional(clause("requires", "x < 1")))
        self.assertFalse(is_functional(clause("spec", "λ run. limited_to (λ _. no_effects) this-clauses run")))
        self.assertTrue(is_functional(clause("ensures io", "P")))

    def test_marks(self):
        found = effective_mark(["partial"], [], {"never_panics"}, False)
        self.assertEqual((found["panics"], found["ends"]), ("never", "may"))
        found = effective_mark([], [{"kind": "total_if", "text": "⊥"}], {"total"}, False)
        self.assertEqual((found["panics"], found["ends"]), ("never", "may"))

    def test_byte_offsets(self):
        self.assertEqual(Source("é fn").byte(2), 3)
        self.assertEqual(offsets("é fn")(2), 3)

    def test_antt_holes(self):
        parsed = antt.parse("pub a : ℕ\na = ?\n\nb : ℕ\nb = get? 1 -- ?\n")
        self.assertEqual([it["holes"] for it in parsed["declarations"]], [1, 0])

    def test_bazel_unknown_shows_no_address(self):
        rules = bazel.read_rules('a = load_it()\nrule(name = "x", deps = ["%s" % a, "%s" % (a, )])', ".")
        self.assertNotIn("0x", str(rules))

    def test_bazel_comprehension(self):
        rules = bazel.read_rules('[rule(name = n + ".v", deps = ["a"]) for n in ["x", "y"]]', ".")
        self.assertEqual([it["attributes"]["name"] for it in rules], ["x.v", "y.v"])

    def test_independent_scanner(self):
        self.assertEqual(hide('a /* b /* c */ */ "d" // e'), "a" + " " * 21 + " " * 4)

    def test_replay(self):
        script = """check_a() {
    local source=a/lib.rt
    edit $source 'x' "y z"
    fails a 'a title' reason
    cat >> "$here/a/lib.rt" << END
more
END
    proves a 'another'
    rm something
    fails a 'a third'
}
"""
        found = Replay("s", script, lambda path: "x\n").run()
        self.assertEqual([it.expected for it in found], ["fails", "proves", "fails"])
        self.assertEqual(found[0].edits, {"a/lib.rt": "y z\n"})
        self.assertEqual(found[1].edits, {"a/lib.rt": "x\nmore\n"})
        self.assertTrue(found[2].problem)



class Citations(unittest.TestCase):
    def test_single_and_listed_ids(self):
        found = llm.check_citations("It reads [C1]. It writes [C2, P1]. It stops; [X9; C3]. No id here.", ["C1", "C2", "C3", "P1"])
        self.assertEqual([row["cited"] for row in found["rows"]], [["C1"], ["C2", "P1"], ["X9", "C3"], []])
        self.assertEqual((found["sentences"], found["with_citation"], found["citations"], found["existing"]), (4, 3, 5, 4))


if __name__ == "__main__":
    unittest.main()
