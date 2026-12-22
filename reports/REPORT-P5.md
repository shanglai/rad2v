# REPORT P5: map polish (rooms that show their insides, clean labels, speed)

Session of 2026-12-21. Rattle at `3237c1496bb7566637d2bacf51c67d8c984d4e56` (clone at
`../rattle-src`, read only; nothing from it was executed). Evidence: P1's folder
`../rattle-evidence/p1-2026-12-21/evidence/`. Marks: **[V]** I ran it or read the line, **[I]**
inferred, **[N]** not checked. Parts A, B and C are done. No cloud resource was touched and no model
was called. Whether the map looks right is the owner's call, from
[docs/img/p5-before-after/](docs/img/p5-before-after/) (six pairs, P4 left, P5 right).

## 1. Gates

All browser numbers: local headless Chrome, 1600×1000, on the committed example pages.

| Gate | Result | Numbers |
|---|---|---|
| R1 rooms | **Pass** [V] | `tests.iso_gates rooms`, counts derived from the file apart from the page. Far: a silhouette with visible size on every function, cat 3/3, vec 12/12, zlib 3/3; steps, loops, branches, ends, exits and IO door wrong on 0. Middle: miniatures 3/3, 12/12, 3/3, call counts wrong on 0. Near: steps drawn 13/13, 49/49, 13/13, each with text (12, 36 and 10 of them unshortened; the rest have the full text in a title). Smallest font 11.5 px, smallest text box 14 px high. |
| R2 fit | **Pass** [V] | 24 views (3 projects × 4 rotations × exploded or not): 94.3% of the pane's shorter side in all 12 normal views; 76.5% to 94.3% exploded; 0 px outside. Table in §4. |
| R3 labels | **Pass** [V] | Default middle view, 4 rotations × 3 projects: 0 overlaps, 0 labels crossed by a leader, 0 cut notes or labels without their full text, name outside the ring in 12/12. The same holds with every room selected in turn (56 views). With the placer's collision test disabled the gate fails on all three projects, so it can fail. |
| R4 right column | **Pass** [V] | 12 views (3 projects × 1280, 1440, 1600, 1920 px): 0 of 24 controls clipped, 0 diagram nodes outside the pane over every function, 0 process maps wider than the pane, no page wider than the window. |
| R5 speed, size | **Pass** [V] | Stress file medians: select **42.3 ms** (≤ 60), pan **13.9** (≤ 33), zoom **27.7** (≤ 50), map drawn at 412 / 352 / 409 ms (≤ 1,000); page **1,454,853 bytes** (< 3 MB). p95 is higher: §6. |
| R6 nothing lost | **Pass** [V] | Q1: drawn = derived at far, middle and near on the three examples and on the stress file. Q3: every count equals P4's (§5). Q4: the three pages byte-identical for `PYTHONHASHSEED` 0, 1, 2, 7, the stress page for 0 and 42; rebuilt from source with seeds 3 (cat), 7 (vec), 11 (zlib), and vec's `.rad2v` again with 42: same bytes; positions equal after two loads. Q5: one file, 0 requests, 0 external references, CSP unchanged. "2D only": the box of every visible element outside the map equals the P4 page's to 0.1 px (373, 664 and 339 elements, 0 different). |
| R7 ad2v plug-in | **Pass** [V] | 0 `fan_out` nodes; `ad2v validate`: both conform to format 0.7; conformance kit 8/8 on cat and on vec. §7. |
| R8 intact | **Pass** [V] | M5: every line's ids resolve in 9 renderings (70, 130 and 87 lines each), exit 0. M7: 0 violations in 9 renderings. G1: 2,130/2,130 fns, 1,918/1,918 clauses, 325/325 ghosts, 0 misses. G2: two runs equal, JSON SHA-256 `780b57e4…9ba2`. Full suite: **102 tests, all pass, 0 skipped**; module times 136 s (`test_p3`), 84 s (`test_rad2v`), 6, 5, 5 and 0 s, run side by side in about 2 min 20 s. |
| R9 clean | **Pass** [V] | §2, §9, §10. |

G1 and G2 ran before the last viewer fix (§5), which touches no extraction code; every other gate
was run after it.

## 2. Side effects outside the repo

| What | Where | Removed? |
|---|---|---|
| Virtualenv with `ad2v==0.7.0` and editable `rad2v` | session scratch folder | deleted [V] |
| `rad2v.egg-info`, and the `.rad2v` built into each fixture folder | in the tree, gitignored | deleted [V] |
| Headless Chrome and its profiles | system temp folder | each closed and deleted by the test tool; 0 `rad2v-chrome-*` folders remain [V] |
| P4 pages, stress file, gate outputs, helper scripts, draft pictures (65 MB) | session scratch folder | deleted before the commit [V] |
| Network | PyPI, for `ad2v` and its dependencies only | nothing to remove |
| Cloud, API keys, Git settings | not touched; no key file was read for a model call | n/a |

## 3. Rooms

The marks sit on the room's lid and keep their places from far to near. Full table, also in the
page's legend: [docs/ISO-MAP.md](docs/ISO-MAP.md).

- **Far**: bar = step, ring = loop, diamond = branch, triangle = end, red tick = `?` or panic exit,
  dashed = opaque step, bright door in the wall = does IO, dashed square = no body read.
- **Middle** adds a dot per call and a dashed line around a loop's steps with a tick where it leaves.
- **Near** adds the words of each condition, call and end, for the selected room only.

One room, `copy` in cat (6 steps: `let`, `loop`, `let … ?`, `if`, `return`, `write_all(…)?`) [V]:

- Far: three bars, a ring, a diamond and a triangle along the belt, two red ticks, a door.
- Middle: the same, with 4 call dots and the loop's circuit around the four steps inside it.
- Near: the same marks with text, such as the condition `count == 0` at the diamond.

## 4. Fit and labels

Each floor is now sized to what stands on it, and Fit measures the drawn building.

Share of the pane's shorter side, at 0 / 90 / 180 / 270 degrees [V]:

| | Normal | Exploded | Outside |
|---|---|---|---|
| cat | 94.3% in all four | 80.0 / 84.9 / 94.3 / 76.5 | 0 px |
| vec | 94.3% in all four | 80.5 / 82.0 / 84.9 / 83.3 | 0 px |
| zlib | 94.3% in all four | 86.0 / 94.3 / 94.3 / 82.8 | 0 px |

**Placement rule.** Labels are placed one by one: floor names; the selection; the words in the
selected room, or the promises at far; processes; rooms on the selected path; machines on it; other
rooms; other machines; promises; zones. Each tries above, higher, right, left, below. A place is
refused if it leaves the pane or meets a placed label, a note, a glyph strip, the ring, the leader or
the marker, or if a room's name would touch another room. If the whole text fits nowhere it is
shortened, then hidden. There is no randomness.

Default middle view, labels shown / hidden per rotation [V]. A label also counts as hidden when its
element is outside the pane:

| | 0 | 90 | 180 | 270 | Notes, cut to three lines |
|---|---|---|---|---|---|
| cat | 9 / 4 | 9 / 4 | 15 / 0 | 10 / 3 | 8, 3 cut |
| vec | 24 / 12 | 14 / 6 | 26 / 6 | 28 / 9 | 6, 0 cut |
| zlib | 10 / 3 | 13 / 1 | 19 / 0 | 13 / 1 | 9, 4 cut |

A cut note shows its full text on hover and on keyboard focus (tested by
`test_a_cut_note_shows_its_full_text_on_focus`). Panned into view at middle zoom, every foundation
machine has its name: cat 2/2, vec 3/3, zlib 6/6 (one shortened) [V].

## 5. Right column

- The top-down diagram wraps its rows and scales down to its pane; on these projects its scale stayed
  1.0. The process map scales to the width, not below 0.42. Both pan by drag.
- The bar at the column's left edge changes its width by drag or arrow keys. The width lives in a
  variable: the page uses no storage or cookie (tested).
- **A defect I introduced and fixed.** Wrapped rows drew edges behind other nodes, so in zlib `level`
  seemed to call `encode`, which no fact says. Edges now run in the gutters.
  `test_no_diagram_edge_passes_behind_another_node` failed on the old page and passes now.

Linking, the same as P4 [V]: rooms 3/12/3 to story, diagram and process map; story units
123/311/139; diagram nodes 8/8/6; walk 23/33, 37/62, 22/30; pillars 3/12/3; ghosts 3/28/4.

## 6. Speed and size

Three loads each; 30 pans, 30 zoom steps and up to 30 selections per load, timed to two animation
frames. P4 was measured again on this machine today, because its own report has slower figures (load
1,243–1,381, pan 68.6, zoom 104.2, select 221.0) [V].

| Stress file (216 functions) | P4 today | P5 | Target |
|---|---|---|---|
| Page, bytes | 10,133,772 | 1,454,853 | < 3 MB |
| Until the map is drawn, ms | 1,215 / 930 / 962 | 412 / 352 / 409 | ≤ 1,000 |
| Pan, median (p95) | 48.6 (77.1) | 13.9 (16.1) | ≤ 33 |
| Zoom step | 70.3 (171.5) | 27.7 (111.0) | ≤ 50 |
| Selection | 148.3 (202.4) | 42.3 (108.3) | ≤ 60 |
| SVG elements at far | 8,727 | 3,984 | |

| Page, bytes | P4 | P5 |
|---|---|---|
| cat | 200,383 | 155,986 |
| vec | 382,605 | 178,794 |
| zlib compress | 242,942 | 168,919 |

What was done: one CSS transform moves the drawing; a selection touches only elements whose state
changed; hidden and off-screen floors catch up later; detail enters the document at its zoom level;
the glow filter became a wide stroke; the browser skips laying out story text that is off screen; the
file is embedded as gzip and base64 with a fixed header.

- **No target was missed on the median, but the slowest 5% still take over 100 ms** for zoom steps and
  selections. The likely cause of the zoom peaks is the step that crosses into middle zoom and adds
  about 2,000 elements [I].
- P5 unpacks the file after the page's load event (78–90 ms), so the table uses the moment the map is
  drawn. P4 drew before its load event.

## 7. ad2v plug-in

Plug-in 0.2.0 no longer emits branches; loops stay as rings. With `ad2v==0.7.0` [V]: cat 10 nodes, 12
edges, 1 workflow (P4: 12, 14, 1); vec 30 nodes, 40 edges, 7 workflows (P4: 32, 42, 7); id stability
10 and 30 ids, 0 lost. `examples/ad2v/*.ad2v` and [docs/AD2V-BRIDGE.md](docs/AD2V-BRIDGE.md) are
updated. The four ad2v pictures were not retaken, so they still show P4's files.

## 8. What still looks rough

1. The default middle view (×1.4, centered on the selection) pushes part of the building out of the
   pane: in cat, `write_all` is cut at the left and the machines are below the edge.
2. The glyph strip counts differently from the room. `main` in cat says "5 steps", because the strip
   counts the two `match` arms, while the room draws 3 marks. Both come from the file.
3. Floor names can sit on top of rooms or pillars ("LEVEL 2 · PARTS" over `write_all`).
4. In vec at middle zoom, processes and promises overlap the rooms behind them; the picture is dense.
5. Many labels are hidden on the stress file: 361 hidden and 99 shown at middle.
6. Pillars and neighboring rooms show through at near zoom.
7. Notes longer than three lines are still cut (3 of 8 in cat, 4 of 9 in zlib).
8. Process map text gets small when a wide map is scaled to a narrow column.
9. In zlib, one machine's name is an id path, `vec-zeroed-impl-Vec-T-zeroed`, not a source name.

## 9. LLM calls and cost

| | Calls | From cache | Actual, USD | Worst case, USD |
|---|---|---|---|---|
| P5, Anthropic | 0 | 1 answer (vec) | 0.000000 | 0.000000 |
| P5, Google | 0 | 1 answer (vec) | 0.000000 | 0.000000 |
| P4, for comparison (its report) | | | 0.004113 | ≤ 0.036 |

No API key was in the environment during the rebuild [V]. cat and zlib have nothing for a model to
word. Runs with `--llm` now print this ledger. The budget is still enforced on the worst case; tests
cover both columns and the cap.

## 10. On disk

| Where | Size | What |
|---|---|---|
| `out/` (gitignored) | 316 MB | earlier phases' outputs and the LLM cache (42 files); P5 added nothing |
| `docs/img/` | 7.0 MB (P4: 6.9 MB) | twelve map pictures left, but the six pairs add 4.1 MB |
| `../rattle-src`, `../rattle-evidence` | not measured this session [N] | the pinned clone and P1's evidence, unchanged |
| Session scratch folder | 0 | emptied |

## 11. Git

One commit on `main`, on top of `f7f79a1`, message "P5: map polish …". A file cannot hold the hash of
its own commit, so the hash and the push result are in the session's closing message. The staged diff
is scanned for key patterns and for the two key values before the commit.

The version is 0.5.0. The viz format is unchanged (`rad2v/0.2`, schema untouched). In the examples'
`.rad2v` and `STORY*.md` files only the version string changed [V].

## 12. Questions for steering

1. **Default middle view.** Keep ×1.4 centered on the selection, or shift it so more of the building
   stays in the pane (§8.1)?
2. **Step count.** Should the glyph strip count what the room draws (3), or keep counting arms (5)?
   I left P4's number, since the prompt said not to change what is said.
3. **Before/after pairs.** Keep the 4.1 MB in git after the owner has judged them, or remove them in
   P6? They stay in history either way.
4. **Slowest 5%.** Is over 100 ms acceptable on the stress file, or should detail enter in slices?
5. **Schema text.** The description of `prose_checks` in the schema still says "Reserved for P5"; I
   left it because the format did not change. `docs/FORMAT.md` now says P6. Correct it in P6?

## 13. Proposed P6 scope

- The claim-label check on model prose, filling `prose_checks`.
- The diagnostic catalog from the compiler's source, so a failure names its kind.
- Small map fixes, if the owner's review asks for them: the default middle view, one step count,
  source names for library machines.
