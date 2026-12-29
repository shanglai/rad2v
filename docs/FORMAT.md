# The rad2v viz file, format `rad2v/0.6`

A `.rad2v` file is the product of rad2v's **Pack** stage: one compact file with everything a
viewer shows about one Rattle project, of one crate or a workspace of several. Every rendering (the interactive viewer, the self-contained
`index.html`, `STORY.md`) is made from this file alone: no source tree, no evidence folder and no
network are needed to read it. The JSON Schema is [`schema/rad2v-v0.6.schema.json`](../schema/rad2v-v0.6.schema.json) (0.1's to 0.5's are kept beside it).

```
rad2v build <project> --evidence <folder> --out cat.rad2v [--gzip] [--readme <path>] [--llm anthropic,google|vertex [--yes]]
rad2v build --crate <path> --crate <path> --evidence <folder> --out workspace.rad2v
rad2v html  cat.rad2v --out index.html
rad2v story cat.rad2v --out STORY.md [--provider anthropic]
```

## Encoding

- UTF-8 JSON, keys sorted, no spaces (`separators=(",", ":")`), one trailing newline. The same
  input gives the same bytes, on every machine: no timestamps, no absolute paths, no hash-ordered collections.
- `--gzip` wraps the same bytes in gzip with `mtime=0`. Readers detect gzip by its magic bytes `1f 8b`.
- `format` is `"rad2v/0.6"`. A reader refuses a file whose `format` does not start with `rad2v/`,
  and should refuse a major version it does not know.

## What is the same on every machine

- **Guaranteed:** the data. The same project, evidence and rad2v version give the same JSON text, whatever the operating
  system, the Python version (3.11 or later) or `PYTHONHASHSEED`. A plain `.rad2v` and a `STORY.md` are that text or are written
  from it, so their bytes are the same too. So is everything in `index.html` outside its data block.
- **Not guaranteed:** compressed bytes. `index.html` embeds its data as gzip, and `--gzip` writes gzip. Python uses the zlib
  library it was built with, and two zlib builds may compress the same data into different bytes. On one machine, two
  builds give equal bytes.
- **How to compare:** by the data. `index.html` carries the SHA-256 of its uncompressed data in the data block's
  `data-sha256`. It is the hash of the JSON text above without its trailing newline. `python -m tests.examples digest`
  writes each committed example again on your machine, compares the data, and prints that hash.

## Ids

| Id | What it names | Where it lives |
|---|---|---|
| `A1`, `C1`, `M1`, `D1`, `S1`, `F1`, `K1`, `R1`, `X1`, `V1`, `G1`, `Q1` | facts: author's words, contract clauses, marks, definitions, statuses, functions, call facts, rules, control, values and data flow, reading guides, quotes from Rattle's own documents (`toolchain`) | `signals.facts` |
| `F1`, `F2`, … | parts that are functions (the same id as the function's `F` fact) | `signals.functions`, `insights.parts` |
| `SYS`, `crate:<name>` | the system part and each crate part | `insights.parts` |
| `P1`, `P2`, … | processes: one per entry point | `insights.tree.processes` |
| `T1`, `T2`, … | features | `insights.features` |
| `u1`, `u2`, … | units: one rendered sentence or table row | `renderings.units` |
| `F2:s3`, `F2:c1` | a step or call of one function's control skeleton | `signals.control.F2` |

Facts are numbered per prefix in order of first use, and sorted by the prefix order `A C M D S F K R X V G Q`.

## Sections

| Key | Stage | Content |
|---|---|---|
| `format`, `generator` | | format version; rad2v's name and version |
| `project` | Fetch | title, path relative to the workspace, crates in scope; for a workspace of several crates also `labels` (each crate's short name), `uses` (which crates of the workspace each one uses) and `calls` (every call of its own functions, counted by where it leads: `own`, `across`, `below`, `library`, `ambiguous`, `external`) |
| `files` | Fetch | each source file a fact cites, with its SHA-256; a fact's `at` is `[file index, line]` |
| `runs` | Fetch | each compiler run whose captured output gives a status: command and exit code |
| `templates` | | the text of every sentence template the file uses, by template id |
| `signals.facts` | Process | every fact once: `id`, `kind`, `template`, `text` (the template's reading), and, as they apply, `at`, `original` (the source text verbatim), `subject`, `value`, `rule`, `steps`, `proof` (run, captured file, its SHA-256, line), `code` (the compiler's diagnostic, on a failure), `clause_name` (the name a clause is given, which is no claim about code) |
| `signals.functions` | Process | each function part: id, item (the id path, `vec\|impl-Vec-T-push`), name (the source name, `Vec::push`), crate, module (the Rattle module path, empty at the crate root), kind, `at`, status, behavior, panics, io, claim, origin, `made_of` |
| `signals.control` | Process | per function: the control skeleton (`steps` tree with spans, `calls` with guard, role and how the result is used, `ends`, `loops` with exits, `bindings` with origin and uses, `values`, `opaque` steps) and `facts`, the fact id of each call, end, loop, binding and value |
| `insights.parts` | Process | system, crates and functions, each function with its feature ids |
| `insights.features` | Process | `text`, `group` (does, promises, needs, may, status), `how` (code), `basis` (fact ids), `source` of the wording, `status`, and `model_slot` when no template and no author's comment words it |
| `insights.tree` | Process | the top-down tree: processes with their parts in call order, call edges and library leaves; parts no process reaches |
| `insights.findings` | Process | findings for "Where to look": ambiguous calls, author-only features, opaque steps |
| `renderings.units` | Pack | each sentence (`text`) or table row (`cells`) once, with its fact `ids`, the map `steps` and diagram `nodes` it lights up, its wording `source`, the feature it renders (`label`), sentences folded under it (`more`), the definitions it names with how each is worded (`names`: name, definition fact, `template`, `author` or `original`), and where a model's wording may stand in (`slots`) |
| `renderings.documents` | Pack | the story's sections (`topdown`, `parts`, `proof`, `look`, `howto`, `definitions`) as ordered blocks: `h` (heading), `li`, `p`, `code`, `table` (with `cols` and unit ids in `rows`). A `p` with `fold` is shown closed, under that title; `fold` … `end` wrap blocks that are shown closed under the title in `text`, and may nest |
| `prose_checks` | | the claim-label check: one row per sentence of model wording (see below); empty without model wording |
| `model` | optional | model wording by provider (see below) |

A reader must ignore keys it does not know inside objects; the schema allows them so later
minor versions can add fields.

## The `model` section

`model.<provider>` holds `provider`, `model`, `asked` (how many features were model slots),
`usage`, `usd`, `cached`, `failures` (each failed attempt before the answer: `attempt`, `error`;
replayed from the cache, so a rerun writes the same bytes), `failed` (true when every attempt
failed: then every feature is `missing`), and `features.<T-id>` with `verdict` (`accepted`, `rejected` or
`missing`), `text` (without citations) and the `ids` it cited. A feature is accepted only when
every sentence cites ids that exist and passes the contradiction lint (`rad2v/lint.py`).

The section is droppable: delete it and the file is still valid and fully deterministic. A
rendering with `--provider` shows accepted texts labelled "model-worded", and the original text
for each rejected or missing one. A model never decides a status: statuses live in
`signals.facts` and do not change with or without this section.

## The `prose_checks` section

One row per sentence of each accepted wording in `model`:

- `provider`, `feature`, `sentence` (with its citations), `ids`: which sentence, and the facts it cites;
- `claims`: what a labelling model read in it, each with `label` (from a closed set of fifteen), `subject`, and the
  `verdict` and `why` that **code** gave after comparing the label with the facts;
- `verdict`: the worst of its claims: `supported`, `not-established` or `contradicted`;
- `labelled_by`: the labelling model, of another provider than the writer when two keys were present.

The check is on trial (P7): no verdict replaces a word. A contradicted sentence keeps its text, and renderings mark it
"read as contradicted by the claim check, which is on trial" and count it; one that is not established is marked "not
established by the facts it cites". Only the citation check and the word lint make a feature `rejected`. The last
citation of a feature's wording covers all its sentences, of which there are at most three. No row is a
proof status and none changes one.

## Diagnostic codes

A status fact of a failed build has `code`, such as `prover::Error::Unanswered`: the variant of the compiler's own error
type whose text the captured line matches. The patterns are generated from the compiler's source
(`python -m rad2v catalog`, `rad2v/diagnostics.json`), none is written by hand. `unclassified` means that no single
pattern fits; the fact then still quotes the compiler's line. The build's exit status, not the code, decides the status.

## What a second viewer needs

Read `renderings.documents` in order and print each block's unit text; resolve `ids` in
`signals.facts`; to draw the process map, walk `signals.control.<F>.steps` from the steps with no
`parent`; to draw the top-down diagram, use `insights.tree`. Nothing else is required.

## What the isometric map reads

The viewer's isometric map (`docs/ISO-MAP.md`) adds no field: its layout is computed in the page
from `signals.functions` (crate, module, status), `signals.control`, `insights.tree` (processes,
their parts, edges and leaves, unreached parts), `insights.features` and `insights.findings`, in a
fixed order with no randomness.

## Changes

### 0.6, as rad2v 0.7.0 writes it (P8c)

Additions that a reader may ignore, so the format's number stays:

- `signals.control.<F>.ends[]`: `earlier`, the ids of the ends that could have come before this one and that its guard doesn't
  rule out; `passed`, `{at, over}` or null: the branches in `over` that must not have been taken, said after the first `at` entries
  of the guard. The fact of such an end has those ends' facts as its `basis`.
- `signals.facts[].proof.redacted`: `true` when the evidence folder's `REDACTED.txt` lists the file, so its SHA-256 is that of a
  copy with account details replaced, not of the file that the build wrote.
- Fact template `comment.member`: an author's comment on a field of a struct or a variant of an enum.
- Call facts: `value` `by macro`, for a printing macro of Rattle's library followed to the library function that it starts.

### 0.6 (P8b)

- `lang`: new, optional, on a `code` block. The language of a quoted block that is not AnTT; `markdown` for a section of a
  README quoted whole. A renderer shows the block's text as it is and must not format it.
- `project.evidence` may hold runs of several evidence folders. The paths of the first folder are as before; those of a
  later one start with that folder's name and a colon.
- No value was added to a fact's status. The order in which statuses are tried changed: see `rad2v/status_rule.py`.

### 0.5 (P8a)

- `project.outside`: new. Each crate outside the project that its functions call: `crate`, `name`, `origin`, `status` (its
  status fact), `functions` (those called there) and `callers` (the project's functions that call them).
- `insights.tree.processes[].edges[].after`: new, optional. The fact of the first ambiguous call before this one in the same
  function: that earlier call may lead somewhere the tree doesn't show.
- Call facts: `value` `by type` now also covers a receiver whose type rad2v reads from a parameter, a `let`, a field, a cast or
  a known function's result, and a method that Rattle's library writes by macro. The fact cites the file and line of the
  function that the macro's text defines.
- `index.html`: `data-sha256` on the data block.

### 0.4 (P7)

- `project.labels`, `project.uses`, `project.calls`: new, for a workspace of several crates.
- `renderings.documents.*`: new blocks `fold` (with `text`) and `end`.
- `renderings.units.*`: new, optional `more`, `names` and `slots`.
- `insights.tree.processes[].leaves[].status`: the status fact of a library or dependency function.
- `signals.facts[].clause_name`: new, on clause facts that have a name. Status values `library-built`, `library-verdict`,
  `library-failed`, `library-unproved`, `library-no-record` and `library-no-build` say what the evidence holds of Rattle's own library.
- `prose_checks`: a `contradicted` row no longer makes a feature `rejected`.

### 0.3 (P6)

- `prose_checks` has rows (0.2 kept it empty).
- `signals.facts[].code`: new, on the status facts of a failed build.
- Fact kind `toolchain`, prefix `Q`: sentences quoted verbatim from Rattle's own documents, with file and line.
- `renderings.documents.*[].fold`: new, optional. The `proof` document has a new structure: four short blocks per crate,
  one table row per function, and the evidence once, folded.
- `insights.tree.processes[].leaves[].name` is the library function's source name (`Vec::zeroed`).

### 0.2 (P4)

- `signals.functions[].name` is now the function's source name (`Vec::push`,
  `desk::armillary::build`; `<Vec as Clone>::clone` or the id path when two functions of one crate
  would share a name). The item id stays in `item` and in every fact. Prose uses source names.
- `signals.functions[].module`: new, required.
- `model.<provider>.failures` and `model.<provider>.failed`: new, optional.
- The ambiguous-call fact's text says "all in the fact's `options`" (0.1 pointed to the retired
  `story.json`).
- `prose_checks` stays empty (the check is P6).

### 0.1 (P3)

First version.
