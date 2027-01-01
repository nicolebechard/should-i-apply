"""Offline checks: profile loading, HTML escaping, JSON retry, CSV guard.

No network, no API key. Run:  python tests/check_hardening.py
"""
import csv
import os
import shutil
import sys
import tempfile

REPO = str(__import__("pathlib").Path(__file__).resolve().parent.parent)
sys.path.insert(0, REPO)
work = tempfile.mkdtemp()
os.chdir(work)
shutil.copytree(f"{REPO}/prompts", "prompts")

import assess  # noqa: E402

fails = []


def check(name, cond):
    print(("PASS  " if cond else "FAIL  ") + name)
    if not cond:
        fails.append(name)


def exits(fn):
    try:
        fn()
    except SystemExit:
        return True
    return False


# 1. Missing profile gives a setup hint, not a traceback
check("missing profile/ exits cleanly", exits(assess.check_profile))
os.mkdir("profile")
check("incomplete profile exits cleanly", exits(assess.check_profile))
shutil.rmtree("profile")
shutil.copytree(f"{REPO}/examples/sample_profile", "profile")
check("sample profile is complete", not exits(assess.check_profile))
for n in assess.PROFILE_FILES:
    check(f"load_profile({n})", len(assess.load_profile(n)) > 100)
for p in ["hard_disqualifier", "soft_disqualifier", "fit_assessment", "effort_estimation", "company_summary"]:
    check(f"load_prompt({p})", len(assess.load_prompt(p)) > 100)

# 2. HTML injection
X = '<script>alert(1)</script>'
results = {
    "company_name": f"Evil{X}", "role_title": f'Role"><img src=x onerror=alert(2)>',
    "hard_disqualifier": {"result": "PASS", "reason": X, "criterion_code": None},
    "soft_disqualifier": {"result": "SOFT_FAIL", "triggered_criteria": [X, "A1"], "framing": X},
    "fit_assessment": {"assessment": X},
    "effort": {"tier": X, "time_estimate": X, "signals": [X], "cover_letter": X,
               "custom_questions": 3, "resume_tweaks": None, "platform_friction": X},
    "company_summary": {"summary": f"line1\n{X}", "citations": [
        "https://example.com/a?b=1&c=2", "javascript:alert(3)", f'https://x.com/"onmouseover="alert(4)']},
    "company_summary_error": None,
}
path = assess.generate_html(results)
out = open(path, encoding="utf-8").read()
check("no raw <script> in report", "<script" not in out.lower())
check("no raw <img in report", "<img" not in out.lower())
check("payload shown as escaped text", "&lt;script&gt;alert(1)&lt;/script&gt;" in out)
check("javascript: citation not a link", 'href="javascript:' not in out.lower())
check("https citation is a link", 'href="https://example.com/a?b=1&amp;c=2"' in out)
check("attribute breakout neutralised", '"onmouseover="' not in out)
check("verdict still computed", "JUDGMENT CALL" in out)

# hard-fail path with minimal data
p2 = assess.generate_html({"company_name": "Acme", "role_title": "",
                           "hard_disqualifier": {"result": "HARD_FAIL", "reason": "r", "criterion_code": "L1"}})
o2 = open(p2, encoding="utf-8").read()
check("hard fail report renders", "NO-GO" in o2 and "Unknown Role" in o2)

# 3. JSON retry
calls = {"n": 0}


def flaky():
    calls["n"] += 1
    return "sorry, here you go" if calls["n"] == 1 else '```json\n{"result": "PASS"}\n```'


check("retry recovers from bad JSON", assess.ask_json(flaky, "t") == {"result": "PASS"} and calls["n"] == 2)
check("two bad replies exit cleanly", exits(lambda: assess.ask_json(lambda: "{not json", "t")))

# 4. CSV formula guard
assess.append_market_intelligence({"company_name": '=HYPERLINK("http://x","y")', "role_title": "PM",
                                   "location": "-1+1", "failure_reason": "@cmd", "criterion_code": "L1"})
row = list(csv.DictReader(open("outputs/market_intelligence.csv", encoding="utf-8")))[0]
check("formula cells quoted", row["company_name"].startswith("'=") and row["location"].startswith("'-")
      and row["failure_reason"].startswith("'@") and row["role_title"] == "PM")

print("\n%d failed" % len(fails))
shutil.rmtree(work)
sys.exit(1 if fails else 0)
