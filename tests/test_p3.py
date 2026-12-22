"""P3's tests: the control skeleton (A1), content templates (A2), the viz file (P), its renderings
(B, C) and the gates M0, M5 and M7 that can run without a browser.

    python -m unittest tests.test_p3

The viz-file tests build `fixtures/standalone/cat` twice, in subprocesses with different
`PYTHONHASHSEED` values, and need Rattle's clone (`RAD2V_RATTLE`, default `../rattle-src/rattle`);
they are skipped without it. The evidence folder (`RAD2V_EVIDENCE`) is used when present.
"""

import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from rad2v import antt_words, control, markdown, pack, viewer, wording
from rad2v import templates as tpl

from . import story_check

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CAT = os.path.join(ROOT, "fixtures", "standalone", "cat")
RATTLE = os.environ.get("RAD2V_RATTLE", os.path.join(ROOT, "..", "rattle-src", "rattle"))
EVIDENCE = os.environ.get("RAD2V_EVIDENCE", os.path.join(ROOT, "..", "rattle-evidence", "p1-2026-12-21", "evidence"))
STORIES = os.path.join(ROOT, "examples", "stories")
SCHEMA = os.path.join(ROOT, "schema", "rad2v-v0.3.schema.json")
HAVE_RATTLE = os.path.isdir(os.path.join(RATTLE, "library"))


def skeleton(source, parameters=""):
    """The skeleton of one function given as text, `fn f(...) { ... }`."""
    data = source.encode("utf-8")
    item = {"has_body": True, "header_end": data.index(b"{"), "end": len(data), "parameters": parameters}
    return control.function_skeleton(source, item, [], {}, [])


class Skeleton(unittest.TestCase):
    def test_loop_with_try_and_return(self):
        sk = skeleton("fn copy() -> Result<(), E> { let mut buffer = [0; 4096]; loop { let count = io::read(0, &mut buffer)?;"
                      " if count == 0 { return Ok(()); } write_all(buffer.split_at(count).0)?; } }")
        loop = sk["loops"][0]
        self.assertEqual(loop["head"], "loop")
        self.assertEqual(sorted(it["kind"] for it in loop["exits"]), ["return", "try", "try"])
        read = next(it for it in sk["calls"] if it["callee"] == "io::read")
        self.assertEqual(read["checked"], "?")
        self.assertEqual([it["k"] for it in read["guard"]], ["loop"])
        write = next(it for it in sk["calls"] if it["callee"] == "write_all")
        self.assertEqual([it["k"] for it in write["guard"]], ["loop", "after-if"])
        self.assertEqual(sorted(it["kind"] for it in sk["ends"]), ["return", "try", "try"])
        count = next(it for it in sk["bindings"] if it["name"] == "count")
        self.assertEqual(count["from"]["kind"], "call")
        self.assertEqual([it["text"] for it in count["uses"]], ["count == 0", "buffer.split_at(count).0"])

    def test_match_ends_and_scrutinee(self):
        sk = skeleton("fn main() -> u8 { match copy() { Ok(()) => 0, Err(_) => 1 } }")
        call = sk["calls"][0]
        self.assertEqual((call["callee"], call["checked"], call["guard"]), ("copy", "match", []))
        self.assertEqual([(it["value"], it["guard"][0]["pattern"]) for it in sk["ends"]], [("0", "Ok(())"), ("1", "Err(_)")])

    def test_while_assignment_feeds_the_condition(self):
        sk = skeleton("fn w(mut bytes: &[u8]) -> R { while bytes.len() > 0 { let written = io::write(1, bytes)?;"
                      " bytes = bytes.split_at(written).1; } Ok(()) }", parameters="mut bytes: &[u8]")
        assign = next(it for it in sk["bindings"] if it.get("assignment"))
        self.assertEqual((assign["name"], assign["value"]), ("bytes", "bytes.split_at(written).1"))
        self.assertEqual(assign["loop_condition"], [sk["loops"][0]["id"]])
        tail = next(it for it in sk["ends"] if it["kind"] == "tail")
        self.assertEqual((tail["value"], tail["guard"][0]["k"]), ("Ok(())", "after-loop"))

    def test_unit_function_ends_at_its_closing_brace(self):
        sk = skeleton("fn push(x: u8) { if full() { grow(); } write(x); }")
        self.assertEqual([(it["kind"], it["value"]) for it in sk["ends"]], [("tail", "()")])

    def test_inner_calls_say_how_their_result_is_used(self):
        sk = skeleton("fn s(t: T) -> u32 { t.a().b() + t.c() }")
        roles = {it["text"]: it["checked"] for it in sk["calls"]}
        self.assertEqual(roles["t.a()"], "receiver of `b`")
        self.assertEqual(roles["t.a().b()"], "operand")

    def test_spawned_and_awaited(self):
        sk = skeleton("async fn f() { spawn(work()); let x = fetch().await; }")
        self.assertTrue(next(it for it in sk["calls"] if it["callee"] == "spawn")["spawned"])
        self.assertTrue(next(it for it in sk["calls"] if it["callee"] == "fetch")["awaited"])

    def test_unparseable_statement_is_opaque_with_its_text(self):
        sk = skeleton("fn f() { let a = 1; $weird tokens here; g(); }")
        self.assertTrue(sk["opaque"])
        step = next(it for it in sk["steps"] if it["kind"] == "opaque")
        self.assertIn("$weird", step["text"])

    def test_panic_macro_ends_the_function(self):
        sk = skeleton("fn f(x: u8) -> u8 { if x == 0 { panic!(\"zero\") } x }")
        self.assertIn("panic", [it["kind"] for it in sk["ends"]])


class ContentTemplates(unittest.TestCase):
    def test_every_worded_shape_renders_its_example(self):
        self.assertGreaterEqual(len(antt_words.TEMPLATES), 15)
        used = set()
        for ident, (_, example) in antt_words.TEMPLATES.items():
            if example is None:
                continue  # An operand-only shape: tested through the shapes that contain it, below.
            body, expected = example
            with self.subTest(template=ident):
                found = antt_words.word(body)
                self.assertIsNotNone(found, body)
                self.assertEqual(found[0], expected)
                self.assertIn(ident, found[1])
                used.update(found[1])
        self.assertEqual(set(antt_words.TEMPLATES) - used, set())

    def test_bare_application_and_lambda_stay_original(self):
        self.assertIsNone(antt_words.word("specs.Copying io.log"))
        self.assertIsNone(antt_words.word("λ x. x ≡ 0"))

    def test_templates_render_examples_and_pass_the_lint(self):
        for ident, entry in tpl.T.items():
            fields, expected = entry["example"]
            with self.subTest(template=ident):
                self.assertEqual(tpl.render(ident, **fields), expected)


@unittest.skipUnless(HAVE_RATTLE, "needs Rattle's clone for its library (RAD2V_RATTLE)")
class VizFile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = tempfile.TemporaryDirectory()
        cls.files, running = [], []
        for seed in ("1", "2"):  # Side by side.
            path = os.path.join(cls.out.name, f"cat-{seed}.rad2v")
            command = [sys.executable, "-m", "rad2v", "build", CAT, "--out", path, "--rattle", RATTLE, "--jobs", "1"]
            if os.path.isdir(os.path.join(EVIDENCE, "standalone-cat")):
                command += ["--evidence", os.path.join(EVIDENCE, "standalone-cat")]
            running.append(subprocess.Popen(command, cwd=ROOT, env=dict(os.environ, PYTHONHASHSEED=seed), stdout=subprocess.DEVNULL))
            cls.files.append(path)
        if any([it.wait() for it in running]):
            raise RuntimeError("a build failed")
        cls.data = pack.read_pack(cls.files[0])

    @classmethod
    def tearDownClass(cls):
        cls.out.cleanup()

    def test_m5_bytes_equal_across_hash_seeds(self):
        with open(self.files[0], "rb") as one, open(self.files[1], "rb") as two:
            self.assertEqual(one.read(), two.read())

    def test_m0_schema(self):
        try:
            import jsonschema
        except ImportError:
            self.skipTest("jsonschema is not installed")
        with open(SCHEMA, encoding="utf-8") as handle:
            schema = json.load(handle)
        errors = list(jsonschema.Draft202012Validator(schema).iter_errors(self.data))
        self.assertEqual(errors, [])

    def test_m0_renderings_from_the_file_alone(self):
        # Copy the file somewhere with no project and no evidence beside it.
        with tempfile.TemporaryDirectory() as alone:
            path = os.path.join(alone, "cat.rad2v")
            shutil.copy(self.files[0], path)
            for command in (["html", path, "--out", os.path.join(alone, "index.html")],
                            ["story", path, "--out", os.path.join(alone, "STORY.md")]):
                subprocess.run([sys.executable, "-m", "rad2v"] + command, cwd=alone, check=True, capture_output=True,
                               env=dict(os.environ, PYTHONPATH=ROOT))
            self.assertGreater(os.path.getsize(os.path.join(alone, "index.html")), 10000)
            self.assertGreater(os.path.getsize(os.path.join(alone, "STORY.md")), 5000)

    def test_gzip_is_the_same_data(self):
        path = os.path.join(self.out.name, "cat.rad2v.gz")
        pack.write_pack(self.data, path, compress=True)
        self.assertEqual(pack.read_pack(path), self.data)

    def test_t1_to_t12_cat_control(self):
        functions = {f["name"]: f["id"] for f in self.data["signals"]["functions"]}
        main, copy, write_all = (self.data["signals"]["control"][functions[it]] for it in ("main", "copy", "write_all"))
        # T1, T2
        call = next(it for it in main["calls"] if it["callee"] == "copy")
        self.assertEqual((call["checked"], call.get("guard", [])), ("match", []))
        self.assertEqual([(it["value"], it["guard"][0]["pattern"]) for it in main["ends"]], [("0", "Ok(())"), ("1", "Err(_)")])
        # T3, T9
        loop = copy["loops"][0]
        self.assertEqual(loop["head"], "loop")
        self.assertEqual(sorted(it["kind"] for it in loop["exits"]), ["return", "try", "try"])
        self.assertEqual(len(copy["ends"]), 3)
        # T4, T5, T6
        read = next(it for it in copy["calls"] if it["callee"] == "io::read")
        self.assertEqual((read["text"], read["checked"]), ("io::read(INPUT, &mut buffer)", "?"))
        ret = next(it for it in copy["ends"] if it["kind"] == "return")
        self.assertEqual((ret["value"], ret["guard"][-1]["cond"]), ("Ok(())", "count == 0"))
        write = next(it for it in copy["calls"] if it["callee"] == "write_all")
        self.assertEqual((write["text"], write["checked"], write["guard"][-1]["k"]),
                         ("write_all(buffer.split_at(count).0)", "?", "after-if"))
        # T7, T8, T12
        wloop = write_all["loops"][0]
        self.assertEqual(wloop["cond"], "bytes.len() > 0")
        io_write = next(it for it in write_all["calls"] if it["callee"] == "io::write")
        self.assertEqual((io_write["text"], io_write["checked"]), ("io::write(OUTPUT, bytes)", "?"))
        assign = next(it for it in write_all["bindings"] if it.get("assignment"))
        self.assertEqual((assign["name"], assign["value"], assign["loop_condition"]), ("bytes", "bytes.split_at(written).1", [wloop["id"]]))
        written = next(it for it in write_all["bindings"] if it["name"] == "written")
        self.assertEqual([(u["text"], u.get("target")) for u in written["uses"]], [("bytes.split_at(written).1", "bytes")])
        tail = next(it for it in write_all["ends"] if it["kind"] == "tail")
        self.assertEqual((tail["value"], tail["guard"][0]["k"]), ("Ok(())", "after-loop"))
        # T10, T11
        constants = {v["name"]: v["value"] for f in (copy, write_all) for v in f["values"] if v["kind"] == "constant"}
        self.assertEqual(constants, {"INPUT": "0", "OUTPUT": "1"})
        buffer = next(it for it in copy["bindings"] if it["name"] == "buffer")
        self.assertEqual(buffer["from"]["text"], "[0; 4096]")
        count = next(it for it in copy["bindings"] if it["name"] == "count")
        self.assertEqual([u["text"] for u in count["uses"]], ["count == 0", "buffer.split_at(count).0"])

    def test_m2_cat_shape(self):
        text = markdown.render(self.data)
        lines = [len(markdown.section_lines(text, n)) for n in range(1, 6)]
        self.assertLessEqual(lines[0], 45)
        # P3's limit was 220 lines; P6's Proof section (four blocks per crate) took cat to 233.
        self.assertLessEqual(sum(lines), 240)

    def test_m5_every_id_resolves(self):
        with tempfile.TemporaryDirectory() as folder:
            shutil.copy(self.files[0], os.path.join(folder, "cat.rad2v"))
            with open(os.path.join(folder, "STORY.md"), "w", encoding="utf-8", newline="\n") as handle:
                handle.write(markdown.render(self.data))
            result = story_check.check(folder)
        self.assertTrue(result["ok"], result)

    def test_m7_lint_on_every_rendered_sentence(self):
        self.assertEqual(wording.lint_pack(self.data), [])

    def test_viewer_loads_nothing(self):
        page = viewer.page(self.data)
        self.assertIn("default-src 'none'", page)
        for pattern in ('src="http', "src='http", 'href="http', "url(http", "@import", "<link "):
            self.assertNotIn(pattern, page)

    def test_model_section_is_droppable(self):
        data = dict(self.data, model={"anthropic": {"provider": "anthropic", "model": "m", "asked": 0, "features": {}}})
        self.assertEqual(markdown.render({k: v for k, v in data.items() if k != "model"}), markdown.render(self.data))


@unittest.skipUnless(os.path.isdir(STORIES), "no committed stories")
class CommittedStories(unittest.TestCase):
    def test_m5_and_m7_on_committed_stories(self):
        for folder in sorted(it for it in glob.glob(os.path.join(STORIES, "*")) if os.path.isdir(it)):
            with self.subTest(story=os.path.basename(folder)):
                result = story_check.check(folder)
                self.assertTrue(result["ok"], result)
                data = story_check.load_pack(folder)
                for provider in [None] + sorted(data.get("model") or {}):
                    self.assertEqual(wording.lint_pack(data, provider), [])
                with open(os.path.join(folder, "STORY.md"), encoding="utf-8") as handle:
                    self.assertEqual(handle.read(), markdown.render(data))


if __name__ == "__main__":
    unittest.main()
