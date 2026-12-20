"""Tests on small made-up sources. They need no clone of Rattle.

    python -m unittest
"""

import os
import tempfile
import unittest

from rad2v import antt, bazel, extract, metrics, store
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
        return sorted(it["subject"] for it in self.facts["findings"] if it["rule"] == rule)

    def test_spans_are_bytes(self):
        item = next(it for it in self.facts["items"] if it["name"] == "helper")
        self.assertTrue(MAIN.encode("utf-8")[item["start"]:].startswith(b"fn helper"))

    def test_levels(self):
        levels = {name: row["level"] for name, row in self.rows.items()}
        self.assertEqual(levels["main"], "functional")
        self.assertEqual(levels["bare"], "total")
        self.assertEqual(levels["shapes-impl-Area-for-Dot-area"], "functional")
        self.assertEqual(self.rows["shapes-impl-Area-for-Dot-area"]["contract_source"], "trait")

    def test_partial_cancels_total(self):
        self.assertEqual(self.rows["main"]["deductions"], ["may-panic", "may-not-end"])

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
        found = {it["subject"]: it["category"] for it in self.facts["findings"]}
        self.assertEqual((found["bare"], found["gone"]), ("missing contract", "broken link"))

    def test_process(self):
        steps = [it for it in self.facts["process_steps"] if it["process"].endswith("|checks")]
        self.assertEqual([it["item"].split("|")[1] for it in steps], ["checks", "bare", "helper"])
        self.assertEqual(self.rows["bare"]["tests"], 1)

    def test_same_output_twice(self):
        self.assertEqual(store.canonical_json(self.facts), store.canonical_json(self.again))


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


if __name__ == "__main__":
    unittest.main()
