"""
llm.py -- the one place that talks to a language model.

Every model call in assess.py goes through complete(). The rest of the
pipeline never knows which vendor is answering, so switching providers is a
.env change, not a code change.

Two backends, chosen by LLM_PROVIDER in .env:

  anthropic          Claude, via the official anthropic SDK (default, tested)
  openai_compatible  Any service that speaks the OpenAI chat completions
                     format: OpenAI, Google Gemini, OpenRouter, Groq, or a
                     local model via Ollama

Two tiers, so cheap steps can use a cheap model:

  smart  judgment calls: hard disqualifiers, soft disqualifiers + fit
  fast   mechanical steps: posting check, company name, effort estimate
"""

import os
import sys

import requests

ANTHROPIC_DEFAULTS = {"smart": "claude-sonnet-5-5", "fast": "claude-haiku-5-5"}
PROVIDERS = ("anthropic", "openai_compatible")

# Generous output limits. Newer models may "think" before answering, and that
# thinking counts against the limit; a tight limit returns an empty answer.
# You only pay for tokens actually used. Brevity comes from the prompts.
DEFAULT_MAX_TOKENS = {"smart": 8000, "fast": 4000}


class LLMError(Exception):
    """A model call failed in a way the user can act on."""


# ---------------------------------------------------------------------------
# Configuration (read at call time, after assess.py has loaded .env)
# ---------------------------------------------------------------------------

def _env(name, default=""):
    return (os.getenv(name) or default).strip()


def _provider():
    return _env("LLM_PROVIDER", "anthropic").lower()


def _api_key():
    key = _env("LLM_API_KEY")
    if not key and _provider() == "anthropic":
        key = _env("ANTHROPIC_API_KEY")  # older .env files
    return key


def _model(tier):
    name = _env(f"MODEL_{tier.upper()}")
    if not name and _provider() == "anthropic":
        name = ANTHROPIC_DEFAULTS[tier]
    return name


def _max_tokens(tier):
    raw = _env("LLM_MAX_TOKENS")
    if raw:
        return int(raw)
    return DEFAULT_MAX_TOKENS[tier]


def _timeout():
    return float(_env("LLM_TIMEOUT", "120"))


def check_config():
    """Stop with a readable message before any work starts if .env is incomplete."""
    provider = _provider()
    problems = []
    if provider not in PROVIDERS:
        problems.append(f"LLM_PROVIDER is '{provider}'. Use one of: {', '.join(PROVIDERS)}.")
    else:
        if provider == "anthropic" and not _api_key():
            problems.append("LLM_API_KEY is not set (get a key at console.anthropic.com).")
        if provider == "openai_compatible":
            if not _env("LLM_BASE_URL"):
                problems.append("LLM_BASE_URL is not set (see the examples in .env.example).")
            for tier in ("smart", "fast"):
                if not _model(tier):
                    problems.append(f"MODEL_{tier.upper()} is not set.")
        for name in ("LLM_MAX_TOKENS", "LLM_TIMEOUT"):
            value = _env(name)
            if value and not value.replace(".", "", 1).isdigit():
                problems.append(f"{name} must be a number, got '{value}'.")
    if problems:
        print("Error: model settings in .env need attention:")
        for p in problems:
            print(f"  - {p}")
        print("  Start from .env.example if you don't have a .env yet.")
        sys.exit(1)


def describe():
    """Short label for reports, e.g. 'anthropic: claude-sonnet-5-5 / claude-haiku-5-5'."""
    return f"{_provider()}: {_model('smart')} / {_model('fast')}"


# ---------------------------------------------------------------------------
# The one public call
# ---------------------------------------------------------------------------

def complete(system, user, tier="smart"):
    """Send one system prompt + one user message, return the model's text reply."""
    if tier not in DEFAULT_MAX_TOKENS:
        raise ValueError(f"Unknown tier '{tier}'")
    if _provider() == "anthropic":
        return _complete_anthropic(system, user, tier)
    return _complete_openai_compatible(system, user, tier)


# ---------------------------------------------------------------------------
# Backend: Anthropic (official SDK)
# ---------------------------------------------------------------------------

_anthropic_client = None


def _complete_anthropic(system, user, tier):
    global _anthropic_client
    import anthropic

    if _anthropic_client is None:
        _anthropic_client = anthropic.Anthropic(api_key=_api_key(), timeout=_timeout())

    model = _model(tier)
    try:
        response = _anthropic_client.messages.create(
            model=model,
            max_tokens=_max_tokens(tier),
            system=system,
            messages=[{"role": "user", "content": user}],
        )
    except anthropic.AuthenticationError:
        raise LLMError("Anthropic rejected the API key. Check LLM_API_KEY in .env.")
    except anthropic.PermissionDeniedError:
        raise LLMError("This API key does not have access to that model or feature.")
    except anthropic.NotFoundError:
        raise LLMError(f"Model '{model}' was not found. Check MODEL_{tier.upper()} in .env.")
    except anthropic.RateLimitError:
        raise LLMError("Rate limited by Anthropic. Wait a minute and run again.")
    except anthropic.BadRequestError as e:
        raise LLMError(f"Anthropic rejected the request: {e.message}")
    except anthropic.APIStatusError as e:
        raise LLMError(f"Anthropic API error {e.status_code}. Try again shortly.")
    except anthropic.APIConnectionError:
        raise LLMError("Could not reach the Anthropic API. Check your internet connection.")

    if response.stop_reason == "refusal":
        raise LLMError(
            f"The model ({model}) declined this request. "
            "Try again, or set a different model in .env."
        )
    if response.stop_reason == "max_tokens":
        raise LLMError(
            f"The model hit its output limit ({_max_tokens(tier)} tokens) before finishing. "
            "Raise LLM_MAX_TOKENS in .env."
        )

    # Newer models can return "thinking" blocks before the answer, so never
    # assume the first block is the text. Join every text block instead.
    text = "".join(
        getattr(block, "text", "") for block in response.content
        if getattr(block, "type", "") == "text"
    ).strip()
    if not text:
        raise LLMError(f"The model ({model}) returned an empty answer.")
    return text


# ---------------------------------------------------------------------------
# Backend: OpenAI-compatible (plain HTTP, no extra dependency)
# ---------------------------------------------------------------------------

def _complete_openai_compatible(system, user, tier):
    base_url = _env("LLM_BASE_URL").rstrip("/")
    model = _model(tier)
    headers = {"Content-Type": "application/json"}
    if _api_key():
        headers["Authorization"] = f"Bearer {_api_key()}"
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    # Only sent when set: some reasoning models reject max_tokens entirely.
    if _env("LLM_MAX_TOKENS"):
        payload["max_tokens"] = int(_env("LLM_MAX_TOKENS"))

    url = f"{base_url}/chat/completions"
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=_timeout())
    except requests.exceptions.Timeout:
        raise LLMError(
            f"No answer from {base_url} within {_timeout():.0f}s. "
            "Local models can be slow: raise LLM_TIMEOUT in .env."
        )
    except requests.exceptions.ConnectionError:
        raise LLMError(
            f"Could not connect to {base_url}. Check LLM_BASE_URL "
            "(for Ollama, make sure the app is running)."
        )

    if resp.status_code in (401, 403):
        raise LLMError(f"{base_url} rejected the API key. Check LLM_API_KEY in .env.")
    if resp.status_code == 404:
        raise LLMError(
            f"{url} returned 404. Check LLM_BASE_URL, and that model '{model}' exists "
            f"(MODEL_{tier.upper()})."
        )
    if resp.status_code == 429:
        raise LLMError("Rate limited by the provider. Wait a minute and run again.")
    if resp.status_code >= 400:
        raise LLMError(f"Provider error {resp.status_code}: {resp.text[:300]}")

    try:
        choice = resp.json()["choices"][0]
    except (ValueError, KeyError, IndexError):
        raise LLMError(f"Unexpected response from {base_url}: {resp.text[:300]}")

    if choice.get("finish_reason") == "length":
        raise LLMError(
            "The model hit its output limit before finishing. "
            "Raise LLM_MAX_TOKENS in .env (or remove it to use the provider default)."
        )

    content = (choice.get("message") or {}).get("content")
    if isinstance(content, list):  # some providers return content parts
        content = "".join(part.get("text", "") for part in content if isinstance(part, dict))
    text = (content or "").strip()
    if not text:
        raise LLMError(f"The model ({model}) returned an empty answer.")
    return text
