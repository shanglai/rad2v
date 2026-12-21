"""The contradiction lint: a model's sentence is rejected when it asserts what the facts rule out.

It is deterministic and narrow. Each rule looks for wording of one claim, and checks that claim
against the facts of the sentence's subjects: the functions whose facts the sentence cites, or, for
a sentence that cites only definitions, the functions whose clauses use them, or else the story's
entry points. A rejected sentence is replaced by the template text of the facts it cites.

| Rule | Wording it looks for | Rejected when |
|---|---|---|
| L1 | ending: "terminates", "always completes", "will finish", "guaranteed to return" | a subject's behavior is not `total` |
| L2 | no panic or failure: "never panics", "cannot fail", "always succeeds", "will not crash" | a subject's `panics` is not `never` |
| L3 | proof: "proved", "proven", "verified", "formally checked" (not "proved by hand") | a subject's status is not `verdict` |
| L4 | IO: "I/O", "standard input", "stdout", "reads from", "writes to", "system call" (not "IO as confined", "clauses about IO") | a subject has no clause about IO and is not unconfined |
| L5 | "file" (not "file descriptor", "file 0", "the file `path`", "source file") | the project names no file (no `open`, `File` or path), and the cited facts' original text doesn't use the word |

A phrase under a negation ("does not terminate", "not proved", "does no IO") is not a claim
and is left alone, nor is text in a code span, which quotes the facts. What it cannot catch is listed in `docs/HOW-RAD2V-WORKS.md`: a misreading of
a definition's meaning, mistaken numbers or roles, claims in words outside these lists, and a
sentence that cites the right ids for content they don't hold.
"""

import re

_NEGATION = re.compile(r"\b(?:not|never|no|n't|cannot|can't|without|nor|neither|may\s+not|might\s+not|isn't|aren't|doesn't|don't)\b[\w\s,'-]{0,24}$", re.I)

RULES = {
    "L1": ("ending", re.compile(
        r"\b(?:terminat(?:es|e|ing|ion)|halts?\b|always\s+(?:completes?|finish(?:es)?|returns?|ends?|exits?|stops?)"
        r"|completes?\s+(?:its|the)\s+(?:execution|run|work)|runs?\s+to\s+completion"
        r"|will\s+(?:always\s+)?(?:complete|finish|end|return|halt|terminate|exit)"
        r"|guaranteed\s+to\s+(?:end|finish|complete|return|terminate|exit)|eventually\s+(?:ends?|finishes|returns|stops|exits))", re.I)),
    "L2": ("no panic or failure", re.compile(
        r"\b(?:never\s+panics?|cannot\s+(?:panic|fail|crash)|can't\s+(?:panic|fail|crash)|always\s+succeeds?"
        r"|will\s+not\s+(?:panic|fail|crash)|won't\s+(?:panic|fail|crash)|panic[- ]free|free\s+of\s+panics|no\s+panics?)\b", re.I)),
    # "proved by hand" names the clause kind `requires*`/`ensures*`, whose proof the author writes.
    "L3": ("proof", re.compile(r"\b(?:proved|proven|verified|formally\s+checked|certified|guaranteed\s+by\s+(?:a\s+)?proof)\b(?!\s+by\s+hand)", re.I)),
    "L4": ("IO", re.compile(
        # "clauses about IO", "a clause on IO": about the contract, not a claim that IO happens.
        r"(?<!about )(?<!on )(?:\bI/O\b|\bIO\b|\binput/output\b|\bstandard\s+(?:input|output|streams?)\b|\bstd(?:in|out|err)\b"
        r"|\breads?\s+from\b|\bwrites?\s+to\b|\bsystem\s+calls?\b|\bsyscalls?\b)"
        # "its IO as confined", "IO is confined": a reading of the axis, not a claim that IO happens.
        r"(?!\s+(?:as|is)\s+(?:confined|unconfined))", re.I)),
    # Not "file descriptor", "file 0", nor a named source file: "the file `specs/Lib.antt`", "source file".
    "L5": ("file", re.compile(r"(?<!source )(?<!spec )(?<!AnTT )(?<!Rattle )\bfiles?\b(?!\s+(?:descriptor|number|\d|`))", re.I)),
}
# Rules whose words, under a negation, state the opposite: "does not terminate" claims nothing bad,
# "does no IO" claims no IO, and "not a file operation" names no file.
NEGATABLE = ("L1", "L2", "L3", "L4", "L5")


def claims(sentence):
    """[(rule, matched text)] for each rule's wording in the sentence, negated phrases left out."""
    # Code spans quote the facts' own text (`ensures io`, `specs.Copying`); they are not wording.
    sentence = re.sub(r"`[^`]*`", lambda m: "`" + "x" * (len(m.group(0)) - 2) + "`", sentence)
    # So do rule references, "(rule io.confined)".
    sentence = re.sub(r"\(rule [^)]*\)", lambda m: "(" + "x" * (len(m.group(0)) - 2) + ")", sentence)
    found = []
    for rule, (_, pattern) in RULES.items():
        for match in pattern.finditer(sentence):
            before = sentence[:match.start()]
            if rule in NEGATABLE and _NEGATION.search(before[-40:]):
                continue
            # "never panics" is itself a negation, as is "cannot fail": both are kept as claims.
            found.append((rule, match.group(0)))
            break
    return found


def check(sentence, subjects, project, originals=()):
    """The rules that reject the sentence, as [(rule, matched text, why)].

    `subjects`: [{"name", "behavior", "panics", "status", "has_io_clause", "io"}] for the functions
    the sentence is about. `project`: {"names_files": bool}. `originals`: the original texts of the
    facts it cites; Rattle's own clauses call a descriptor `file`, and a reading may use their word.
    """
    rejected = []
    for rule, text in claims(sentence):
        if rule == "L1":
            bad = [it["name"] for it in subjects if it["behavior"] != "total"]
            why = f"behavior of {', '.join(bad)} is not `total`"
        elif rule == "L2":
            bad = [it["name"] for it in subjects if it["panics"] != "never"]
            why = f"{', '.join(bad)} may panic"
        elif rule == "L3":
            bad = [it["name"] for it in subjects if it["status"] != "verdict"]
            why = f"status of {', '.join(bad)} is not `verdict`"
        elif rule == "L4":
            bad = [it["name"] for it in subjects if not it["has_io_clause"] and it["io"] != "unconfined"]
            why = f"{', '.join(bad)} has no clause about IO"
        else:
            literal = any(re.search(r"\bfiles?\b", it or "") for it in originals)
            bad = [] if project.get("names_files") or literal else ["project"]
            why = "the facts name only standard input and output, no file"
        if bad:
            rejected.append((rule, text, why))
    return rejected


FILE_WORDS = re.compile(r"\bopen(?:at)?\b|\bFile\b|\bpath\b|\bfs::")


def names_files(texts):
    """Whether any of the project's texts (sources, clauses, definitions) names a file."""
    return any(FILE_WORDS.search(text or "") for text in texts)
