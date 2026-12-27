"""Optional wording by a language model, bring your own key. It never decides a status.

A model gets facts with short ids and is asked to word them, one id cited per sentence. The check of
its answer is deterministic: does every sentence cite an id, and does every cited id exist?

Keys come from environment variables only: `ANTHROPIC_API_KEY`, `GOOGLE_API_KEY`. Answers are cached
by the SHA-256 of (model id + prompt), so a rerun with the same facts costs nothing and gives the same
text. Only the standard library is used, so rad2v still installs with no packages.

Each provider has two tiers, and the task picks one; a user never types a model name (owner, P6):
- `fast`: labelling a sentence with a closed set of claims (`rad2v.claims`);
- `standard`: wording a clause that no template and no author's comment words (`rad2v.wording`).
`TIERS` holds the only model ids rad2v may name, with their prices, sources and dates.

Google's models are reached by one of two providers, chosen by name, never guessed:
- `google`: the Gemini API (`generativelanguage.googleapis.com`), a Gemini API key; no location.
- `vertex`: Vertex AI at location `global` only (`VERTEX_LOCATION`, if set, must be `global`). With
  `VERTEX_PROJECT` set it calls the project's global endpoint (the key goes in `x-goog-api-key`);
  without it, the projectless express-mode endpoint. Any other location is refused.
No sampling parameter is sent. Google's current models ignore `temperature`, `topP` and `topK`
(generateContent reference), and Claude Haiku 5.5's page says to omit them. So temperature 0 cannot be
asked for, and repeatability comes from the cache. Thinking is `LOW` for `gemini-3.8-flash` (the lowest level it
accepts) and `MEDIUM` for the fast Google model, which at `LOW` answered "no fact says it" for whole
batches of P6's recheck; effort is `low` for Anthropic; thinking tokens are billed as output.

A call that fails with HTTP 429, 500, 502, 503 or 504, or times out, is tried again, at most
`RETRIES` more times, waiting `BACKOFF` seconds (60 s in all at most). Every attempt is counted
against the budget at its upper estimate until an answer gives its real usage, and every failure is
recorded with the answer (`failures`), so a rerun from the cache reports the same.

The ledger (`Client.ledger`) shows two sums side by side: `actual`, the cost of the usage the provider
reported (nothing for an attempt that failed, since it reported none), and `worst case`, which also
counts each failed attempt at its upper estimate. The budget is enforced on the worst case.
"""

import hashlib
import json
import os
import re
import socket
import sys
import threading
import time
import urllib.error
import urllib.request

GEMINI = "gemini-3.8-flash"
GEMINI_FAST = "gemini-3.5-flash-lite"
HAIKU = "claude-haiku-5-5"
# USD per million tokens. Sources:
# Anthropic (read 2026-12-22): https://platform.claude.com/docs/en/models/haiku-5-5/overview, Claude
#   Haiku 5.5: input 0.10, output 0.50, 5-minute cache write 0.125, cache read 0.01, for prompts of up
#   to 100,000 tokens. Longer prompts cost more, and rad2v refuses to send one (`max_input`).
# Google (read 2026-12-22): https://aistudio.google.com/docs/pricing, Standard paid tier.
#   gemini-3.5-flash-lite: input 0.30, output (including thinking tokens) 2.50, context cache 0.03.
#   gemini-3.8-flash: input 0.75, output (including thinking tokens) 3.75, context cache 0.075, "through
#   December 31, 2026" (introductory); then 1.50 / 7.50 / 0.15 "starting January 1, 2027".
# Vertex AI (read 2026-12-21, for gemini-3.8-flash only): https://cloud.google.com/vertex-ai/generative-ai/pricing,
#   Standard, Global: the same rates and dates. Its Flash-Lite rate was not checked; the Gemini API's is used.
INTRODUCTORY_UNTIL = "2026-12-31"
GEMINI_PRICES = {
    "intro": {"input": 0.75, "output": 3.75, "cache_write": 0.75, "cache_read": 0.075},
    "standard": {"input": 1.50, "output": 7.50, "cache_write": 1.50, "cache_read": 0.15},
}
_HAIKU = {"model": HAIKU, "input": 0.10, "output": 0.50, "cache_write": 0.125, "cache_read": 0.01, "max_input": 100_000}
_LITE = {"model": GEMINI_FAST, "input": 0.30, "output": 2.50, "cache_write": 0.30, "cache_read": 0.03, "thinking": "MEDIUM"}
_FLASH = {"model": GEMINI, **GEMINI_PRICES["intro"]}
TIERS = {
    "anthropic": {"fast": _HAIKU, "standard": _HAIKU},
    "google": {"fast": _LITE, "standard": _FLASH},
    "vertex": {"fast": _LITE, "standard": _FLASH},
}
KEYS = {"anthropic": "ANTHROPIC_API_KEY", "google": "GOOGLE_API_KEY", "vertex": "GOOGLE_API_KEY"}
# Two providers of one family count as one: a sentence is checked by another family than its writer's.
FAMILY = {"anthropic": "anthropic", "google": "google", "vertex": "google"}
PROVIDERS = {name: {"key": KEYS[name], **tiers["standard"]} for name, tiers in TIERS.items()}
MODELS = tuple(sorted({tier["model"] for tiers in TIERS.values() for tier in tiers.values()}))
VERTEX_LOCATION = "global"
THINKING_LEVEL = "LOW"
EFFORT = "low"
MAX_OUTPUT = 1024
RETRIES = 3
BACKOFF = (4, 12, 30)
RETRY_CODES = (429, 500, 502, 503, 504)
# `[C1]`, or a list such as `[C3, C4]`.
CITATION = re.compile(r"\[([A-Za-z]+\d+(?:\s*[,;]\s*[A-Za-z]+\d+)*)\]")


class Spent(Exception):
    """A call would go over its budget."""


class CallFailed(RuntimeError):
    """An HTTP error or a timeout; `retry` says whether trying again may help."""

    def __init__(self, message, retry):
        super().__init__(message)
        self.retry = retry


def prices(provider, today=None, tier="standard"):
    """The tier's model and USD per million tokens; 3.8 Flash's introductory rates end on 2026-12-31."""
    about = {"key": KEYS[provider], **TIERS[provider][tier]}
    if about["model"] == GEMINI:
        day = today or time.strftime("%Y-%m-%d", time.gmtime())
        about.update(GEMINI_PRICES["intro" if day <= INTRODUCTORY_UNTIL else "standard"])
    return about


def vertex_location():
    location = os.environ.get("VERTEX_LOCATION", VERTEX_LOCATION)
    if location != VERTEX_LOCATION:
        raise ValueError(f"vertex: location {location!r} is refused; rad2v calls Gemini on Vertex AI at location "
                         f"{VERTEX_LOCATION!r} only (unset VERTEX_LOCATION or set it to {VERTEX_LOCATION!r})")
    return location


def _post(url, body, headers, timeout=120):
    request = urllib.request.Request(
        url, data=json.dumps(body).encode("utf-8"), method="POST",
        headers={"content-type": "application/json", **headers},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", "replace")[:300]
        raise CallFailed(f"HTTP {error.code}: {detail}", error.code in RETRY_CODES) from None
    except (TimeoutError, socket.timeout) as error:
        raise CallFailed(f"timeout after {timeout} s ({type(error).__name__})", True) from None
    except urllib.error.URLError as error:
        timed_out = isinstance(error.reason, (TimeoutError, socket.timeout))
        raise CallFailed(f"{'timeout' if timed_out else 'network error'}: {error.reason}", timed_out) from None


SENT = "the project's contracts, definitions, the authors' comments on them, names, and source excerpts"
_told = set()


def disclose(rows, budget, yes=False, ask=input, out=None):
    """Say, before the first call, what would leave the machine, to whom and for about how much; then pause.

    `rows`: [{"provider", "model", "for", "usd"}]. Without `yes` it waits for Enter; anything else, an end of input
    (no terminal) or Ctrl+C stops with nothing sent. Returns whether to go on.
    """
    out = out or sys.stderr
    print("rad2v: --llm sends data to a model provider, unless an answer is already in the cache.", file=out)
    for row in rows:
        print(f"  to {row['provider']}, model {row['model']}, for {row['for']}: about {row['usd']:.4f} USD", file=out)
    print(f"  What is sent: {SENT}.", file=out)
    print(f"  At most {budget:.2f} USD per provider and step (--budget). A free-tier key may let the provider use what it is sent;", file=out)
    print("  for private code use a paid or enterprise key.", file=out)
    if not yes:
        print("Press Enter to send, or type anything else to stop (--yes skips this pause): ", end="", file=out, flush=True)
        try:
            going = ask() == ""
        except (EOFError, KeyboardInterrupt):
            going = False
        if not going:
            print("\nrad2v: stopped; nothing was sent.", file=out)
            return False
    _told.update((row["provider"], row["model"]) for row in rows)
    return True


class Client:
    def __init__(self, provider, cache_folder, budget, max_output=MAX_OUTPUT, sleep=time.sleep, tier="standard"):
        if provider not in PROVIDERS:
            raise ValueError(f"unknown provider {provider!r}: use one of {', '.join(sorted(PROVIDERS))}")
        if provider == "vertex":
            self.location = vertex_location()
        self.provider, self.tier, self.about, self.max_output = provider, tier, prices(provider, tier=tier), max_output
        self.model, self.cache_folder, self.budget = self.about["model"], cache_folder, budget
        # `spent` is the worst case, which the budget limits; `actual` is what the reported usage cost.
        self.actual = 0.0
        self.spent, self.calls, self.cached, self.attempts = 0.0, 0, 0, 0
        self.failures, self.sleep, self.lock = [], sleep, threading.Lock()
        self.tokens = {"input": 0, "output": 0, "cache_write": 0, "cache_read": 0}
        os.makedirs(cache_folder, exist_ok=True)

    def key(self):
        value = os.environ.get(self.about["key"])
        if not value:
            raise RuntimeError(f"{self.about['key']} isn't set")
        return value

    def cache_path(self, system, prompt):
        thinking = self.about.get("thinking")
        digest = hashlib.sha256((self.model + (f" thinking {thinking}" if thinking else "") + "\n" + system + "\n" + prompt).encode("utf-8")).hexdigest()
        return os.path.join(self.cache_folder, f"{digest}.json")

    def ask(self, system, prompt):
        """The model's text, from the cache or from one call that fits the budget."""
        path = self.cache_path(system, prompt)
        if os.path.exists(path):
            with open(path, encoding="utf-8") as file:
                found = json.load(file)
            self.cached += 1
            self.failures = [{**it, "error": " ".join(it["error"].split())[:200]} for it in found.get("failures", [])]
            return found["text"], found["usage"], True
        # Counting the tokens of a prompt sends it too, so a budget that the output alone would pass stops here.
        least = self.max_output * self.about["output"] / 1e6
        if self.spent + least > self.budget:
            raise Spent(f"{self.provider}: {self.spent:.4f} counted, next attempt at least {least:.4f}, budget {self.budget}")
        if (self.provider, self.model) not in _told:
            # A caller that said nothing before: the short notice, before the first request.
            _told.add((self.provider, self.model))
            print(f"rad2v: sending to {self.provider}, model {self.model}: {SENT}; at most {self.budget:.2f} USD.", file=sys.stderr)
        estimate = self.estimate(system, prompt)
        call = {"anthropic": self._anthropic, "google": self._google, "vertex": self._google}[self.provider]
        waited, failures = 0, []
        for attempt in range(1, RETRIES + 2):
            # Reserved at its upper estimate, so calls made side by side can't pass the budget together.
            with self.lock:
                if self.spent + estimate > self.budget:
                    raise Spent(f"{self.provider}: {self.spent:.4f} counted, next attempt up to {estimate:.4f}, budget {self.budget}")
                self.spent += estimate
                self.attempts += 1
            try:
                text, usage = call(system, prompt)
                break
            except CallFailed as error:
                # It stays counted at its upper estimate: a request that timed out may still be billed.
                failures.append({"attempt": attempt, "error": " ".join(str(error).split())[:200]})
                self.failures = failures
                if not error.retry or attempt > RETRIES or waited + BACKOFF[attempt - 1] > 60:
                    raise
                self.sleep(BACKOFF[attempt - 1])
                waited += BACKOFF[attempt - 1]
        with self.lock:
            self.spent += self.cost(usage) - estimate
            self.actual += self.cost(usage)
            self.calls += 1
            for name in self.tokens:
                self.tokens[name] += usage.get(name, 0)
        with open(path, "w", encoding="utf-8", newline="\n") as file:
            json.dump({"model": self.model, "text": text, "usage": usage, "failures": failures},
                      file, ensure_ascii=False, indent=1)
        return text, usage, False

    def ledger(self):
        return {"provider": self.provider, "tier": self.tier, "model": self.model, "calls": self.calls, "cached": self.cached,
                "attempts": self.attempts, "actual": round(self.actual, 6), "worst_case": round(self.spent, 6), "budget": self.budget}

    def cost(self, usage):
        about = self.about
        return sum(usage.get(name, 0) * about[name] for name in self.tokens) / 1e6

    def estimate(self, system, prompt):
        """An upper bound: counted input at the full rate, and the most output allowed."""
        tokens = self.count(system, prompt)
        if tokens > self.about.get("max_input", tokens):
            raise ValueError(f"{self.model}: a prompt of {tokens} tokens is over {self.about['max_input']}, where its price changes")
        return (tokens * max(self.about["input"], self.about["cache_write"]) + self.max_output * self.about["output"]) / 1e6

    # Anthropic

    def _anthropic_body(self, system, prompt):
        return {
            "model": self.model,
            "system": [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            "messages": [{"role": "user", "content": prompt}],
            "output_config": {"effort": EFFORT},
        }

    def _anthropic_headers(self):
        return {"x-api-key": self.key(), "anthropic-version": "2023-06-01"}

    def count(self, system, prompt):
        if self.provider == "anthropic":
            found = _post("https://api.anthropic.com/v1/messages/count_tokens",
                          self._anthropic_body(system, prompt), self._anthropic_headers())
            return found["input_tokens"]
        body = {"contents": [{"role": "user", "parts": [{"text": system + "\n\n" + prompt}]}]}
        if self.provider == "vertex":
            # An upper bound without a call: about one token per 3 characters of this text.
            return len(body["contents"][0]["parts"][0]["text"]) // 3 + 1
        found = _post(f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:countTokens",
                      body, {"x-goog-api-key": self.key()})
        return found["totalTokens"]

    def google_url(self):
        if self.provider == "google":
            return f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        project = os.environ.get("VERTEX_PROJECT")
        if project:
            return (f"https://aiplatform.googleapis.com/v1/projects/{project}/locations/{self.location}"
                    f"/publishers/google/models/{self.model}:generateContent")
        return f"https://aiplatform.googleapis.com/v1/publishers/google/models/{self.model}:generateContent"

    def google_body(self, system, prompt):
        return {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            # No temperature, topP or topK: the current models ignore them.
            "generationConfig": {"maxOutputTokens": self.max_output, "thinkingConfig": {"thinkingLevel": self.about.get("thinking", THINKING_LEVEL)}},
        }

    def _anthropic(self, system, prompt):
        body = {**self._anthropic_body(system, prompt), "max_tokens": self.max_output}
        found = _post("https://api.anthropic.com/v1/messages", body, self._anthropic_headers())
        text = "".join(it.get("text", "") for it in found["content"] if it["type"] == "text")
        usage = found["usage"]
        return text, {
            "input": usage.get("input_tokens", 0), "output": usage.get("output_tokens", 0),
            "cache_write": usage.get("cache_creation_input_tokens") or 0,
            "cache_read": usage.get("cache_read_input_tokens") or 0,
            "stop": found.get("stop_reason"),
        }

    # Google

    def _google(self, system, prompt):
        found = _post(self.google_url(), self.google_body(system, prompt), {"x-goog-api-key": self.key()})
        candidate = (found.get("candidates") or [{}])[0]
        parts = candidate.get("content", {}).get("parts", [])
        text = "".join(it.get("text", "") for it in parts if not it.get("thought"))
        usage = found.get("usageMetadata", {})
        cached = usage.get("cachedContentTokenCount", 0)
        return text, {
            "input": usage.get("promptTokenCount", 0) - cached,
            # Thinking is billed as output.
            "output": usage.get("candidatesTokenCount", 0) + usage.get("thoughtsTokenCount", 0),
            "cache_write": 0, "cache_read": cached, "stop": candidate.get("finishReason"),
        }


def ledger_table(rows):
    """The budget ledger as text: actual spend and the worst case side by side, in USD."""
    lines = [f"{'provider':<10} {'tier':<8} {'calls':>5} {'cached':>6} {'attempts':>8} {'actual':>10} {'worst case':>10} {'budget':>8}"]
    lines += [f"{r['provider']:<10} {r.get('tier', 'standard'):<8} {r['calls']:>5} {r['cached']:>6} {r['attempts']:>8} {r['actual']:>10.6f} {r['worst_case']:>10.6f} {r['budget']:>8.2f}" for r in rows]
    return "\n".join(lines)


# The deterministic check


def sentences(text):
    """Sentences of a model's answer: split at `.`, `!` or `?` before a space or a line's end, and
    at each line break. Headings, bullets' marks and empty lines are dropped.
    """
    found = []
    for line in text.splitlines():
        line = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s+", "", line).strip()
        if not line or line.startswith("#"):
            continue
        # A period inside a code span (`λ x. T-Clone.total`) ends no sentence: split only outside them.
        masked = re.sub(r"`[^`]*`", lambda m: "\0" * len(m.group()), line)
        cuts = [m.end() for m in re.finditer(r"(?<=[.!?])\s+(?=[A-Z(`\[])", masked)]
        pieces = [line[a:b] for a, b in zip([0] + cuts, cuts + [len(line)])]
        for part in pieces:
            part = part.strip()
            if found and re.fullmatch(r"\[[^\]]*\][.!?]?", part):
                # A citation after a sentence's period belongs to that sentence: "… behind. [C1]".
                found[-1] += " " + part
            elif re.search(r"\w", part):
                found.append(part)
    return found


def check_citations(text, ids):
    """For each sentence: its cited ids, whether it cites any, and whether each one exists."""
    rows = []
    for sentence in sentences(text):
        cited = [it for group in CITATION.findall(sentence) for it in re.split(r"\s*[,;]\s*", group)]
        rows.append({
            "sentence": sentence, "cited": cited, "has_citation": bool(cited),
            "unknown": [it for it in cited if it not in ids],
        })
    total = len(rows)
    with_citation = sum(it["has_citation"] for it in rows)
    citations = [it for row in rows for it in row["cited"]]
    known = sum(it in ids for it in citations)
    return {
        "sentences": total, "with_citation": with_citation,
        "citations": len(citations), "existing": known, "rows": rows,
    }
