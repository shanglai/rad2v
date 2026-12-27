"""P4 (map checks updated in P5, which draws detail by zoom level): the isometric map, source names, format 0.2, Gemini 3.8 Flash on two providers.

The browser checks (Q1 counts, Q3 linking, Q4 positions) need a local Chrome and `websocket-client`
(`tests/browser.py`); they are skipped without them. They read the committed example stories.
"""

import hashlib
import gzip
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from rad2v import llm, pack, viewer
from rad2v.story import base_type, source_names

from . import browser

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STORIES = os.path.join(ROOT, "examples", "stories")
EXAMPLES = {"cat": "cat/cat.rad2v", "vec": "vec/vec.rad2v", "zlib-compress": "zlib-compress/compress.rad2v"}
CONTAINERS = {"then", "else", "arm", "block"}


# Detail P5 leaves out of the document until its zoom level is reached.
FROM_MIDDLE = ("module", "pipe", "ghost", "libpipe", "miniature")


def iso_expected(data, level="near", selected=None):
    """What the isometric map must draw for a file, derived here independently of the page: one
    element per fact or tree entry, by the mapping in docs/ISO-MAP.md."""
    funcs = {f["id"]: f for f in data["signals"]["functions"]}
    tree = data["insights"]["tree"]
    unreached = [f for f in tree.get("unreached", []) if f in funcs]
    rooms = [f for f in funcs if f not in unreached]
    processes = [p for p in tree["processes"] if p["entry"] in rooms]
    edges = {(e["from"], e["to"]) for p in tree["processes"] for e in p.get("edges", []) if e["from"] in funcs and e["to"] in funcs}
    leaves = [leaf for p in tree["processes"] for leaf in p.get("leaves", [])]
    by_item = {f["item"]: f["id"] for f in funcs.values()}
    facts = {f["id"]: f for f in data["signals"]["facts"]}
    ghosts = 0
    for finding in data["insights"].get("findings", []):
        if finding["kind"] not in ("ambiguous", "opaque"):
            continue
        fact = facts.get((finding.get("ids") or [None])[0])
        if not fact:
            continue
        fn = by_item.get(fact.get("subject")) or ((fact.get("steps") or [""])[0].split(":")[0] or None)
        ghosts += fn in funcs
    counts = {
        "slab": 1, "floor": 4, "pillar": len(funcs), "room": len(rooms), "cube": len(unreached),
        "crate": len({funcs[f]["crate"] for f in rooms}),
        "module": len({(funcs[f]["crate"], funcs[f].get("module") or "(crate root)") for f in rooms}),
        "process": len(processes), "shaft": len(processes), "pipe": len(edges),
        "promise": sum(1 for p in processes for t in data["insights"]["features"] if t["part"] == p["entry"] and t["group"] == "promises"),
        "machine": len({leaf["name"] for leaf in leaves}),
        "libpipe": len({(leaf["from"], leaf["name"]) for leaf in leaves if leaf["from"] in funcs}),
        "ghost": ghosts, "silhouette": len(funcs),
        "miniature": sum(any(s["kind"] not in CONTAINERS for s in c["steps"]) for f, c in data["signals"]["control"].items() if f in funcs),
    }
    if level == "far":
        for kind in FROM_MIDDLE:
            del counts[kind]
    if level == "near" and selected and selected in rooms and selected in data["signals"]["control"]:
        counts["step"] = sum(1 for s in data["signals"]["control"][selected]["steps"] if s["kind"] not in CONTAINERS)
    return {k: v for k, v in counts.items() if v}


COUNT_JS = ("JSON.stringify([...document.querySelectorAll('#isoworld [data-iso-kind]')]"
            ".reduce((a, e) => { a[e.dataset.isoKind] = (a[e.dataset.isoKind] || 0) + 1; return a; }, {}))")


class SourceNames(unittest.TestCase):
    def item(self, name, kind="", subject="", trait="", module="", crate="c", container=""):
        return {"kind": "fn", "name": name, "container_kind": kind, "subject": subject, "trait": trait,
                "module": module, "crate": crate, "container": container, "path": f"{module}-{subject}-{name}".strip("-"), "owner": None}

    def test_names(self):
        items = {
            "c|push": self.item("push", "impl", "Vec<T>"),
            "c|clone": self.item("clone", "impl", "Vec<T>", "Clone"),
            "c|clone2": self.item("clone", "impl", "Vec<T>", "Debug"),
            "c|build": self.item("build", module="desk::armillary"),
            "c|at": self.item("at", "impl", "&'a mut Buffer"),
            "c|t": self.item("len", "trait", container="Sized"),
        }
        names = source_names(items)
        self.assertEqual(names["c|push"], "Vec::push")
        self.assertEqual(names["c|build"], "desk::armillary::build")
        self.assertEqual(names["c|at"], "Buffer::at")
        self.assertEqual(names["c|t"], "Sized::len")
        # Two `Vec::clone`: each takes its trait form, so no name stands for two functions.
        self.assertEqual(names["c|clone"], "<Vec as Clone>::clone")
        self.assertEqual(names["c|clone2"], "<Vec as Debug>::clone")
        self.assertEqual(base_type("dyn Trait"), "Trait")

    def test_vec_story_uses_source_names_and_keeps_ids(self):
        data = pack.read_pack(os.path.join(STORIES, EXAMPLES["vec"]))
        self.assertEqual(data["format"], pack.FORMAT)
        push = next(f for f in data["signals"]["functions"] if f["item"] == "vec|impl-Vec-T-push")
        self.assertEqual(push["name"], "Vec::push")
        with open(os.path.join(STORIES, "vec", "STORY.md"), encoding="utf-8") as handle:
            story = handle.read()
        self.assertIn("`Vec::push`", story)
        self.assertNotIn("`impl-Vec-T-push`", story)


class Gemini(unittest.TestCase):
    def setUp(self):
        # A placeholder, never a real key: _post is mocked in every test that reads it.
        patch = mock.patch.dict(os.environ, {"GOOGLE_API_KEY": "placeholder"})
        patch.start()
        self.addCleanup(patch.stop)

    def test_only_the_tiers_models(self):
        """The model ids that may appear in the repo are the tiers' (P6), and no other."""
        self.assertEqual(llm.MODELS, ("claude-haiku-5-5", "gemini-3.5-flash-lite", "gemini-3.8-flash"))
        for provider, tiers in llm.TIERS.items():
            self.assertEqual(set(tiers), {"fast", "standard"}, provider)
        # Anywhere in the code, docs, tests, schema or examples. The history in reports/ records what
        # earlier phases ran and is not rewritten.
        files = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True).stdout.split()
        pattern = re.compile(r"\b(?:gemini-\d[\w.-]*|claude-(?:haiku|sonnet|opus|fable)-[\w.-]*|claude-\d[\w.-]*)", re.I)
        found = []
        for path in files:
            if path.startswith("reports/") or path == "REPORT.md" or not path.endswith((".py", ".md", ".json", ".toml", ".rad2v", ".html")):
                continue
            if not os.path.exists(os.path.join(ROOT, path)):
                continue
            with open(os.path.join(ROOT, path), encoding="utf-8", errors="replace") as handle:
                found += [f"{path}: {m}" for m in pattern.findall(handle.read()) if m.rstrip(".-") not in llm.MODELS]
        self.assertEqual(found, [])

    def test_vertex_refuses_other_locations(self):
        with mock.patch.dict(os.environ, {"VERTEX_LOCATION": "us-central1"}):
            with self.assertRaises(ValueError) as caught:
                llm.Client("vertex", tempfile.mkdtemp(), 1.0)
            self.assertIn("global", str(caught.exception))
        with mock.patch.dict(os.environ, {"VERTEX_LOCATION": "global", "VERTEX_PROJECT": "p"}):
            client = llm.Client("vertex", tempfile.mkdtemp(), 1.0)
            self.assertIn("/locations/global/publishers/google/models/gemini-3.8-flash:generateContent", client.google_url())
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("VERTEX_LOCATION", None)
            os.environ.pop("VERTEX_PROJECT", None)
            self.assertEqual(llm.Client("vertex", tempfile.mkdtemp(), 1.0).google_url(),
                             "https://aiplatform.googleapis.com/v1/publishers/google/models/gemini-3.8-flash:generateContent")

    def test_no_sampling_parameters_and_low_thinking(self):
        body = llm.Client("google", tempfile.mkdtemp(), 1.0).google_body("s", "p")
        self.assertNotIn("temperature", json.dumps(body))
        self.assertEqual(body["generationConfig"]["thinkingConfig"], {"thinkingLevel": "LOW"})

    def test_retries_are_bounded_and_counted(self):
        waits = []
        client = llm.Client("google", tempfile.mkdtemp(), 1.0, sleep=waits.append)
        with mock.patch.object(client, "count", return_value=1000), \
                mock.patch.object(llm, "_post", side_effect=llm.CallFailed("HTTP 503: busy", True)):
            with self.assertRaises(llm.CallFailed):
                client.ask("system", "prompt")
        self.assertEqual(client.attempts, 1 + llm.RETRIES)
        self.assertEqual(len(client.failures), 1 + llm.RETRIES)
        self.assertLessEqual(sum(waits), 60)
        estimate = (1000 * 0.75 + llm.MAX_OUTPUT * 3.75) / 1e6
        self.assertAlmostEqual(client.spent, estimate * (1 + llm.RETRIES))

    def test_retry_then_answer_is_recorded_and_replayed(self):
        cache = tempfile.mkdtemp()
        answer = {"candidates": [{"content": {"parts": [{"text": "ok [C1]"}]}, "finishReason": "STOP"}],
                  "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 2}}
        client = llm.Client("google", cache, 1.0, sleep=lambda s: None)
        with mock.patch.object(client, "count", return_value=10), \
                mock.patch.object(llm, "_post", side_effect=[llm.CallFailed("timeout after 120 s", True), answer]):
            text, _, cached = client.ask("s", "p")
        self.assertEqual((text, cached, client.attempts), ("ok [C1]", False, 2))
        again = llm.Client("google", cache, 1.0)
        self.assertEqual(again.ask("s", "p")[2], True)
        self.assertEqual(again.failures, [{"attempt": 1, "error": "timeout after 120 s"}])

    def test_a_refused_request_is_not_retried(self):
        client = llm.Client("google", tempfile.mkdtemp(), 1.0, sleep=lambda s: None)
        with mock.patch.object(client, "count", return_value=10), \
                mock.patch.object(llm, "_post", side_effect=llm.CallFailed("HTTP 400: bad", False)):
            with self.assertRaises(llm.CallFailed):
                client.ask("s", "p")
        self.assertEqual(client.attempts, 1)

    def test_price_after_the_introduction(self):
        self.assertEqual(llm.prices("google", "2026-12-31")["output"], 3.75)
        self.assertEqual(llm.prices("google", "2027-01-01")["output"], 7.50)

    def test_a_period_inside_code_ends_no_sentence(self):
        text = "It ends if `specs.All self λ x. T-Clone.total x` holds [C16, D5]. Next. [C1]"
        self.assertEqual(llm.sentences(text), ["It ends if `specs.All self λ x. T-Clone.total x` holds [C16, D5].", "Next. [C1]"])


class Page(unittest.TestCase):
    def test_self_contained_with_the_same_csp(self):
        data = pack.read_pack(os.path.join(STORIES, EXAMPLES["cat"]))
        html = viewer.page(data)
        self.assertIn("content=\"default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:\"", html)
        for bad in ("src=\"http", "<link", "@import", "url(http"):
            self.assertNotIn(bad, html)
        self.assertIn("id=\"isosvg\"", html)
        self.assertLess(len(html.encode("utf-8")), 1_500_000)

    def test_page_does_not_depend_on_the_hash_seed_or_the_compressor(self):
        """Two rebuilds on one machine are byte-equal. The committed page may come from another machine, whose zlib
        writes other bytes for the same data, so the page around the block and the data in it are compared."""
        path = os.path.join(STORIES, EXAMPLES["vec"])
        out = []
        for seed in ("1", "2"):
            with tempfile.TemporaryDirectory() as folder:
                target = os.path.join(folder, "index.html")
                subprocess.run([sys.executable, "-m", "rad2v", "html", path, "--out", target], cwd=ROOT, check=True,
                               capture_output=True, env=dict(os.environ, PYTHONHASHSEED=seed))
                with open(target, "rb") as handle:
                    out.append(handle.read())
        self.assertEqual(out[0], out[1])
        with open(os.path.join(STORIES, "vec", "index.html"), encoding="utf-8", newline="") as handle:
            committed = handle.read()
        self.assertEqual(viewer.unpack(committed), viewer.unpack(out[0].decode("utf-8")))
        digest = viewer.digest(pack.read_pack(path))
        self.assertIn(f'data-sha256="{digest}"', committed)
        # Another compressor's bytes for the same data: the comparison doesn't see them.
        with mock.patch.object(viewer, "gzip_bytes", lambda raw: gzip.compress(raw, 1, mtime=0)):
            other = viewer.page(pack.read_pack(path))
        self.assertNotEqual(other, committed)
        self.assertEqual(viewer.unpack(other), viewer.unpack(committed))


@unittest.skipUnless(browser.available(), "needs a local Chrome and websocket-client")
class IsoInBrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = browser.Browser(1600, 1000)

    @classmethod
    def tearDownClass(cls):
        cls.b.close()

    def open(self, name, fragment=""):
        self.b.open(os.path.join(STORIES, os.path.dirname(EXAMPLES[name]), "index.html"), fragment)
        return pack.read_pack(os.path.join(STORIES, EXAMPLES[name]))

    def test_q1_counts_equal_the_file(self):
        for name in EXAMPLES:
            with self.subTest(name):
                data = self.open(name)
                self.b.js("rad2vIso.activate(D.insights.tree.processes.map(p => p.entry).find(e => ISO.L.rooms[e]))")
                selected = self.b.js("state.fn")
                for level in ("far", "middle", "near"):
                    self.b.js("rad2vIso.fit()" if level == "far" else f"rad2vIso.go('{level}')")
                    self.b.js("rad2vIso.settle()")
                    self.assertEqual(self.b.js("rad2vIso.level().name"), level)
                    self.assertEqual(json.loads(self.b.js(COUNT_JS)), iso_expected(data, level, selected), level)
                self.assertEqual(self.b.errors(), [])
                self.assertEqual(self.b.requests()[1:], [])

    def test_q3_linking(self):
        self.open("vec")
        # A story sentence about Vec::push focuses its room in the map.
        unit = self.b.js("Object.entries(UNITS).find(([k, u]) => (u.steps || []).some(s => s.startsWith(FUNS[Object.keys(FUNS).find(f => FUNS[f].name === 'Vec::push')].id + ':')))[0]")
        self.b.js(f"selectUnit('{unit}', true)")
        push = self.b.js("Object.keys(FUNS).find(f => FUNS[f].name === 'Vec::push')")
        self.assertTrue(self.b.js(f"rad2vIso.state().els['{push}'].classList.contains('sel')"))
        # A room selected in the map selects its part in the story, the diagram and the process map.
        node = self.b.js("Object.keys(FUNS).find(f => FUNS[f].name === 'Vec::pop')")
        self.b.js(f"rad2vIso.activate('{node}')")
        self.assertEqual(self.b.js("state.part"), node)
        self.assertGreater(self.b.js("document.querySelectorAll('#doc .u.rel').length"), 0)
        self.assertEqual(self.b.js("document.querySelector('#diagram .node.current').dataset.node"), node)
        self.assertIn("Vec::pop", self.b.js("document.getElementById('map-title').textContent"))
        # Every node of the top-down diagram, library and ambiguous leaves included, selects something in the map.
        missing = self.b.js("[...document.querySelectorAll('#diagram .node[data-node]')].map(e => e.dataset.node)"
                            ".filter(n => { selectNode(n, true); return !document.querySelector('#isoworld .sel'); })")
        self.assertEqual(missing, [])
        # Walking the story moves the marker.
        before = self.b.js("JSON.stringify(rad2vIso.state().markerAt)")
        self.b.js("walkTo(1); walkTo(1)")
        self.assertNotEqual(self.b.js("JSON.stringify(rad2vIso.state().markerAt)"), before)

    def test_q4_positions_do_not_change(self):
        digests = []
        for _ in range(2):
            self.open("vec")
            digests.append(hashlib.sha256(self.b.js("JSON.stringify(rad2vIso.dump())").encode()).hexdigest())
        self.assertEqual(digests[0], digests[1])

    def test_two_d_only_restores_p3(self):
        self.open("cat", "#2d")
        self.assertEqual(self.b.js("getComputedStyle(document.getElementById('iso')).display"), "none")
        self.assertEqual(self.b.js("getComputedStyle(document.querySelector('main')).gridTemplateColumns.split(' ').length"), 2)


if __name__ == "__main__":
    unittest.main()
