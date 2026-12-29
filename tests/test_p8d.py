"""P8d: an operator that may panic in a body without calls, the notice of what comes from Rattle, the viewer on a phone.

The browser checks need a local Chrome and `websocket-client`, and are skipped without them.
"""

import json
import os
import tempfile
import tomllib
import unittest

from rad2v import markdown, pack, viewer

from . import browser, iso_gates
from .examples import ROOT
from .test_p8c import FILES, write

# What each function of the Rust dialect has: "index", "arithmetic", both, or nothing that may panic.
BODIES = """
struct Pair { a: u32, b: u32, x: f64, y: f64, of: [u8; 4] }
fn index_only(list: &[u8], at: usize) -> u8 { list[at] }
fn index_in_a_field(it: &Pair, at: usize) -> u8 { it.of[at] }
fn slice(list: &[u8], from: usize) -> &[u8] { &list[from..] }
fn stored(list: &mut [u8], at: usize) { list[at] = 1; }
fn sum(a: u32, b: u32) -> u32 { a + b }
fn sum_of_fields(it: &Pair) -> u32 { it.a + it.b }
fn counted(a: u32) -> u32 { let mut n = 0; while n < a { n += 1; } n }
fn divided(a: u32, b: u32) -> u32 { a / b }
fn rest(a: u32, b: u32) -> u32 { a % b }
fn shifted(a: u32, b: u32) -> u32 { a << b }
fn negated(a: i32) -> i32 { -a }
fn guarded(a: u32) -> bool { a > 0 && a - 1 > 3 }
fn neither(a: u32, b: u32) -> u32 { if a > b { return a & b; } a ^ b }
fn whole(list: &[u8]) -> &[u8] { &list[..] }
fn halved(a: u32) -> u32 { a / 2 }
fn low_bits(a: u32) -> u32 { a % 16 >> 3 }
fn floats(a: f64, b: f64) -> f64 { let c = 2.0; a * b + c / a }
fn float_fields(it: &Pair) -> f64 { it.x * it.y }
fn cast(a: u32, b: u32) -> f64 { a as f64 / b as f64 }
fn minus_one() -> i32 { -1 }
fn ramp(x: f64, y: f64) -> f64 { match (x - y) / y { t if t < 0.0 => 0.0, t => t * t } }
fn of_an_arm(x: u32) -> u32 { match x { 0 => 0, t => t * t } }
fn kept(a: u32) -> u32 { let _later = |b: u32| a + b; a }
#[total]
fn never_total(a: u32, b: u32) -> u32 { a + b }
#[never_panics]
fn never_marked(list: &[u8], at: usize) -> u8 { list[at] }
fn never_by_clause(a: u32, b: u32) -> u32 panics_only_if { ⊥ } { a + b }
fn calls_too(a: u32, b: u32) -> u32 { sum(a, b) + 1 }
"""
MAY = {"index_only", "index_in_a_field", "slice", "stored", "sum", "sum_of_fields", "counted", "divided", "rest", "shifted", "negated", "guarded", "of_an_arm"}
SAID = "an index or arithmetic in it may still panic"


def lines(main):
    with tempfile.TemporaryDirectory() as folder:
        write(folder, dict(FILES, **{"ws/app/src/main.rt": main}))
        data = pack.build(os.path.join(folder, "ws", "app"), rattle=folder, jobs=1).to_pack()
    facts = {it["subject"].split("|")[1]: it for it in data["signals"]["facts"] if it.get("ref") == "only"}
    return facts, data


class Operators(unittest.TestCase):
    """Y2: Rattle's `tests/dialect/README.md:3` and `docs/REFERENCE.md:399` say where these operators panic."""

    @classmethod
    def setUpClass(cls):
        cls.facts, cls.data = lines("#![dialect(Rust)]\n" + BODIES + "fn main() { sum(1, 2); }\n")

    def test_each_case(self):
        names = {it.split("(")[0].split()[-1] for it in BODIES.splitlines() if it.startswith("fn ")}
        self.assertEqual(names - set(self.facts), set())
        self.assertEqual({name for name in names if SAID in self.facts[name]["text"]}, MAY)

    def test_the_sentences(self):
        self.assertEqual(self.facts["index_only"]["text"], f"The body of `index_only` has no other end: 1 in all, each listed above; {SAID}.")
        self.assertEqual(self.facts["sum"]["text"], f"The body of `sum` has no other end: 1 in all, each listed above; {SAID}.")
        self.assertEqual(self.facts["neither"]["text"], "The body of `neither` has no other end: 2 in all, each listed above.")
        for name in ("never_total", "never_marked", "never_by_clause"):
            self.assertEqual(self.facts[name]["text"], f"The body of `{name}` has no other end: 1 in all, each listed above.")
        self.assertIn("a call in it may still panic or never return", self.facts["calls_too"]["text"])
        self.assertIn(self.facts["sum"]["text"], markdown.render(self.data))

    def test_the_fact_points_at_the_operators_step(self):
        control = self.data["signals"]["control"][self.facts["counted"]["fn"]]
        step = next(it for it in control["steps"] if it["kind"] == "assign")
        self.assertIn(f"{self.facts['counted']['fn']}:{step['id']}", self.facts["counted"]["steps"])
        self.assertNotIn("risks", control)  # The file's format is as before.

    def test_plain_rattle_checks_no_operator_at_run_time(self):
        facts, _ = lines(BODIES + "fn main() {}\n")
        self.assertEqual([name for name, it in facts.items() if SAID in it["text"]], [])


def text_of(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as handle:
        return handle.read()


class Notice(unittest.TestCase):
    """What comes from Rattle is named, with its licence and commit, wherever rad2v goes."""

    def test_names_rattle_its_licence_and_the_pinned_commit(self):
        commit = json.loads(text_of("rad2v", "diagnostics.json"))["commit"]
        self.assertRegex(commit, "^[0-9a-f]{40}$")
        for path in (["NOTICE"], ["examples", "stories", "NOTICE"], ["examples", "stories", "zlib", "NOTICE"], ["fixtures", "standalone", "NOTICE"]):
            with self.subTest(path=path):
                found = " ".join(text_of(*path).split())
                for words in (commit, "Copyright 2026 Anthropic PBC", "Apache License, Version 2.0"):
                    self.assertIn(words, found)

    def test_carries_rattles_own_notice_and_names_what_derives(self):
        found = " ".join(text_of("NOTICE").split())
        for words in ("This product includes software developed at Anthropic PBC.", "rad2v/diagnostics.json", "examples/stories/", "fixtures/standalone/",
                      "The Rust Project Contributors", "The Rust Project Developers"):
            self.assertIn(words, found)
        for path in ("rad2v/diagnostics.json", "examples/stories", "fixtures/standalone", "rattle/status_rule", "tests/fixtures/p1", "examples/ad2v", "tests/canon", "tests/claims",
                     "fixtures/standalone/vec/vec/third_party_nomicon", "examples/stories/zlib/NOTICE"):
            self.assertIn(path, found)
            self.assertTrue(os.path.exists(os.path.join(ROOT, *path.split("/"))), path)

    def test_goes_into_the_wheel_and_the_sdist(self):
        self.assertEqual(tomllib.loads(text_of("pyproject.toml"))["project"]["license-files"], ["LICENSE", "NOTICE"])


@unittest.skipUnless(browser.available(), "no local Chrome or no websocket-client")
class Phone(unittest.TestCase):
    """390 px wide, with touch; and 1440, where the layout is the one before."""

    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.empty = os.path.join(cls.folder.name, "empty.html")
        write(cls.folder.name, {"empty.html": viewer.page(None)})
        chrome = browser.Browser()
        try:
            cls.found = iso_gates.phone(chrome, ["cat", "exprc", "zlib", cls.empty])
        finally:
            chrome.close()

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def each(self):
        for name, row in self.found.items():
            with self.subTest(page=os.path.basename(name)):
                yield name, row

    def test_no_sideways_scroll_and_every_pane_is_a_tap_away(self):
        for _, row in self.each():
            self.assertEqual(row["sideways"], 0)
            self.assertEqual(row["panes"], {"iso": True, "right": True, "left": True})
            self.assertEqual(row["errors"], [])

    def test_no_text_is_under_14_px(self):
        for _, row in self.each():
            self.assertGreaterEqual(row["smallest"], 14)

    def test_the_map_pans_and_zooms_by_touch(self):
        for name, row in self.each():
            if name != self.empty:
                self.assertEqual(row["pan"], [60, 30])
                self.assertGreater(row["pinch"], 1.5)
                self.assertTrue(row["fact_inside"])

    def test_a_wide_window_has_its_three_panes_and_no_buttons_for_them(self):
        for _, row in self.each():
            wide = row["at_1440"]
            self.assertEqual((wide["sideways"], wide["buttons"]), (0, "none"))
            self.assertEqual(wide["panes"], [389, 634, 418])


if __name__ == "__main__":
    unittest.main()
