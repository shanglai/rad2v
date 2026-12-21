# The isometric map

The middle pane of rad2v's viewer (`index.html`) draws the program as a building seen from
above at 30 degrees: one floor per level of the top-down story, see-through, in a blueprint
style. It is drawn in hand-written SVG by [rad2v/iso.py](../rad2v/iso.py), inside the same
self-contained page (Content-Security-Policy `default-src 'none'`, no library, no network).

It draws **only what the viz file holds**. Every element carries `data-iso-kind` and a key
(`data-k`) that names the fact, function or tree entry it stands for, and
`tests/test_p4.py` (gate Q1) derives the count of each kind from the file on its own and
compares it with what the page drew.

## Mapping: what each shape is

| In the picture | `data-iso-kind` | Key | From the viz file | Count (Q1) |
|---|---|---|---|---|
| Ground slab, with a grid | `slab` | `SYS` | the project (`project`) | 1 |
| Floor plates: promises, processes, parts, foundation | `floor` | `floor:<name>` | the levels of `insights.tree` | 4 |
| Level 4: a tile per promise | `promise` | `promise:<feature id>` | `insights.features` with `group` `promises` whose `part` is an entry of a drawn process | as said |
| Level 3: a hexagonal prism per process | `process` | `process:<P>` | `insights.tree.processes` whose entry has a room | as said |
| Vertical shaft from a prism to its entry room | `shaft` | `shaft:<P>` | the same processes | = processes |
| Level 2: crate zone | `crate` | `crate:<name>` | `signals.functions[].crate` of the rooms | distinct crates |
| Level 2: module zone inside a crate | `module` | `module:<crate>/<module>` | `signals.functions[].module` (`(crate root)` when empty) | distinct (crate, module) |
| Level 2: a room per function | `room` | `F<n>` | `signals.functions` not in `tree.unreached` | as said |
| Floating cube beside the stack | `cube` | `F<n>` | `insights.tree.unreached` | as said |
| Pipe between rooms | `pipe` | `pipe:<from>><to>` | distinct `(from, to)` of `tree.processes[].edges` (resolved calls) | as said |
| Dashed ghost cube on a roof | `ghost` | `ghost:<fact id>` | `insights.findings` of kind `ambiguous` or `opaque`, on the function its first fact names | as said |
| Foundation: drum (library) or box (dependency) | `machine` | `machine:<name>` | distinct names in `tree.processes[].leaves` (`origin`) | as said |
| Dashed pipe down to a machine | `libpipe` | `libpipe:<from>><name>` | distinct `(from, name)` of the leaves | as said |
| Foundation: a pillar per function | `pillar` | `pillar:<F>` | `signals.functions[].status` and its status fact | = functions |
| Inside the selected room (near zoom): a step | `step` | `<F>:s<n>` | `signals.control[F].steps`, containers left out | non-container steps |
| Leader notes at the right margin | `note` | the feature id | the selected function's `insights.features` | (overlay, not counted) |

Counts on the committed examples (drawn = derived, gate Q1):

| | slab | floor | pillar | room | cube | crate | module | process | shaft | pipe | promise | machine | libpipe | ghost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cat | 1 | 4 | 3 | 3 | 0 | 1 | 1 | 1 | 1 | 2 | 2 | 2 | 2 | 3 |
| vec | 1 | 4 | 12 | 8 | 4 | 2 | 2 | 7 | 7 | 2 | 9 | 3 | 3 | 28 |
| zlib compress | 1 | 4 | 3 | 3 | 0 | 1 | 1 | 1 | 1 | 2 | 2 | 6 | 6 | 4 |
| stress (`ray_tracer/scenes`) | 1 | 4 | 216 | 198 | 18 | 1 | 34 | 126 | 126 | 718 | 126 | 2 | 6 | 642 |

## Channels

- **Shape is kind**: prism = process, room = function, drum = library function, box =
  dependency function, ring = loop, diamond = branch, triangle outlet = an end, dot = a call.
- **Line style is status**: solid = `verdict`; dotted = `not-run`; dashed = `assumed`, or not
  known statically (ghosts, ambiguous calls); a broken pillar = `build-failed` or another
  failure.
- **Position is level and call order**: floors in the order of the top-down story; rooms in the
  order the processes call them, then the rest; machines in a front row.
- **Color** separates only the four fact kinds (derived, contract, status, author's comment) and
  the selection. Nothing is told by color alone: every colored note also names its kind in text.

## Zoom levels (semantic zoom)

The level follows the scale `k` against the fit scale (`k_fit`) and a room's size on screen; between levels the extra layers fade in; the toolbar
shows it (`FAR`, `MIDDLE`, `NEAR`) with the scale.

| Level | When | Shown |
|---|---|---|
| far | the whole building fits | floors, zones, processes, pillars, machines; rooms faint; floor names |
| middle | `k / k_fit` past 1.375 (fades in from 1.15) | room names, prisms and shafts named, pipes, ghosts, crate and module labels, the selection's glyph strips and leader notes |
| near | a room's side, 56 units, at least 225 px on screen (`k` ≥ about 4) | the selected room's control skeleton: steps in order on a belt, loops with their circuit and exit, branches, ends, `?` and panic exits |

Text keeps a constant size on screen at any zoom, and lines keep their width.

## What it does

- True isometric (orthographic, 30-degree axes); quarter-turn rotation (⟲ ⟳); explode the floors
  apart; show one floor only; fit (`0`) and focus on the selection.
- Pan by drag or arrow keys, zoom by wheel, pinch or `+`/`-`.
- Links both ways: selecting a room, prism, pillar, ghost or machine selects the function (or
  fact) in the story, the top-down diagram and the process map; selecting a sentence, a diagram
  node (library and ambiguous leaves included) or a step lights the matching elements. The
  story walk (Previous/Next, `j`/`k`) moves a marker to the step or element the sentence is
  about.
- Tab enters the map and walks its elements in story order (system, processes, rooms with their
  steps, then the rest); Enter selects. The story pane is the text alternative of the whole map.
- Dark blueprint theme by default, light with `#light`; `#2d` hides the map and gives back the
  P3 layout. The right column folds away ("Diagrams").
- The layout is computed from the file alone, in a fixed order, with no randomness:
  `rad2vIso.dump()` gives the same positions for the same file (gate Q4).

## What it does not draw

From the three reference pictures (a building cutaway, nested translucent boxes, an orange
holographic HUD) it takes the stacked see-through floors, the blueprint line work, the margin
labels and leader notes, the reticle around the selection and the glyph strips. It does not
take: the figure in the HUD picture; perspective or lighting; decorative hex grids, particles,
scan lines or animation; numbers or gauges that no fact backs. Everything on screen is a fact
or a label of one.

It also draws no per-closure maps, no data flow between rooms (only calls), and no per-function
proof beyond the status the file records (a verdict is per crate).

## Cost

About 55 KB more page than P3 (cat 200,383 bytes against 142,834). On vec (481 SVG elements)
a pan, zoom step or selection takes 14 to 28 ms (median) in headless Chrome. On the 216-function
stress file (10 MB page, 8,727 SVG elements) the page loads in about 1.3 s and a pan takes about
70 ms, a zoom step about 100 ms and a selection about 220 ms: usable, not smooth.
