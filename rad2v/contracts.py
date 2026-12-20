"""What a function's clauses and marks promise, read off their text."""

import re

IO_KINDS = ("requires io", "always io", "ensures io")


def squeeze(text):
    return re.sub(r"\s+", " ", text).strip()


def trivial(text):
    return squeeze(text) in ("⊤", "tt", "Unit", "Unit {0}", "Lift ⊤")


def is_functional(clauses):
    """Whether any clause states a result: the part of a contract beyond safety."""
    for it in clauses:
        if it["kind"] in ("ensures", "ensures io", "ensures*") and not trivial(it["text"]):
            return True
        if it["kind"] in ("spec", "spec rows") and not names_limit(it["text"]):
            last = re.search(r"λ[^λ]*\.\s*([^λ]*)\Z", it["text"], re.S)
            if not (last and trivial(last.group(1).rstrip(") \n"))):
                return True
    return False


def names_limit(text):
    return "this-clauses" in text or re.search(r"\brequires run ensures\s*\Z", text) is not None


def effective_mark(own, clauses, crate_marks, is_unconfined):
    """What the function promises of panics, ending and IO, and what said so."""
    panics, ends, source = "may", "may", "none"
    if "total" in crate_marks:
        panics, ends, source = "never", "always", "crate"
    elif "never_panics" in crate_marks:
        panics, source = "never", "crate"
    if "partial" in own:
        # It cancels only `#![total]`.
        ends, source = "may", "own"
        panics = "never" if "never_panics" in crate_marks else "may"
    if "never_panics" in own:
        panics, ends, source = "never", "may", "own"
    if "total" in own:
        panics, ends, source = "never", "always", "own"
    for it in clauses:
        text = squeeze(it["text"])
        if it["kind"] == "total_if":
            ends = {"⊤": "always", "⊥": "may"}.get(text, "conditional")
            source = "clause"
        elif it["kind"] == "panics_only_if":
            panics = {"⊥": "never", "⊤": "may"}.get(text, "conditional")
            source = "clause"
    for it in clauses:
        if it["kind"] == "spec" and "this-clauses" not in it["text"]:
            # A spec is the whole contract, and replaces the crate's mark.
            words = set(re.findall(r"[\w-]+", it["text"]))
            ends = "conditional" if "total_if" in words else "always" if "total" in words else "may"
            bans = "no_effects" in words or re.search(r"panics_only_if\s+⊥", it["text"])
            panics, source = "never" if bans else "may", "spec"
    io = "unconfined" if is_unconfined else "confined"
    return {"panics": panics, "ends": ends, "io": io, "source": source}
