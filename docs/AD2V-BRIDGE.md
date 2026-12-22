# The ad2v bridge (P4 spike)

Question: can ad2v's viewer be the interactive visualizer that loads rad2v's output, so the
breadboard map, workflow replay and MCP come from ad2v, with rad2v's story, features and process
maps added there? This page reports what was built in the two-hour time box, how Rattle's facts
map onto ad2v's model **without changing ad2v**, what ad2v would need, and a recommendation.

ad2v is the owner's own project (trusted code). It was used as released: `pip install ad2v==0.7.0`
in a throwaway virtualenv; nothing in ad2v was modified. Docs read: `docs/plugins.md`,
`docs/spec/ad2v-format-v0.7.md` (§3, §6, §7, §12), `docs/spec/glyph-grammar-v0.2.md`,
`schema/ad2v-v0.7.sql`, and `ad2v.api`.

## What was built

`rad2v/ad2v_plugin.py`: an extractor plug-in named `rattle` (api 1.0), registered under the entry
point group `ad2v.extractors` and installed with the optional extra `rad2v[ad2v]`. rad2v itself
still has no dependency: only this module imports `ad2v.api`.

ad2v's plug-in contract lets an extractor read only the files it is given (`file_patterns`), with
no subprocess and no writes, so the plug-in cannot run `rad2v build` (which reads Rattle's library
outside the folder). It reads a `<project>.rad2v` that `rad2v build` wrote into the folder:

```
python -m rad2v build fixtures/standalone/cat --evidence ../rattle-evidence/p1-2026-12-21/evidence/standalone-cat --out fixtures/standalone/cat/cat.rad2v
pip install -e .[ad2v]          # in a virtualenv
ad2v extract --repo fixtures/standalone/cat --out cat.ad2v --extractor rattle
ad2v view cat.ad2v
```

(The `.rad2v` and `.ad2v` written inside `fixtures/` are git-ignored. The two results are committed
as `examples/ad2v/cat.ad2v`, 462,848 bytes, and `examples/ad2v/vec.ad2v`, 516,096 bytes, both
under 1 MB.)

It emits, from the viz file alone: a `module` node per source file; a `function` node per function
(qualified name `rattle:<project>:<crate>:<item id>`, source name as the label); `calls` edges for
every call whose target is a project function; a `loop` node (ring) per loop step; and one `cli_command` port per process, on its entry function,
with the entry's calls as workflow events in source order (each with the loops that
enclose it), so ad2v traces one static workflow per process.

**Changed in P5** (plug-in 0.2.0, owner decision): branches are no longer emitted. P4 mapped each
`if` / `match` to `fan_out`, which in ad2v means parallel calls and sets a risk flag, so the picture
said something no fact backs. They return when ad2v has a branch kind.

## Gates

| Gate | Result | Numbers |
|---|---|---|
| B1 | **Pass** | `ad2v extract --extractor rattle` on `fixtures/standalone/cat`: 10 nodes, 12 edges, 1 workflow; on `vec`: 30 nodes, 40 edges, 7 workflows (1 system, 1 container, 4 components, 2 modules, 12 functions, 3 loops, 7 cli_commands), rerun in P5 (P4, with branches: 12 / 14 and 32 / 42). `ad2v validate`: both "conforms to ad2v format 0.7". Conformance kit (`ad2v extractor check rattle --fixture …`): **8 / 8 checks pass** on each (api handshake, runs clean, determinism incl. CRLF+BOM copy, id stability 10 / 30 ids, 0 lost, schema, file access 0 violations, side effects none, declared kinds). |
| B2 | **Pass** (pictures retaken in P6 from the current files) | `ad2v view` served each file on 127.0.0.1; headless Chrome screenshots: `docs/img/ad2v-cat.png` (crate `cat`, `src`, `main.rt`, rooms `main`, `copy`, `write_all`, call arcs), `docs/img/ad2v-vec.png` (crates `app` and `vec` with aggregated call arcs at system zoom). |
| B3 | **Pass** | "Replay a workflow… → main main", detail slider at its finest level, ⏭ four times: cat replays **4/4** steps (port, `main`, `main → copy`, `copy → write_all`; `docs/img/ad2v-cat-replay.png`); vec replays **8** steps (`main`, `Node::new`, `Vec::new`, …; `docs/img/ad2v-vec-replay.png`, at step 4/8). |
| B4 | **Pass** | The table below covers every fact kind and status of the viz file. |
| B5 | **Pass** | Two lists below. |

## How Rattle's facts map onto ad2v's model (without changing ad2v)

| rad2v fact | ad2v | Verdict | What is lost, or why |
|---|---|---|---|
| Project (system) | `system` node | lossless | |
| Crate | `container` / `component` from ad2v's layout | lossy | ad2v infers containers from paths (or `ad2v.yaml`): vec's two crates became one container `vec` with components `app` and `vec`; a crate is not a first-class kind |
| Source file / module | `module` node | lossless | the Rattle module path (`desk::armillary`) is kept in `attrs.module` only |
| Function | `function` node | lossless as identity | item id in `attrs.rad2v_item`, source name as the label |
| Resolved call between project functions | `calls` edge | lossy | the guard (`when count == 0 is false`), the role (`?`, scrutinee, bound to `x`) and the call site's line are not edges' attributes |
| Call to a library or dependency function (`io::read`) | none | impossible as a node | ad2v's closed kinds have no "library function"; `external_service` would claim a network service. Not emitted |
| Ambiguous call (61 candidates) | `UnresolvedRef` → node status `needs_review` | lossy (not built) | the candidate list is lost; `needs_review` would be right in spirit |
| Process (entry point `main`, `pub fn`) | `cli_command` port + static workflow | lossy | a `pub fn` is not a CLI command; the kind is borrowed so ad2v traces a workflow |
| Loop step | `loop` node (ring) | lossy | its exits (condition, `return`, `?`) are lost |
| `if` / `match` | none (since P5) | impossible | no branch kind exists; `fan_out`, used in P4, means parallel calls and sets a risk flag |
| `let … else`, `?` exits, ends, `break` / `continue`, values, bindings, data flow | none | impossible | no node or edge kinds for control steps, ends or values |
| Contract clause (requires / ensures / io) | spec side (`requirement` + `annotated_as` from the function) | lossy (not built) | spec nodes come from spec roots (Markdown, OpenAPI, Gherkin) that ad2v's core reads; an extractor may emit IR spec kinds, but whether pairing accepts extractor-made spec nodes was not tested in the time box. The clause's logic and its definitions would be text only |
| Function with no contract | status `none` | lossless in meaning | "no spec coverage applies" is exactly ad2v's `none` |
| Status `verdict` (crate verdict build succeeded) | `verified` | **impossible** | `verified` requires a linked test with `outcome = passed` in JUnit results (format §6.2). A proof is not a test run; writing a JUnit file that says a test passed would be a fabricated record, so it was not done. The best honest status is `implemented` (paired, no passing test), which under-reports a proof |
| `not-run` | `implemented` or `none` | lossy | indistinguishable from "proved" once both are `implemented` |
| `assumed` (axioms) | none | impossible | no status means "holds only under assumptions"; `needs_review` means an ambiguous pairing |
| `build-failed`, `unanswered-goal`, `tactic-failed` | none | impossible | `drift` is a structural spec/code mismatch; a failed proof has no place |
| Proof evidence (run, `bep.json`, SHA-256, line) | none | impossible | ad2v keeps test results, not proof runs |
| Marks (`#[never_panics]`, `#[total]`), behavior, IO | `attrs.rad2v_*` | lossy | stored, not drawn: the glyph grammar has no modifier for them |
| Features (does, promises, needs, may, status) | `attrs.rad2v_features` (text) | lossy | their fact ids, groups as structure and the links to units are lost |
| The story (units, documents), author's words, definitions | none | impossible without a new table | ad2v has `summaries` and `narrations` keyed by node and workflow span, written by its own LLM layer; a deterministic, cited story has no table |
| Model wording | none | impossible | same |

## B5 (a): what ad2v would need to show rad2v's story, feature tables and text-to-map linking

| # | What | Where in ad2v | Rough size |
|---|---|---|---|
| 1 | A **proof-status dimension** separate from link statuses (`verdict`, `assumed`, `not-run`, `build-failed`, …), with its evidence, as P10 did for infra (`infra_status`) | format spec §6 + new table `proof_status`; `materialize.py`; viewer status tokens | M (2–3 days) |
| 2 | A **document table** for deterministic, cited prose: units with fact ids and the node ids they light | format spec §5.4 (beside `narrations`), `schema/ad2v-v0.7.sql`, `store.py`; the plug-in API would need a way to return documents (today `ExtractOutput` has no slot for them) | M |
| 3 | A **story pane** in the viewer: documents as tabs, units as rows, fact chips | `viewer/` (TypeScript), the timeline/side panel | M–L (3–5 days) |
| 4 | **Text ↔ map linking**: unit → node ids highlight; node → units scroll | viewer selection model; needs #2 | S–M |
| 5 | **Feature tables** per selected node, from structured attrs (group, text, basis ids) | viewer side panel; an attrs convention in the format spec | S |
| 6 | A **process-map view** (a function's control skeleton as a 2D flow) | new viewer view; skeleton storage (per-function JSON in attrs or a table) | L (1 week) |
| 7 | Node kinds for **library functions** and **branches** (not `fan_out`) | format spec §3.2 (closed enum, so a minor version), glyph grammar | S each, but a format change |
| 8 | Plug-in API slot for **unresolved references with candidates** (ambiguous calls) | `ad2v.api` (`graph.unresolved` exists; candidates as attrs) | S |

## B5 (b): what ad2v's viewer would need to look like Part A

| # | What | Where | Rough size |
|---|---|---|---|
| 1 | **Stacked floors by level** (promises, processes, parts) instead of nested containment, as a layout mode | `layout.py` (`nestgrid-v1` is containment only), format §12.1, viewer camera | L |
| 2 | **Foundation**: basement machines and proof pillars under the slab | viewer scene; needs (a)1 and (a)7 | M |
| 3 | **Shafts** (vertical, per process) and pipes routed between floors | viewer edge routing (today arcs on one plane) | M |
| 4 | **Leader notes** to margin annotations for the selection's features | viewer overlay; needs (a)5 | S–M |
| 5 | **Quarter-turn rotation** of the orthographic camera | viewer camera (format §12.2: "no rotation") | S |
| 6 | **Blueprint theme** (navy ground, cyan linework, glow, faint grid, axis marks) | `schema/themes/*.json` + viewer materials | S |
| 7 | Focus **reticle** with glyph strips, a moving marker during replay | viewer overlay | S |
| 8 | **Exploded floors** and isolating one floor | viewer scene graph | S |

## Recommendation

**Two viewers for now; rad2v's own single-file viewer is the main one.**

- The north star is that every status on screen comes from a fact. ad2v cannot show a proof status
  at all without a format change ((a)1): its `verified` means "a linked test passed", and the
  honest mapping of `verdict` is `implemented`, which under-reports what Rattle proved. Showing
  rad2v's output in ad2v today would make statuses less traceable, which the decision test forbids.
- rad2v's viewer already holds the story, the fact chips, the process maps and the isometric map,
  in one offline file. ad2v adds replay, epochs, diff and MCP, which rad2v does not need yet.
- Keep the `rattle` plug-in as the bridge: it is small (one module), passes ad2v's conformance kit,
  and gives ad2v users the map and replay of a Rattle project now. Revisit "one viewer" once ad2v
  has (a)1 to (a)4; the format work there is ad2v's decision, not rad2v's.
