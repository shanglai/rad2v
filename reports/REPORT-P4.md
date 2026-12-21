# REPORT P4: the isometric map, the ad2v bridge, and the move to Gemini 3.8 Flash

Session of 2026-12-21 (UTC). Rattle at `3237c1496bb7566637d2bacf51c67d8c984d4e56` (clone at
`../rattle-src`, read only; nothing from it was executed). Evidence: P1's folder
`../rattle-evidence/p1-2026-12-21/evidence/`. Evidence marks: **[V]** I ran it or read the line,
**[I]** inferred, **[N]** not checked. Parts done in order A, B, C; all three are done. No cloud
resource was created, enabled or changed.

## 1. Gates

| Gate | Result | Numbers behind it |
|---|---|---|
| Q1 mapping | **Pass** [V] | `tests/test_p4.py::test_q1_counts_equal_the_file` derives each element kind's count from the viz file alone (`iso_expected`) and compares it with the `data-iso-kind` elements the page drew: equal on cat, vec and zlib compress (counts in §3), 0 console errors, 0 requests besides the page. The same check on the stress file (`ray_tracer/scenes`, 216 functions): equal, 15 kinds, e.g. 198 rooms, 18 cubes, 718 pipes, 642 ghosts, 34 modules, 21 steps in the selected room. Mapping table: [docs/ISO-MAP.md](docs/ISO-MAP.md). |
| Q2 screenshots | **Pass** [V] | 18 files `docs/img/iso-<project>-<far\|middle\|near>-<dark\|light>.png` (cat, vec, zlib-compress), 1600×1000, written by `python -m tests.iso_gates shots`; the level shown in the toolbar matched the file name in 18/18; 0 console errors. List in §3. |
| Q3 linking | **Pass** [V] | `python -m tests.iso_gates linking` (counts in §5): every room selects its story units, diagram node and process map (cat 3/3, vec 12/12, zlib 3/3); every story unit lights the map (123/123, 311/311, 139/139); every top-down diagram node selects something in the map (8/8, 8/8, 6/6, after a fix: library and ambiguous leaves now select their machine or ghost); every pillar and ghost opens its fact; the walk moves the marker on 23/33, 37/62, 22/30 steps (the rest stay on the same step or element). Unit test: `test_q3_linking`. |
| Q4 deterministic | **Pass** [V] | `index.html` byte-identical across `PYTHONHASHSEED` 0, 1, 2, 3, 7, 11: the three examples rebuilt from source with seeds 3 (cat), 7 (vec), 11 (zlib), with the LLM cache and no keys in the environment, equal the committed `.rad2v`, `index.html`, `STORY.md` and `STORY.llm.*.md` (`cmp`, 11/11 files); `test_page_bytes_do_not_depend_on_the_hash_seed` renders vec with seeds 1 and 2. Positions: `rad2vIso.dump()` (every element key, kind and anchor) hashed after two loads: equal on vec (`test_q4_positions_do_not_change`) and on the stress file. |
| Q5 self-contained | **Pass** [V] | CSP unchanged: `default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:`; 0 external `src`/`href`; 0 network requests besides the page. Sizes against P3: cat **200,383** (P3 142,834, +57,549), vec **382,605** (328,512, +54,093), zlib **242,942** (185,398, +57,544) bytes. cat < 1.5 MB. The growth is the map's code and style (about 55 KB, the same in every page). |
| Q6 performance | **Pass with a caveat** [V] | Headless Chrome, 1600×1000, 3 loads each, 30 scripted pans, 30 zoom steps, up to 30 selections per load, each timed to two animation frames. vec: load event 66–227 ms, pan median 14.0 ms (p95 26.5), zoom 13.9 (22.6), select 28.3 (43.0). Stress file (10,133,772-byte page, 8,727 SVG elements): load 1,243–1,381 ms, pan median 68.6 ms (p95 86.3), zoom 104.2 (270.9), select 221.0 (348.5). Usable on the stress file, not smooth (§6). |
| Q7 bridge | **Pass** [V] | B1–B5 pass; [docs/AD2V-BRIDGE.md](docs/AD2V-BRIDGE.md) and §7. |
| Q8 Gemini | **Pass, with history left as is** [V] | Only `gemini-3.8-flash` in code, defaults, docs, prices and examples: `test_only_gemini_3_8_flash` finds 0 other `gemini-<version>` ids in tracked and new `.py .md .json .toml .rad2v .html` files outside `reports/` and `REPORT.md`. Left: the P3 canon tables `tests/canon/{cat,vec,zlib-compress}.md` name "Gemini 3.1 Flash-Lite" as the model of the P3 column (4 lines), and `reports/` names older models in history (6 files): both record what was run then (steering question 2). Endpoint: `https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash:generateContent` (`google`); Vertex `https://aiplatform.googleapis.com/v1/projects/{p}/locations/global/publishers/google/models/gemini-3.8-flash:generateContent`, or the express-mode URL without a project. Vertex refuses any location but `global` (`test_vertex_refuses_other_locations`); retries bounded and counted (`test_retries_are_bounded_and_counted`, `test_retry_then_answer_is_recorded_and_replayed`, `test_a_refused_request_is_not_retried`). Stories regenerated (§8). |
| Q9 regression | **Pass** [V] | P3 M5 (`tests/story_check.py`): ids resolve on every line of the 9 renderings (70/70/70, 130/130/130, 87/87/87 lines), units 123/311/139 and features 29/84/23 cite only existing ids, every function and status cited. M7 (`tests/relint.py`): **0 violations** in 9 renderings. M0: the three files validate against `schema/rad2v-v0.2.schema.json` (0 errors each) and rebuild byte-identically (Q4). P0 G1: 2,130/2,130 fns, 1,894/1,894 `.rt` fns, 1,918/1,918 clauses, 325/325 ghosts, 0 diagnostics (71 s). G2: both runs JSON `d7bfd0fb…487a51` (39,575,624 bytes), SQLite content `ab82cc68…48364a`, same (139 s); differs from P3's `2daada60…` only by `__version__` 0.3.0 → 0.4.0 (same length, same byte count; `git diff HEAD` on extract, parser, metrics, workspace, store is empty) [V for the diff, I for the cause]. Full suite: **90 tests, OK** (319.5 s, while other jobs ran; 204.5 s earlier in the session; P3 had 74). |
| Q10 clean | **Pass** [V] | §2 and §11. LLM spend recorded $0.0041, worst case below $0.04 of the $1 cap (§10). |

## 2. Side effects

| What | Where | Removed? |
|---|---|---|
| Headless Chrome instances and their profiles (`rad2v-chrome-*`, one per test or gate run) | system temp folder | each deleted on close; `ls %TEMP%\rad2v-chrome-*` finds 0 [V] |
| `ad2v view` servers on 127.0.0.1:8811 and :8812 (Part B) | local processes | stopped (background tasks ended) [V] |
| A virtualenv with `ad2v==0.7.0` and `rad2v` installed editable (Part B) | session scratchpad `ad2v-venv` (32 MB) | deleted (§11) |
| `rad2v.egg-info` from the editable install | repo root, gitignored | deleted (§11) |
| Stress file and its page, fixture `.rad2v`/`.ad2v` copies, probe and screenshot scripts, draft screenshots | session scratchpad | deleted (§11) |
| LLM answers cache | `out/llm_cache/` (gitignored) | kept: makes reruns free; 42 small JSON files (40 in P3) |
| API keys | read from files in a folder outside the repository into an environment variable for one `python` process each; never printed (outputs piped through a redaction filter), never written | nothing to remove |
| Two key-kind probe requests (one Gemini API, one Vertex express) | Google | answers: HTTP 503 "high demand" (Gemini API: key accepted) and HTTP 403 "Agent Platform API has not been used in project 76809225462 before or it is disabled" (Vertex). Nothing was enabled or changed. |
| Cloud | none | n/a |

## 3. The isometric map as built

The middle pane of `index.html` ([rad2v/iso.py](rad2v/iso.py), about 720 lines of Python
holding CSS, JS and the legend). Drawn in hand-written SVG: a true isometric projection
`P(x, y, z) = ((a − b)·cos 30°, (a + b)/2 − z)`, where `(a, b)` are the ground coordinates
turned by quarter turns about the floor's center; painter's order by depth `a + b`. No library,
no canvas, no WebGL. Layout from the file alone, in a fixed order: rooms in the order the
processes call them, then the rest; crates in the file's order; modules packed in shelves;
floor gap scaled to the floor's size. The same file gives the same positions (Q4).

From bottom to top: the **foundation** (a drum per library function and a box per dependency
function the project calls, dashed pipes down to them; a pillar per function for its proof
status: solid lit `verdict`, dotted `not-run`, dashed `assumed`, broken for a failure), the
**slab** (the system, with a grid), **level 2 parts** (crate and module zones, a room per
function, pipes for resolved calls, dashed ghost cubes for ambiguous calls and opaque steps,
floating cubes for unreached parts), **level 3 processes** (a hexagonal prism per entry point and
a shaft down to its entry room), **level 4 promises** (a tile per promise feature of an entry
point). The selection gets a reticle, two glyph strips ("VERDICT · TOTAL", "8 STEPS · 13 CALLS ·
6 FEATURES") and leader notes at the right margin, one per feature, colored by fact kind.

Zoom levels (semantic zoom, shown in the toolbar): **far** (the building: floors, zones,
prisms, pillars, machines; rooms faint), **middle** (`k / k_fit` ≥ 1.375: names, pipes, ghosts,
glyph strips and leader notes), **near** (a room's side ≥ 225 px: the selected room's control
skeleton on its floor: steps on a belt in order, a ring with its dashed circuit and exit tick for
a loop, a diamond for a branch, an outlet for an end, a red tick for a `?` or panic exit, a dot
for a call). Text stays the same size on screen; lines keep their width.

Behaviors (A2): quarter-turn rotation (⟲ ⟳), pan (drag, arrows), zoom (wheel, pinch, `+`
`-`), fit (`0`), focus on the selection, explode floors, one floor only, legend; linking both
ways with the story, the diagram and the process map; the story walk moves a marker; dark
blueprint theme by default, light with `#light`; story left, map in the middle, the right column
folds away ("Diagrams"); "2D only" (`#2d`) hides the map and gives back P3's two columns
(`test_two_d_only_restores_p3`). Accessibility: every element is a `role=button` in a roving
Tab order that follows the story (system, processes, rooms each followed by its steps, the rest);
Enter selects; the story pane is the text alternative.

Element counts (drawn = derived from the file, Q1):

| | slab | floor | pillar | room | cube | crate | module | process | shaft | pipe | promise | machine | libpipe | ghost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cat | 1 | 4 | 3 | 3 | 0 | 1 | 1 | 1 | 1 | 2 | 2 | 2 | 2 | 3 |
| vec | 1 | 4 | 12 | 8 | 4 | 2 | 2 | 7 | 7 | 2 | 9 | 3 | 3 | 28 |
| zlib compress | 1 | 4 | 3 | 3 | 0 | 1 | 1 | 1 | 1 | 2 | 2 | 6 | 6 | 4 |
| stress (`ray_tracer/scenes`) | 1 | 4 | 216 | 198 | 18 | 1 | 34 | 126 | 126 | 718 | 126 | 2 | 6 | 642 |

The 18 screenshots (bytes): `iso-cat-far-dark.png` 266,134; `iso-cat-middle-dark.png` 395,025;
`iso-cat-near-dark.png` 425,951; `iso-cat-far-light.png` 249,066; `iso-cat-middle-light.png`
345,449; `iso-cat-near-light.png` 312,136; `iso-vec-far-dark.png` 275,281;
`iso-vec-middle-dark.png` 367,282; `iso-vec-near-dark.png` 438,833; `iso-vec-far-light.png`
268,606; `iso-vec-middle-light.png` 358,930; `iso-vec-near-light.png` 345,370;
`iso-zlib-compress-far-dark.png` 294,757; `iso-zlib-compress-middle-dark.png` 440,230;
`iso-zlib-compress-near-dark.png` 444,483; `iso-zlib-compress-far-light.png` 272,953;
`iso-zlib-compress-middle-light.png` 380,761; `iso-zlib-compress-near-light.png` 331,520. Middle
and near views are centered on the first process's entry room (`main`), selected. Together 6.0 MB
of `docs/img/`.

## 4. What is not shown, and what was not taken from the reference pictures

Taken: stacked see-through floors (the building cutaway), nested translucent boxes and blueprint
line work on navy (the blueprint picture), margin labels, leader notes, the reticle and glyph
strips (the orange HUD, without its figure, as the owner asked). Not taken: the figure;
perspective and lighting; decorative hex grids, particles, scan lines, animation; any number or
gauge no fact backs. The orange of the HUD was not used: color separates only fact kinds and the
selection.

Not drawn: per-closure maps (out of scope); data flow between rooms (only calls); a per-function
proof (a verdict is per crate, so every pillar of a crate is the same); the model's wording (it
lives in the story pane, behind its toggle). Known rough edges [V, seen in screenshots]: at far
zoom the rooms are faint by design and small projects leave empty floor area; in the right
column at 1600 px the process map's "Next" button is partly cut off when the stepper is shown;
overlapping labels can occur at middle zoom on dense floors (vec's `process Vec::…` labels).

## 5. Linking, with counts

| | cat | vec | zlib compress |
|---|---|---|---|
| rooms → story units, diagram node, process map title | 3 / 3 / 3 of 3 | 12 / 12 / 12 of 12 | 3 / 3 / 3 of 3 |
| story units → map highlight | 123 / 123 | 311 / 311 | 139 / 139 |
| diagram nodes → map selection | 8 / 8 | 8 / 8 | 6 / 6 |
| pillars → fact panel | 3 / 3 | 12 / 12 | 3 / 3 |
| ghosts → fact panel | 3 / 3 | 28 / 28 | 4 / 4 |
| walk steps that move the marker (all processes) | 23 / 33 | 37 / 62 | 22 / 30 |
| control steps drawn inside rooms (sum over rooms selected) | 13 | 27 | 13 |
| console errors | 0 | 0 | 0 |

Before the fix in this session, library and ambiguous leaves of the diagram (`leaf:io::write`,
`leaf:push`, …) selected nothing in the map: 5/8, 4/8 and 4/6. They now select the machine of the
same name or the ghost of the same call fact. A walk step that does not move the marker is a unit
about the same step or element as the one before (for example two sentences about `main`). [V]

## 6. Performance (headless Chrome 1600×1000, Intel i7 family 6 model 165, 8 threads)

| Page | Bytes | SVG elements | Load event (3 loads) | Pan median / p95 | Zoom median / p95 | Select median / p95 |
|---|---|---|---|---|---|---|
| vec | 382,605 | 481 | 227, 77, 66 ms | 14.0 / 26.5 ms | 13.9 / 22.6 ms | 28.3 / 43.0 ms |
| stress (`ray_tracer/scenes`, 216 fns) | 10,133,772 | 8,727 | 1,243, 1,310, 1,381 ms | 68.6 / 86.3 ms | 104.2 / 270.9 ms | 221.0 / 348.5 ms |

First contentful paint: vec 660, 148, 128 ms; stress 60, 152, 176 ms (the first paint comes
before the map is built; the load event is the better number). Timings include two animation
frames (about 16 ms each at the frame clock), so 14 ms is the floor. An earlier run, while P0's
gates ran in parallel, gave the same order (vec pan 14.0 ms; stress pan 55.5, select 164.9 ms).
On the stress file every interaction rewrites the classes of all 8,727 elements; selection is
the slowest. Headless Chrome renders in software, so a desktop browser is likely faster [I].
Not measured: frames per second during a continuous drag, memory.

## 7. The ad2v bridge (Part B, time box 2 h)

A `rattle` extractor plugin for ad2v 0.7.0 ([rad2v/ad2v_plugin.py](rad2v/ad2v_plugin.py),
optional extra `rad2v[ad2v]`, entry point `ad2v.extractors`). ad2v was not modified. It reads the
`.rad2v` file only: a module per source file, a function node per function (source name as
label, item id and status in `attrs`), `loop` and `fan_out` nodes for loops and branches, `calls`
edges for resolved calls, a `cli_command` port and a static workflow per process. B1:
`ad2v extract` gives cat 12 nodes, 14 edges, 1 workflow; vec 32 nodes, 42 edges, 7 workflows;
`ad2v validate` conforms; conformance kit 8/8 on both (determinism rows 15/43, id stability
12/32, 0 lost). B2: `ad2v view` shows both (`docs/img/ad2v-cat.png`, `ad2v-vec.png`). B3: replay
of `main` 4/4 steps on cat, 8 on vec (`ad2v-*-replay.png`). B4: mapping table per fact kind and
status; `verdict` → `verified` is **impossible** without a fabricated JUnit record, so the plugin
writes no status beyond `implemented`/`none`. B5: 8 items for ad2v to show the story and linking,
8 for its viewer to look like Part A, with places and sizes. `examples/ad2v/cat.ad2v` (458,752 B)
and `vec.ad2v` (512,000 B) are committed (each < 1 MB). **Recommendation: two viewers for now;
rad2v's own is the main one; keep the plugin as the bridge.** Full text: [docs/AD2V-BRIDGE.md](docs/AD2V-BRIDGE.md).

## 8. Gemini 3.8 Flash (Part C1)

| Item | Value | Source |
|---|---|---|
| Model id | `gemini-3.8-flash`, Stable | Google model page, read 2026-12-21 [V by a fetch agent] |
| Providers | `google` (Gemini API, `GOOGLE_API_KEY`), `vertex` (Vertex AI, location fixed to `global`, refuses others; `VERTEX_PROJECT` optional, else express mode) | `rad2v/llm.py` [V] |
| The owner's key | a Gemini API key: the Gemini API accepted it (HTTP 503 "high demand", not 401/403); Vertex express answered 403 "API not enabled in project 76809225462". So `--llm google`. The Vertex API was not enabled (owner decision 5) | probe, 2 requests [V] |
| Sampling | none sent: temperature, topP and topK are ignored by 3.8 Flash (generateContent reference); repeatability from the cache | [V for the code; the docs claim per the fetch agent] |
| Thinking | `thinkingConfig.thinkingLevel = "LOW"` (lowest accepted on 3.8; `MINIMAL` refused); recorded in the code and docs; thinking tokens billed as output | [V code] |
| Price (Gemini API Standard and Vertex global) | $0.75 / M input, $3.75 / M output, $0.075 / M cached, through 2026-12-31; from 2027-01-01 $1.50 / $7.50 / $0.15; `llm.prices(provider, today)` picks by date | aistudio.google.com/docs/pricing, cloud.google.com/vertex-ai/generative-ai/pricing, read 2026-12-21 |
| Retries | at most 3 after the first, on 429/5xx/timeouts, waits 4, 12, 30 s (≤ 60 s in all); every attempt counted against the budget at its worst-case estimate; failures recorded in the viz file's `model.<provider>.failures`; a provider that still fails gets a `failed` section | tests [V] |
| Regeneration | vec: Gemini answered after **two HTTP 503** attempts (both recorded in `vec.rad2v`); 5/5 features accepted. cat and zlib have no model slot (no call). | [V] |

Differences from P3 (vec, the only file with model wording): Gemini's T3 changed from "The
`result` is a clone of `self.now`." to "If it returns, `is_clone self.now result` holds."; T71,
T72, T79 and T80 now quote the formulas (`specs.All self.now λ x. …`, `specs.Any …`) and explain
All and Any. Haiku's wording (regenerated because prompts now use source names) kept its meaning,
rephrased ("the clone operation on `x` ends", "panics only if…"). One rad2v bug found on the way:
the sentence splitter split inside code spans (`λ x. T-Clone`), so 3 of Gemini's 5 features were
first rejected as "no id cited"; fixed (`sentences()` masks code spans), then 5/5 accepted. [V]

C2: prose uses source names (`Vec::push`, `<Node as Clone>::clone` on a clash), item ids stay in
facts (`source_names`, tested); the viewer's "Model wording" toggle is off by default, cycles
through the providers in the file and labels each model-worded sentence; story.py's dead P2
rendering code is gone (875 → 367 lines); the README says where the keys are. [V]

## 9. Format changes

`rad2v/0.2` ([docs/FORMAT.md](docs/FORMAT.md), [schema/rad2v-v0.2.schema.json](schema/rad2v-v0.2.schema.json);
0.1's schema kept): each function row gains `module` (the Rattle module path, empty at the
crate root), which the map uses for its zones; `name` is now the source name; the `model` section
may hold `failures` (attempt, error) and `failed`; `prose_checks` is reserved for P5 and stays
empty. Nothing else changed: the map reads only what 0.1 already held plus `module`. Sizes:
cat.rad2v 105,032, vec.rad2v 287,254, compress.rad2v 147,586 bytes. [V]

## 10. LLM

| Provider | Model | Calls | Tokens in / out | Cost |
|---|---|---|---|---|
| anthropic | `claude-haiku-4-5` | 1 (vec) | 1,181 / 192 | $0.002141 |
| google | `gemini-3.8-flash` | 1 answered (vec) after 2 failed attempts (HTTP 503); 1 probe (503) | 1,139 / 298 | $0.001972 |
| vertex | `gemini-3.8-flash` | 1 probe (HTTP 403, API disabled) | 0 | $0 |

Recorded total **$0.004113**. rad2v counts each failed attempt at its worst case (1,139 input +
4,000 output tokens at $0.75 / $3.75 per M ≈ $0.0158), so its budget ledger shows ≤ $0.036 [I: a
503 is very likely not billed]. Well under the 1 USD cap. Verdicts: anthropic 5/5 accepted,
google 5/5 accepted. Prices: the constants in `rad2v/llm.py`, with URLs and the date read.

## 11. On disk outside the repo

| Path | Size | Why it stays |
|---|---|---|
| `../rattle-src` | git pack 155.68 MiB (P3's measure; the working tree was not measured, `du` did not finish) | Rattle clone at the pinned commit, read as data; needed by every build |
| `../rattle-evidence/p1-2026-12-21` | 11 MB | P1 evidence, input of `--evidence` |
| `out/` in the repo (gitignored) | 316 MB | P0–P2 corpus outputs and `out/llm_cache` (42 files) |
| session scratchpad | 0 files | emptied: ad2v virtualenv (32 MB), stress file and page (19 MB), `.ad2v` and `.rad2v` copies, screenshots drafts, probe and gate outputs, scripts |

Nothing else was added outside the repo. [V]

## 12. Git

One commit on `main`, on top of `a766c77`, with the message "P4: the isometric map, the ad2v
bridge, and the move to Gemini 3.8 Flash". Its hash and the push result are given in the
session's closing message, since this file is inside that commit. The staged diff, `out/`,
`reports/`, `examples/` and `docs/` are scanned for key prefixes and for the two key values
before committing. [V]

## 13. Questions for steering

1. **Vertex.** The owner's Google key is a Gemini API key; the Vertex API is not enabled in project
   76809225462, so the `vertex` provider is written and unit-tested but never called for real.
   Leave it so, or enable the API in a later phase (a GCP change, so the owner's call)? Google's
   express-mode table also did not list 3.8 Flash when read.
2. **History that names older Gemini models**: `reports/` (6 files) and the P3 canon tables
   `tests/canon/*.md` (4 lines, the P3 column's model). Keep them as history (my choice), or
   rewrite the canon tables with P4's output?
3. **Vertex's model page** lists default sampling values (temperature 1.0 …) while the
   generateContent reference says 3.6 Flash and later ignore them. rad2v sends none either way;
   flagging the discrepancy only.
4. **`fan_out` in the ad2v plugin.** A branch is mapped to ad2v's `fan_out` (its only diamond),
   which ad2v reads as parallel calls and flags as a risk. Keep it for the picture, or drop
   branches from the plugin until ad2v has a branch kind?
5. **Stress-file speed.** Selection takes about 220 ms on 8,727 elements. Worth a P5 item
   (update only changed elements, or cull far floors), or acceptable?
6. **Screenshots in git.** The 18 map screenshots add 6.0 MB to `docs/img/`. Keep them all, or
   keep a few and regenerate the rest on demand with `python -m tests.iso_gates shots`?
7. **Gemini's 503s.** 3 of the 4 requests to the Gemini API this session answered 503 "high demand". The
   retries handled it; should the budget ledger count failed attempts at zero instead of the
   worst case (it now over-states spend by up to $0.016 per failure)?

## 14. Proposed P5 scope

- The claim-label check on model prose (`prose_checks`), as deferred from P3/P4.
- The diagnostic catalog from the compiler's source, so failures name their kind.
- Map speed on large projects: update only changed elements; cull hidden floors.
- Map polish seen in the screenshots: label collisions at middle zoom, the right column's
  stepper cut-off.
- Optionally: a branch kind and a proof-status dimension proposed to ad2v (their decision).
