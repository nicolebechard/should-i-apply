"""Offline checks: model adapter (both backends) and the full funnel with a stubbed model.

No network, no API key. Run:  python tests/check_llm_and_funnel.py
"""
import csv
import io
import os
import shutil
import sys
import tempfile
from contextlib import redirect_stdout
from types import SimpleNamespace as NS

REPO = str(__import__("pathlib").Path(__file__).resolve().parent.parent)
sys.path.insert(0, REPO)
for k in list(os.environ):
    if k.startswith(("LLM_", "MODEL_", "ANTHROPIC", "PERPLEXITY")):
        del os.environ[k]
work = tempfile.mkdtemp()
os.chdir(work)
shutil.copytree(f"{REPO}/prompts", "prompts")
shutil.copytree(f"{REPO}/examples", "examples")
shutil.copytree(f"{REPO}/examples/sample_profile", "profile")

import assess  # noqa: E402
import llm  # noqa: E402

fails = []


def check(name, cond):
    print(("PASS  " if cond else "FAIL  ") + name)
    if not cond:
        fails.append(name)


def run(fn):
    """Run fn, return (exited, stdout)."""
    buf = io.StringIO()
    exited = False
    with redirect_stdout(buf):
        try:
            fn()
        except SystemExit:
            exited = True
    return exited, buf.getvalue()


def setenv(**kw):
    for k in [k for k in os.environ if k.startswith(("LLM_", "MODEL_", "ANTHROPIC"))]:
        del os.environ[k]
    os.environ.update(kw)


# ---------------------------------------------------------------- config checks
setenv()
ex, out = run(llm.check_config)
check("config: missing key exits with hint", ex and "LLM_API_KEY" in out)
setenv(ANTHROPIC_API_KEY="k")
check("config: legacy ANTHROPIC_API_KEY accepted", not run(llm.check_config)[0])
check("config: anthropic defaults = current models",
      llm.describe() == "anthropic: claude-sonnet-5-5 / claude-haiku-5-5")
setenv(LLM_PROVIDER="openai_compatible")
ex, out = run(llm.check_config)
check("config: openai_compatible needs base url + models",
      ex and "LLM_BASE_URL" in out and "MODEL_SMART" in out and "MODEL_FAST" in out)
setenv(LLM_PROVIDER="gpt")
check("config: unknown provider rejected", run(llm.check_config)[0])
setenv(LLM_API_KEY="k", LLM_TIMEOUT="soon")
check("config: non-numeric timeout rejected", run(llm.check_config)[0])

# ---------------------------------------------------------------- anthropic backend parsing
import anthropic  # noqa: E402


class FakeMessages:
    def __init__(self, resp):
        self.resp = resp
        self.kwargs = None

    def create(self, **kw):
        self.kwargs = kw
        if isinstance(self.resp, Exception):
            raise self.resp
        return self.resp


def with_anthropic(resp):
    setenv(LLM_API_KEY="k")
    fm = FakeMessages(resp)
    llm._anthropic_client = NS(messages=fm)
    return fm


fm = with_anthropic(NS(stop_reason="end_turn", content=[
    NS(type="thinking", thinking=""), NS(type="text", text='{"a": '), NS(type="text", text="1}")]))
check("anthropic: thinking block skipped, text blocks joined", llm.complete("s", "u") == '{"a": 1}')
check("anthropic: smart tier uses smart model + generous limit",
      fm.kwargs["model"] == "claude-sonnet-5-5" and fm.kwargs["max_tokens"] == 8000)
llm.complete("s", "u", tier="fast")
check("anthropic: fast tier uses fast model", fm.kwargs["model"] == "claude-haiku-5-5")
os.environ["MODEL_FAST"] = "claude-haiku-4-5"
llm.complete("s", "u", tier="fast")
check("anthropic: MODEL_FAST override respected", fm.kwargs["model"] == "claude-haiku-4-5")

for label, resp, needle in [
    ("refusal", NS(stop_reason="refusal", content=[]), "declined"),
    ("max_tokens", NS(stop_reason="max_tokens", content=[NS(type="text", text="{")]), "LLM_MAX_TOKENS"),
    ("empty", NS(stop_reason="end_turn", content=[NS(type="thinking", thinking="")]), "empty"),
]:
    with_anthropic(resp)
    try:
        llm.complete("s", "u")
        check(f"anthropic: {label} raises LLMError", False)
    except llm.LLMError as e:
        check(f"anthropic: {label} raises readable LLMError", needle in str(e))

req = NS(method="POST", url="https://api.anthropic.com/v1/messages", headers={})
fake_http = NS(status_code=404, headers={}, request=req)
with_anthropic(anthropic.NotFoundError("nf", response=fake_http, body=None))
try:
    llm.complete("s", "u")
except llm.LLMError as e:
    check("anthropic: unknown model -> names MODEL_SMART", "MODEL_SMART" in str(e))
llm._anthropic_client = None

# ---------------------------------------------------------------- openai_compatible backend
import requests  # noqa: E402

real_post = requests.post
captured = {}


def fake_post_factory(status=200, body=None, exc=None):
    def fake_post(url, headers=None, json=None, timeout=None):
        captured.update(url=url, headers=headers, json=json, timeout=timeout)
        if exc:
            raise exc
        return NS(status_code=status, text=str(body), json=lambda: body)
    return fake_post


setenv(LLM_PROVIDER="openai_compatible", LLM_BASE_URL="http://localhost:11434/v1/",
       MODEL_SMART="big", MODEL_FAST="small")
requests.post = fake_post_factory(body={"choices": [{"finish_reason": "stop", "message": {"content": " hi "}}]})
check("openai: returns text", llm.complete("s", "u", tier="fast") == "hi")
check("openai: url built, trailing slash handled", captured["url"] == "http://localhost:11434/v1/chat/completions")
check("openai: no auth header without key", "Authorization" not in captured["headers"])
check("openai: max_tokens omitted by default", "max_tokens" not in captured["json"])
check("openai: fast model used + system message first",
      captured["json"]["model"] == "small" and captured["json"]["messages"][0]["role"] == "system")
check("openai: default timeout 120", captured["timeout"] == 120)
os.environ.update(LLM_API_KEY="sk", LLM_MAX_TOKENS="500")
llm.complete("s", "u")
check("openai: bearer key + max_tokens sent when set",
      captured["headers"]["Authorization"] == "Bearer sk" and captured["json"]["max_tokens"] == 500)
requests.post = fake_post_factory(body={"choices": [{"message": {"content": [{"type": "text", "text": "parts"}]}}]})
check("openai: list-of-parts content handled", llm.complete("s", "u") == "parts")

for label, kw, needle in [
    ("None content", dict(body={"choices": [{"message": {"content": None}}]}), "empty"),
    ("length", dict(body={"choices": [{"finish_reason": "length", "message": {"content": "{"}}]}), "LLM_MAX_TOKENS"),
    ("401", dict(status=401, body="no"), "API key"),
    ("404", dict(status=404, body="no"), "LLM_BASE_URL"),
    ("connection refused", dict(exc=requests.exceptions.ConnectionError()), "Ollama"),
    ("timeout", dict(exc=requests.exceptions.Timeout()), "LLM_TIMEOUT"),
    ("garbage body", dict(body={"error": "x"}), "Unexpected"),
]:
    requests.post = fake_post_factory(**kw)
    try:
        llm.complete("s", "u")
        check(f"openai: {label} raises", False)
    except llm.LLMError as e:
        check(f"openai: {label} -> readable LLMError", needle in str(e))
requests.post = real_post

# ---------------------------------------------------------------- full funnel, stubbed model
setenv(LLM_API_KEY="k")
calls = []


def stub_complete(system, user, tier="smart"):
    calls.append((system[:40], tier))
    posting = user.split("## Job Posting")[-1]
    who = "Wrenfield" if "Wrenfield" in posting else "Tidewick" if "Tidewick" in posting else "Pebblecrest"
    if system.startswith("You are a parser"):
        return f"The company is {who}.\nHope this helps!"
    if system.startswith("You are a classifier"):
        return "**Yes.**"
    if "hard disqualification" in system:
        assert "Sam" in user and "L2" in user, "hard criteria not passed in"
        if who == "Wrenfield":
            return '```json\n{"result": "HARD_FAIL", "reason": "State list excludes Colorado", "criterion_code": "L2", "role_title": "Senior Lifecycle Marketing Manager", "location": "Remote (6 states)", "role_seniority": "Senior"}\n```'
        return '{"result": "PASS", "reason": "Denver/remote OK", "criterion_code": null, "role_title": "Lifecycle role", "location": "Denver", "role_seniority": "Senior"}'
    if "soft disqualification" in system:
        assert "Strongest mapping anchors" in user, "fit_anchors not passed in"
        assert "Mossbell" in user, "resume not passed in"
        soft = "SOFT_FAIL" if who == "Tidewick" else "PASS"
        trig = '["A1"]' if who == "Tidewick" else "[]"
        return '{"soft_result": "%s", "triggered_criteria": %s, "framing": "f", "fit_assessment": "Your Mossbell work maps.", "role_title": "Senior Lifecycle", "location": "Denver", "role_seniority": "Senior"}' % (soft, trig)
    if "effort" in system:
        return '{"tier": "LOW", "time_estimate": "30 minutes", "signals": ["Easy Apply"], "resume_tweaks": "None", "cover_letter": "Not required", "custom_questions": "None", "platform_friction": "None"}'
    raise AssertionError("unexpected prompt: " + system[:60])


llm.complete = stub_complete
for fname, expect_verdict, expect_steps in [
    ("01_remote_with_state_list.txt", "NO-GO", 2),
    ("03_requires_genai_experience.txt", "JUDGMENT CALL", 4),
    ("04_industry_in_description_only.txt", "GO", 4),
]:
    calls.clear()
    sys.argv = ["assess.py", "--file", f"examples/postings/{fname}", "--no-open"]
    before = set(os.listdir("outputs")) if os.path.isdir("outputs") else set()
    ex, out = run(assess.main)
    new = sorted(set(os.listdir("outputs")) - before - {"market_intelligence.csv"})
    report = open(f"outputs/{new[-1]}", encoding="utf-8").read() if new else ""
    check(f"funnel {fname[:2]}: completes without exit", not ex)
    check(f"funnel {fname[:2]}: verdict {expect_verdict}", f'class="verdict">{expect_verdict}<' in report)
    check(f"funnel {fname[:2]}: {expect_steps} model calls", len(calls) == expect_steps)
    check(f"funnel {fname[:2]}: chatty company name parsed",
          ">Wrenfield<" in report or ">Tidewick<" in report or ">Pebblecrest<" in report)
    check(f"funnel {fname[:2]}: model shown in report footer", "claude-sonnet-5-5" in report)
    check(f"funnel {fname[:2]}: wrote exactly one new report", len(new) == 1)
    import time; time.sleep(1.1)  # report names have one-second resolution

rows = list(csv.DictReader(open("outputs/market_intelligence.csv", encoding="utf-8")))
check("funnel: hard fail + soft fail logged to CSV, pass not logged",
      [r["criterion_code"] for r in rows] == ["L2", "A1"])

sys.argv = ["assess.py", "--file", "nope.txt", "--no-open"]
ex, out = run(assess.main)
check("--file missing file exits with message", ex and "file not found" in out)

# --url path: Jina fetch stubbed, classifier on the fast tier decides
posting_04 = open("examples/postings/04_industry_in_description_only.txt", encoding="utf-8").read()
assess.fetch_via_jina = lambda url: posting_04
calls.clear()
sys.argv = ["assess.py", "--url", "https://jobs.example.com/123", "--no-open"]
ex, out = run(assess.main)
check("--url: classifier runs on fast tier, then full funnel", not ex
      and calls[0] == ("You are a classifier. Answer only YES or", "fast") and len(calls) == 5)
time.sleep(1.1)

real_stub = llm.complete
llm.complete = lambda system, user, tier="smart": (
    "No, this is a privacy policy." if system.startswith("You are a classifier") else real_stub(system, user, tier))
ex, out = run(assess.main)
check("--url: 'No' from classifier exits cleanly with --file hint", ex and "--file" in out)
llm.complete = real_stub

assess.fetch_via_jina = lambda url: "x" * 60_000
ex, out = run(assess.main)
check("--url: oversized fetch exits before any model call", ex and "full page" in out)

sys.argv = ["assess.py", "--url", "not-a-url", "--no-open"]
ex, out = run(assess.main)
check("--url: invalid URL rejected", ex and "Invalid URL" in out)


def boom(*a, **k):
    raise llm.LLMError("The model declined this request.")


llm.complete = boom
sys.argv = ["assess.py", "--file", "examples/postings/04_industry_in_description_only.txt", "--no-open"]
ex, out = run(assess.main)
check("LLMError mid-run -> clean exit, no traceback", ex and "Error: The model declined" in out)

print("\n%d failed" % len(fails))
shutil.rmtree(work)
sys.exit(1 if fails else 0)
