# The isometric map

The middle pane of rad2v's viewer (`index.html`) draws the program as a building seen from
above at 30 degrees: one floor per level of the top-down story, see-through, in a blueprint
style. It is drawn in hand-written SVG by [rad2v/iso.py](../rad2v/iso.py), inside the same
self-contained page (Content-Security-Policy `default-src 'none'`, no library, no network).

It draws **only what the viz file holds**. Every element carries `data-iso-kind` and a key
(`data-k`) that names the fact, function or tree entry it stands for, and
`tests/test_p4.py` (gate Q1) derives the count of each kind from the file on its own and
compares it, at each zoom level, with what the page drew.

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
| Marks on a room or cube, every level | `silhouette` | the function | `signals.control[F]` (steps, ends) and its IO facts | = functions |
| The same marks with calls and loop circuits, from middle zoom | `miniature` | the function | the same, plus each step's `calls` | functions with a skeleton |
| Far zoom of a workspace with more than 40 functions: a block per crate | `block` | `block:<crate>` | the crate's functions and its crate status; it stands for their rooms | crates with functions |
| Line between two crate blocks | `crossing` | `crossing:<from>><to>` | distinct crate pairs of `tree.processes[].edges` | as said |
| Box or drum beside the parts floor | `outside` | `outside:<crate>` | `project.outside`: a crate outside the project that its functions call; box = another folder's crate, drum = a crate of Rattle's library | as said, in a workspace drawn as blocks |
| Dashed line to such a crate | `outpipe` | `outpipe:<from crate>><crate>` | the crates of `project.outside[].callers` | as said |
| Line from a room of the open crate to another crate's block | `way` | `way:<F>><crate>`, `way:<crate>><F>` | the edges that cross the open crate's wall | only at middle zoom |
| Leader notes at the right margin | `note` | the feature id | the selected function's `insights.features` | (overlay, not counted) |

Counts on the committed examples (drawn = derived, gate Q1):

| | slab | floor | pillar | room | cube | crate | module | process | shaft | pipe | promise | machine | libpipe | ghost | silhouette | miniature |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cat | 1 | 4 | 3 | 3 | 0 | 1 | 1 | 1 | 1 | 2 | 2 | 4 | 5 | 0 | 3 | 3 |
| vec | 1 | 4 | 12 | 9 | 3 | 2 | 2 | 7 | 7 | 7 | 9 | 6 | 10 | 15 | 12 | 12 |
| zlib compress | 1 | 4 | 3 | 3 | 0 | 1 | 1 | 1 | 1 | 2 | 2 | 9 | 9 | 0 | 3 | 3 |
| stress (`ray_tracer/scenes`) | 1 | 4 | 216 | 202 | 14 | 1 | 34 | 126 | 126 | 771 | 126 | 30 | 137 | 295 | 216 | 216 |

Modules, pipes, ghosts, libpipes and miniatures are in the document from middle zoom on, steps at
near zoom only; at far zoom they are absent, and the counts above hold once their level is shown.

## Channels

- **Shape is kind**: prism = process, room = function, drum = library function, box =
  dependency function; inside a room, bar = step, ring = loop, diamond = branch, triangle = an
  end, red tick = a `?` or panic exit, dot = a call, bright door in the wall = it does IO.
- **Line style is status**: solid = `verdict`; dotted = `not-run`; dashed = `assumed`, or not
  known statically (ghosts, ambiguous calls); a broken pillar = `build-failed` or another
  failure.
- **The foundation's machines have the same outline**, from the status fact that the Proof section
  cites for the function: solid = its crate's own verdict build succeeded; long dashes = its crate was built as
  part of this build, with no separate verdict captured; dotted = the build's record doesn't mention its
  crate, or the library's build file lists its module as `unproved`, or no build was captured. The legend says so.
- **Position is level and call order**: floors in the order of the top-down story; rooms in the
  order the processes call them, then the rest; machines in a front row.
- **Color** separates only the four fact kinds (derived, contract, status, author's comment) and
  the selection. Nothing is told by color alone: every colored note also names its kind in text.

## Rooms show their insides, by zoom level

A room's lid is its function's control skeleton. The marks keep their places at every level, so
zooming in adds to the same drawing. The line through them is the belt: steps in source order.

| Mark | Fact | From |
|---|---|---|
| Bar | a step (`let`, call, expression) | far |
| Ring | a loop | far |
| Diamond | an `if`, `match` or `let … else` | far |
| Triangle | an end (a return or the final value) | far |
| Red tick | a `?` or panic exit on a step | far |
| Dashed mark | an `opaque` step | far |
| Bright door in the wall | the function has an `io` clause, or its IO is `unconfined` | far |
| Dashed square | no body read | far |
| Dot | a call | middle |
| Dashed line around steps, with a tick | a loop's circuit, and where it leaves | middle |
| Words beside a mark | a branch's condition, a call, an end's value | near, selected room only |

## A workspace of several crates

Each crate is a zone, as before. In a workspace with more than 40 functions, far zoom draws one block per
crate, with its status as its outline, in place of its rooms, and lines between the blocks that calls join.
Selecting a process lights the blocks and lines that it goes through, across crates. Beside the floor stand the
crates outside the workspace that its functions call, each with its status as its outline: the same facts as the story's
proof line.

From middle zoom on, **one crate is open**: its rooms stand in place of its block, and the others stay blocks. Selecting a
block, a room, a process or a sentence opens the crate that it belongs to, so a process that crosses crates shows its
path through the blocks and opens the crate of the selected step. A project of one crate always shows its rooms.

A pipe of dashes and dots is a call that comes after an ambiguous one in the same function: the earlier call may lead
somewhere the map doesn't show. The story marks the same steps in words.

The level follows the scale `k` against the fit scale (`k_fit`); the toolbar shows it.

| Level | When | Shown |
|---|---|---|
| far | `k / k_fit` < 1.3; Fit gives ×1.0 | floors, prisms, shafts, pillars, machines, promise tiles with their text where it fits, every room's silhouette; no other text in rooms |
| middle | from 1.3; the default is ×1.4 | adds module zones, pipes, ghosts, miniatures, names of rooms, prisms and machines, the selection's glyph strips and leader notes |
| near | `k / k_fit` ≥ 1.9 and a room's side at least 225 px on screen | adds the selected room's full skeleton with its text; the floors above fade |

Text keeps a constant size on screen (step words 11.5 px, names 10.5 to 12, floor and zone names 10),
and lines keep their width.

## Layout

Each floor is as large as what stands on it. Fit scales the drawn building, in the current rotation
and spread, to the pane. The pane's height, or its width, is then at least 70% covered and nothing
is outside (gate R2).

Going to the middle level places the view by a fixed rule (P6): of a grid of places at three scales, the first best
one, where, in this order, the selected room is whole, no room on the selected path (from the process's entry to the
selection, and what the selection calls) is cut by the pane's edge, as few of them as possible are outside or under
the notes, the parts floor's name is in view, and as much of the building as possible is inside.

The strip under the selection counts what its room draws, such as "3 STEPS · 2 ENDS · 1 CALL": the step marks, the
end marks, the call dots and, when there are any, the red ticks of its error exits.

## Labels

One rule places every label, in a fixed order, with no randomness:

0. Floor names stay in the left margin, each with a short tick toward its floor; one that would touch a room, a cube
   or a pillar moves up or down, and is hidden when no place is free (P6).
1. Priority: floor names; the selection; the words inside the selected room (conditions, then
   calls, then the rest) or, at far zoom, the promises; processes; rooms on the selected path;
   machines on it; other rooms; other machines; promises; zones (crates, modules).
2. Each label tries, in order: above its element, a little higher, right, left, below (promise
   tiles and machines start from their own side).
3. A place is refused if it leaves the pane or meets a label already placed, a note, a glyph strip,
   the selection ring, the leader or the marker. A name beside or under its room is refused too if
   it would touch another room. A step's words keep off the other marks while any other place is free.
4. If the whole text fits nowhere it is shortened, with the full text in its title; if that fits
   nowhere either it is hidden, and appears on zooming in or selecting. Nothing overlaps.

While you pan, labels move with the picture; they are placed again when it rests. The selection's
name stands outside its ring. Leaders are one thin line to a trunk at the notes, which have at most
three lines each; a cut note shows its full text and fact ids on hover, and on keyboard focus.

## On a phone

At a width of 700 px or less the page shows one pane at a time; three buttons under the header choose the text, the map
or the diagrams, and a selection made in one holds in the others. The drawings are scaled by 4/3, and no text is under
14 px. The map leaves out the notes at its right margin (the Text pane has the same sentences), so the building has the
whole width. One finger pans, two zoom. "2D only" and "Diagrams" are for wider windows, whose layout is unchanged.
`python -m tests.iso_gates phone` measures all this at 390 px.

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

## The right column

The top-down diagram wraps its rows (edges then run in the gutters between columns, never behind
another node) and scales to its pane; the process map scales to the width.
Both pan by drag. Drag the bar at the column's left edge, or use the arrow keys on it, to change its
width; the width lasts until the page closes and is stored nowhere.

## Pictures

Six pictures are kept in `docs/img/`. All
eighteen (three projects, three levels, two themes) are regenerated by:

```powershell
python -m tests.iso_gates shots out\img
```

`python -m tests.iso_gates shots --keep` rewrites the six. They need a local Chrome and
`websocket-client`.

## Cost

The page embeds its viz file compressed (gzip, then base64) when that is smaller, and unpacks it
with the browser's own `DecompressionStream`. Only elements whose state changed are updated; a
floor that is hidden or off screen catches up when it comes back.

| Headless Chrome, 1600×1000, median | P4 | P5 |
|---|---|---|
| cat / vec / zlib page, bytes | 200,383 / 382,605 / 242,942 | 155,986 / 178,794 / 168,919 |
| Stress page (216 functions), bytes | 10,133,772 | 1,454,853 |
| Stress: load until the map is drawn | 962 ms | 409 ms |
| Stress: pan / zoom step / selection | 48.6 / 70.3 / 148.3 ms | 13.9 / 27.7 / 42.3 ms |

Both columns were measured on the same machine on the same day. In P8a the stress page is 1,492,635 bytes; without Chrome's frame limit its
medians are 22.8 / 21.5 / 24.7 ms at far zoom and 24.7 / 24.4 / 31.4 ms at middle zoom (pan / zoom step / selection).
