"""P5: rooms that show their insides, fit, labels, the right column, the embedded file, the ledger.

The browser checks run the gates of `tests/iso_gates.py` on the committed example stories; they
need a local Chrome and `websocket-client`, and are skipped without them.
"""

import ast
import base64
import gzip
import json
import os
import re
import tempfile
import unittest
from unittest import mock

from rad2v import llm, pack, viewer

from . import browser, iso_gates

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STORIES = os.path.join(ROOT, "examples", "stories")


class Ledger(unittest.TestCase):
    ANSWER = {"candidates": [{"content": {"parts": [{"text": "ok [C1]"}]}, "finishReason": "STOP"}],
              "usageMetadata": {"promptTokenCount": 1000, "candidatesTokenCount": 100}}

    def setUp(self):
        # A placeholder, never a real key: _post is mocked.
        patch = mock.patch.dict(os.environ, {"GOOGLE_API_KEY": "placeholder"})
        patch.start()
        self.addCleanup(patch.stop)

    def client(self, budget):
        client = llm.Client("google", tempfile.mkdtemp(), budget, sleep=lambda s: None)
        patch = mock.patch.object(client, "count", return_value=1000)
        patch.start()
        self.addCleanup(patch.stop)
        return client

    def test_actual_and_worst_case_are_separate(self):
        client = self.client(1.0)
        with mock.patch.object(llm, "_post", side_effect=[llm.CallFailed("timeout", True), self.ANSWER]):
            client.ask("s", "p")
        row = client.ledger()
        paid = client.cost(client_usage(self.ANSWER))
        self.assertAlmostEqual(row["actual"], paid, places=6)
        self.assertGreater(row["worst_case"], row["actual"])
        text = llm.ledger_table([row])
        self.assertIn("actual", text)
        self.assertIn("worst case", text)

    def test_the_cap_is_on_the_worst_case(self):
        estimate = (1000 * 0.75 + llm.MAX_OUTPUT * 3.75) / 1e6
        client = self.client(estimate * 1.5)
        with mock.patch.object(llm, "_post", side_effect=llm.CallFailed("HTTP 503", True)) as post:
            with self.assertRaises(Exception):
                client.ask("s", "p")
        self.assertEqual(post.call_count, 1)  # A second attempt could pass the cap, so it is not made.
        self.assertEqual(client.actual, 0)


def client_usage(answer):
    meta = answer["usageMetadata"]
    return {"input": meta["promptTokenCount"], "output": meta["candidatesTokenCount"]}


class Embedded(unittest.TestCase):
    def test_the_page_holds_the_whole_file_compressed(self):
        data = pack.read_pack(os.path.join(STORIES, "vec", "vec.rad2v"))
        html = viewer.page(data)
        found = re.search(r'data-encoding="gzip-base64"[^>]*>([^<]+)<', html)
        raw = base64.b64decode(found.group(1))
        self.assertEqual(json.loads(gzip.decompress(raw)), data)
        self.assertEqual(raw[4:10], bytes(4) + raw[8:10])  # No time stamp in the header.
        self.assertEqual(html, viewer.page(data))


class Plugin(unittest.TestCase):
    def test_branches_are_not_fan_outs(self):
        with open(os.path.join(ROOT, "rad2v", "ad2v_plugin.py"), encoding="utf-8") as handle:
            tree = ast.parse(handle.read())
        kinds = next(ast.literal_eval(n.value.args[0]) for n in ast.walk(tree)
                     if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "node_kinds")
        self.assertEqual(kinds, {"module", "function", "loop", "cli_command"})
        import sqlite3
        for name, loops in (("cat", 2), ("vec", 3)):
            db = sqlite3.connect(f"file:{os.path.join(ROOT, 'examples', 'ad2v', name + '.ad2v').replace(os.sep, '/')}?mode=ro", uri=True)
            self.addCleanup(db.close)
            count = dict(db.execute("SELECT kind, COUNT(*) FROM nodes GROUP BY kind"))
            self.assertNotIn("fan_out", count)
            self.assertEqual(count["loop"], loops)


@unittest.skipUnless(browser.available(), "needs a local Chrome and websocket-client")
class Map(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = browser.Browser(1600, 1000)

    @classmethod
    def tearDownClass(cls):
        cls.b.close()

    def passed(self, found):
        for name, row in found.items():
            self.assertTrue(row["pass"], (name, row))

    def test_r1_rooms(self):
        self.passed(iso_gates.rooms(self.b, ["cat", "vec"]))

    def test_r2_fit(self):
        self.passed(iso_gates.fit(self.b, iso_gates.PROJECTS))

    def test_r3_labels(self):
        found = iso_gates.labels(self.b, ["cat", "zlib-compress"])
        self.passed(found)
        self.assertEqual([it["every_room_bad"] for it in found.values()], [[], []])

    def test_r4_column(self):
        self.passed(iso_gates.column(self.b, ["cat"]))

    def test_the_column_is_dragged_and_not_stored(self):
        self.b.open(iso_gates.page("cat"))
        width = "document.getElementById('right').getBoundingClientRect().width"
        before = self.b.js(width)
        x, y = json.loads(self.b.js("(() => { const r = document.getElementById('colsplit').getBoundingClientRect(); return JSON.stringify([r.left + r.width / 2, 400]); })()"))
        for kind, at in (("mousePressed", x), ("mouseMoved", x - 60), ("mouseMoved", x - 120), ("mouseReleased", x - 120)):
            self.b.call("Input.dispatchMouseEvent", type=kind, x=at, y=y, button="left", buttons=0 if kind == "mouseReleased" else 1, clickCount=1)
        self.assertAlmostEqual(self.b.js(width), before + 120, delta=3)
        self.assertEqual(json.loads(self.b.js(iso_gates.COLUMN))["nodes_out"], 0)
        self.assertEqual(self.b.errors(), [])
        html = viewer.page(pack.read_pack(os.path.join(STORIES, "cat", "cat.rad2v")))
        for word in ("localStorage", "sessionStorage", "document.cookie"):
            self.assertNotIn(word, html)

    def test_no_diagram_edge_passes_behind_another_node(self):
        # An edge behind a sibling reads as a call that sibling makes, which no fact backs.
        js = """(() => { const bad = []; let edges = 0; for (const fn of Object.keys(FUNS)) { selectNode(fn, false);
          const nodes = [...document.querySelectorAll('#diagram .node')].map(e => e.querySelector('title').parentNode.getBoundingClientRect());
          for (const p of document.querySelectorAll('#diagram path.edge')) { edges++; const m = p.getScreenCTM(), n = p.getTotalLength();
            for (let d = 3; d < n - 3; d += 2) { const q = p.getPointAtLength(d).matrixTransform(m);
              if (nodes.some(r => q.x > r.left + 2 && q.x < r.right - 2 && q.y > r.top + 2 && q.y < r.bottom - 2)) { bad.push(fn); break; } } } }
          return JSON.stringify({edges, bad}); })()"""
        for name in iso_gates.PROJECTS:
            self.b.open(iso_gates.page(name))
            got = json.loads(self.b.js(js))
            self.assertGreater(got["edges"], 0)
            self.assertEqual(got["bad"], [], name)

    def test_a_cut_note_shows_its_full_text_on_focus(self):
        self.b.open(iso_gates.page("vec"))
        self.b.call("Emulation.setFocusEmulationEnabled", enabled=True)  # Headless pages fire no focus events otherwise.
        got = json.loads(self.b.js("""(() => { for (const fn of Object.keys(ISO.L.rooms)) { rad2vIso.activate(fn); rad2vIso.go('middle'); rad2vIso.settle();
          const cut = ISO.notes.find(n => n.g.dataset.cut === '1'); if (!cut) continue;
          cut.g.focus(); const tip = document.getElementById('isotip');
          return JSON.stringify({title: cut.g.querySelector('title').textContent, tip: tip.textContent, shown: getComputedStyle(tip).display !== 'none' && !tip.hidden}); } return 'null'; })()"""))
        self.assertIsNotNone(got)
        self.assertTrue(got["shown"])
        self.assertIn(got["tip"].strip()[:60], got["title"])

    def test_a_hidden_floor_catches_up_when_it_comes_back(self):
        self.b.open(iso_gates.page("vec"))
        got = json.loads(self.b.js("""(() => { const rooms = Object.keys(ISO.L.rooms), pick = document.querySelector('#isobar select');
          rad2vIso.activate(rooms[0]); pick.value = [...pick.options].find(o => /found/i.test(o.value + o.textContent)).value; pick.dispatchEvent(new Event('change'));
          rad2vIso.activate(rooms[1]); pick.value = pick.options[0].value; pick.dispatchEvent(new Event('change')); rad2vIso.settle();
          return JSON.stringify(rooms.slice(0, 2).map(f => ISO.els[f].classList.contains('sel'))); })()"""))
        self.assertEqual(got, [False, True])


if __name__ == "__main__":
    unittest.main()
