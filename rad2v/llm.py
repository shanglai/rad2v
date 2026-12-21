"""Optional wording by a language model, bring your own key. It never decides a status.

A model gets facts with short ids and is asked to word them, one id cited per sentence. The check of
its answer is deterministic: does every sentence cite an id, and does every cited id exist?

Keys come from environment variables only: `ANTHROPIC_API_KEY`, `GOOGLE_API_KEY`. Answers are cached
by the SHA-256 of (model id + prompt), so a rerun with the same facts costs nothing and gives the same
text. Only the standard library is used, so rad2v still installs with no packages.
"""

import hashlib
import json
import os
import re
import urllib.error
import urllib.request

# USD per million tokens. Sources, read on 2026-12-20:
# Anthropic: the Claude API's model table (platform.claude.com pricing), Claude Haiku 4.5.
# Google: https://aistudio.google.com/docs/pricing, gemini-3.1-flash-lite, paid tier, text.
PROVIDERS = {
    "anthropic": {
        "model": "claude-haiku-4-5", "key": "ANTHROPIC_API_KEY",
        "input": 1.00, "output": 5.00, "cache_write": 1.25, "cache_read": 0.10,
    },
    "google": {
        "model": "gemini-3.1-flash-lite", "key": "GOOGLE_API_KEY",
        "input": 0.25, "output": 1.50, "cache_write": 0.25, "cache_read": 0.025,
    },
}
MAX_OUTPUT = 1024
# `[C1]`, or a list such as `[C3, C4]`.
CITATION = re.compile(r"\[([A-Za-z]+\d+(?:\s*[,;]\s*[A-Za-z]+\d+)*)\]")


class Spent(Exception):
    """A call would go over its budget."""


def _post(url, body, headers, timeout=120):
    request = urllib.request.Request(
        url, data=json.dumps(body).encode("utf-8"), method="POST",
        headers={"content-type": "application/json", **headers},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"HTTP {error.code}: {detail}") from None


class Client:
    def __init__(self, provider, cache_folder, budget, max_output=MAX_OUTPUT):
        self.provider, self.about, self.max_output = provider, PROVIDERS[provider], max_output
        self.model, self.cache_folder, self.budget = self.about["model"], cache_folder, budget
        self.spent, self.calls, self.cached = 0.0, 0, 0
        self.tokens = {"input": 0, "output": 0, "cache_write": 0, "cache_read": 0}
        os.makedirs(cache_folder, exist_ok=True)

    def key(self):
        value = os.environ.get(self.about["key"])
        if not value:
            raise RuntimeError(f"{self.about['key']} isn't set")
        return value

    def cache_path(self, system, prompt):
        digest = hashlib.sha256((self.model + "\n" + system + "\n" + prompt).encode("utf-8")).hexdigest()
        return os.path.join(self.cache_folder, f"{digest}.json")

    def ask(self, system, prompt):
        """The model's text, from the cache or from one call that fits the budget."""
        path = self.cache_path(system, prompt)
        if os.path.exists(path):
            with open(path, encoding="utf-8") as file:
                found = json.load(file)
            self.cached += 1
            return found["text"], found["usage"], True
        estimate = self.estimate(system, prompt)
        if self.spent + estimate > self.budget:
            raise Spent(f"{self.provider}: {self.spent:.4f} spent, next call about {estimate:.4f}, budget {self.budget}")
        text, usage = (self._anthropic if self.provider == "anthropic" else self._google)(system, prompt)
        self.spent += self.cost(usage)
        self.calls += 1
        for name in self.tokens:
            self.tokens[name] += usage.get(name, 0)
        with open(path, "w", encoding="utf-8", newline="\n") as file:
            json.dump({"model": self.model, "text": text, "usage": usage}, file, ensure_ascii=False, indent=1)
        return text, usage, False

    def cost(self, usage):
        about = self.about
        return sum(usage.get(name, 0) * about[name] for name in self.tokens) / 1e6

    def estimate(self, system, prompt):
        """An upper bound: counted input at the full rate, and the most output allowed."""
        return (self.count(system, prompt) * self.about["input"] + self.max_output * self.about["output"]) / 1e6

    # Anthropic

    def _anthropic_body(self, system, prompt):
        return {
            "model": self.model,
            "system": [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            "messages": [{"role": "user", "content": prompt}],
        }

    def _anthropic_headers(self):
        return {"x-api-key": self.key(), "anthropic-version": "2023-06-01"}

    def count(self, system, prompt):
        if self.provider == "anthropic":
            found = _post("https://api.anthropic.com/v1/messages/count_tokens",
                          self._anthropic_body(system, prompt), self._anthropic_headers())
            return found["input_tokens"]
        body = {"contents": [{"role": "user", "parts": [{"text": system + "\n\n" + prompt}]}]}
        found = _post(f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:countTokens",
                      body, {"x-goog-api-key": self.key()})
        return found["totalTokens"]

    def _anthropic(self, system, prompt):
        body = {**self._anthropic_body(system, prompt), "max_tokens": self.max_output, "temperature": 0}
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
        body = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0, "maxOutputTokens": self.max_output},
        }
        found = _post(f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent",
                      body, {"x-goog-api-key": self.key()})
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
        for part in re.split(r"(?<=[.!?])\s+(?=[A-Z(`\[])", line):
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
