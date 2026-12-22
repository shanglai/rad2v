"""What Rattle's authors say of the tool itself, quoted from the clone that the project builds with.

A proof is only as good as the checker, the compiler and the machine model under it. rad2v has no
opinion on those: it quotes the authors, at most six sentences, each a `toolchain` fact with its file
and line. `QUOTES` holds which sentences; a build looks each one up in the clone's own text and
leaves it out when that text doesn't have it, so a quote on screen is always there, byte for byte.
"""

# Chosen for a reader who has just read "proved": what could still make that wrong, or not enough.
QUOTES = (
    ("README.md", "Rattle is not security audited, so it should not be used for deployment or verification of untrusted or malicious code."),
    ("README.md", "AnTT and Rattle both have known holes, and there may be more."),
    ("README.md", "Our proofs end at a model of x86 and Linux, whose match with the real ones is tested, not proved."),
    ("rattle/docs/THREAT_MODEL.md", "Its kernel and elaborator are new, and no person has read the kernel line by line."),
    ("rattle/docs/THREAT_MODEL.md", "Proofs are about MIR, so a bug in lowering source to MIR or in reading a contract means that we verify the wrong program or statement."),
    ("rattle/docs/THREAT_MODEL.md", "A verified program can still abort by running out of a resource, such as stack, heap or threads, and the backend's theorem allows a stack overflow at any call."),
)


def quotes(workspace):
    """[(path as the workspace writes it, path in Rattle's repository, line, text)] for each quote that the clone's files hold."""
    found, texts = [], {}
    for file, text in QUOTES:
        path = workspace.rattle("../" + file)
        if path not in texts:
            try:
                texts[path] = workspace.read(path)
            except (OSError, TypeError, ValueError):
                texts[path] = ""  # No clone: nothing to quote.
        at = texts[path].find(text)
        if at >= 0:
            found.append((path, file, texts[path].count("\n", 0, at) + 1, text))
    return found
