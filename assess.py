#!/usr/bin/env python3
"""
assess.py -- Job posting assessment pipeline

Usage:
    python3 assess.py --url "https://..."
    python3 assess.py --file posting.txt
    python3 assess.py --paste
"""

import argparse
import csv
import json
import os
import re
import sys
import webbrowser
from datetime import datetime
from html import escape
from pathlib import Path
from urllib.parse import urlparse

import requests
from dotenv import load_dotenv

import llm

load_dotenv()

PERPLEXITY_API_KEY = os.getenv("PERPLEXITY_API_KEY")
CRITERIA_VERSION = "criteria_v1"


# ---------------------------------------------------------------------------
# File loaders
# ---------------------------------------------------------------------------

def load_prompt(name):
    with open(f"prompts/{name}.md", encoding="utf-8") as f:
        return f.read()


PROFILE_DIR = Path("profile")
PROFILE_FILES = [
    "resume", "hard_disqualifiers", "soft_disqualifiers", "fit_anchors", "effort_rubric",
]


def check_profile():
    """Stop with a setup hint if the personal profile is missing or incomplete."""
    if not PROFILE_DIR.is_dir():
        print(
            "Error: profile/ folder not found.\n"
            "  To try the tool with sample data:  cp -r examples/sample_profile profile\n"
            "  To build your own profile, use onboarding/interview_prompt.md"
        )
        sys.exit(1)
    missing = [n for n in PROFILE_FILES if not (PROFILE_DIR / f"{n}.md").exists()]
    if missing:
        print("Error: your profile is missing these files:")
        for name in missing:
            print(f"  profile/{name}.md  (format example: examples/sample_profile/{name}.md)")
        sys.exit(1)


def load_profile(name):
    return (PROFILE_DIR / f"{name}.md").read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# Step 1 -- Extraction
# ---------------------------------------------------------------------------

def validate_url(url):
    try:
        result = urlparse(url)
        return result.scheme in ("http", "https") and bool(result.netloc)
    except Exception:
        return False


def fetch_via_jina(url):
    jina_url = f"https://r.jina.ai/{url}"
    try:
        resp = requests.get(jina_url, timeout=30)
        resp.raise_for_status()
        text = resp.text.strip()
        return text if text else None
    except Exception:
        return None


def extract_job_text(args):
    if args.file:
        path = Path(args.file)
        if not path.is_file():
            print(f"Error: file not found: {args.file}")
            sys.exit(1)
        text = path.read_text(encoding="utf-8").strip()
        if not text:
            print(f"Error: {args.file} is empty.")
            sys.exit(1)
        print(f"Reading job posting from {args.file}")
        return text
    if args.url:
        if not validate_url(args.url):
            print("Error: Invalid URL. Provide a full URL starting with http:// or https://")
            sys.exit(1)
        print(f"Fetching job posting via Jina: {args.url}")
        text = fetch_via_jina(args.url)
        if not text:
            print("Jina fetch failed -- paste the job posting text instead")
            sys.exit(1)
        return text
    else:
        print("Paste the job posting text below. Press Ctrl+D when done:")
        text = sys.stdin.read().strip()
        if not text:
            print("Error: no text received.")
            sys.exit(1)
        return text


# ---------------------------------------------------------------------------
# Claude API helpers
# ---------------------------------------------------------------------------

def validate_job_content(text):
    """Return True if text looks like a job posting, False otherwise."""
    reply = llm.complete(
        "You are a classifier. Answer only YES or NO.",
        (
            "Does the following text look like a job posting? "
            "It should describe a role, responsibilities, or qualifications. "
            "Reply YES or NO only.\n\n"
            f"{text[:3000]}"
        ),
        tier="fast",
    )
    # Tolerate chattier models: "Yes.", "**YES**", "YES - it describes a role"
    first_word = re.sub(r"[^A-Z]", " ", reply.upper()).split()
    return bool(first_word) and first_word[0] == "YES"


def parse_json_response(text):
    """Extract a JSON object from Claude's response, handling markdown code blocks."""
    match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if match:
        return json.loads(match.group(1))
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        return json.loads(match.group(0))
    raise ValueError(f"No JSON found in model response:\n{text}")


def ask_json(ask, step_name):
    """Call ask() (a function returning the model's text) and parse JSON from it.

    Retries once on malformed JSON, then exits with a readable error.
    """
    text = ""
    for attempt in range(2):
        text = ask()
        try:
            return parse_json_response(text)
        except ValueError:  # includes json.JSONDecodeError
            if attempt == 0:
                print("  Model returned malformed JSON -- retrying once...")
    print(
        f"Error: {step_name} did not return valid JSON after 2 attempts.\n"
        "  This is more common with smaller models. The model's reply began:\n"
        f"  {text[:300]}"
    )
    sys.exit(1)


# ---------------------------------------------------------------------------
# Step 2 -- Hard disqualifier check
# ---------------------------------------------------------------------------

def check_hard_disqualifiers(job_text):
    system_prompt = load_prompt("hard_disqualifier")
    disqualifiers = load_profile("hard_disqualifiers")
    user_message = f"## Disqualification Criteria\n\n{disqualifiers}\n\n## Job Posting\n\n{job_text}"
    return ask_json(
        lambda: llm.complete(system_prompt, user_message, tier="smart"),
        "Hard disqualifier check",
    )


# ---------------------------------------------------------------------------
# Step 3 -- Soft disqualifier check + fit assessment (single call)
# ---------------------------------------------------------------------------

def check_soft_and_fit(job_text):
    system_prompt = load_prompt("soft_disqualifier")
    soft_criteria = load_profile("soft_disqualifiers")
    resume = load_profile("resume")
    fit_anchors = load_profile("fit_anchors")
    fit_instructions = load_prompt("fit_assessment")

    user_message = (
        f"## Soft Disqualifier Criteria\n\n{soft_criteria}\n\n"
        f"## Resume\n\n{resume}\n\n"
        f"## Candidate Strengths and Known Gaps\n\n{fit_anchors}\n\n"
        f"## Fit Assessment Instructions\n\n{fit_instructions}\n\n"
        f"## Job Posting\n\n{job_text}"
    )
    return ask_json(
        lambda: llm.complete(system_prompt, user_message, tier="smart"),
        "Soft disqualifier and fit assessment",
    )


# ---------------------------------------------------------------------------
# Step 4 -- Effort estimation
# ---------------------------------------------------------------------------

def estimate_effort(job_text):
    system_prompt = load_prompt("effort_estimation")
    rubric = load_profile("effort_rubric")
    user_message = f"## Effort Rubric\n\n{rubric}\n\n## Job Posting\n\n{job_text}"
    return ask_json(
        lambda: llm.complete(system_prompt, user_message, tier="fast"),
        "Effort estimation",
    )


# ---------------------------------------------------------------------------
# Step 5 -- Perplexity company summary
# ---------------------------------------------------------------------------

def extract_company_name(job_text):
    reply = llm.complete(
        "You are a parser. Extract the company name from this job posting. "
        "Return ONLY the company name, nothing else.",
        job_text,
        tier="fast",
    )
    # Chattier models may add a preamble or formatting: keep the first line only.
    first_line = next((ln for ln in reply.splitlines() if ln.strip()), "")
    first_line = re.sub(r"^(the\s+)?company(\s+name)?\s*(is|:)\s*", "", first_line.strip(), flags=re.I)
    name = first_line.strip(" *\"'`.")
    return name[:100] or "Unknown Company"


def get_company_summary(company_name, role_title):
    if not PERPLEXITY_API_KEY:
        return None, "PERPLEXITY_API_KEY not set -- company summary skipped."

    prompt_template = load_prompt("company_summary")
    query = (
        prompt_template
        .replace("{{COMPANY_NAME}}", company_name)
        .replace("{{ROLE_TITLE}}", role_title or "the advertised role")
    )

    try:
        resp = requests.post(
            "https://api.perplexity.ai/chat/completions",
            headers={
                "Authorization": f"Bearer {PERPLEXITY_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": "sonar",
                "messages": [{"role": "user", "content": query}],
            },
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        summary = data["choices"][0]["message"]["content"]
        citations = data.get("citations", [])
        return {"summary": summary, "citations": citations}, None
    except Exception as e:
        return None, f"Perplexity failed ({e}) -- company summary skipped."


# ---------------------------------------------------------------------------
# Step 6 -- Market intelligence CSV
# ---------------------------------------------------------------------------

MARKET_INTEL_FIELDS = [
    "company_name", "role_title", "location", "failure_reason",
    "criterion_code", "criteria_version", "date_captured", "role_seniority",
]


def csv_safe(value):
    """Stop spreadsheet apps from running scraped text as a formula."""
    text = "" if value is None else str(value)
    if text.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + text
    return text


def append_market_intelligence(row_data):
    csv_path = Path("outputs/market_intelligence.csv")
    csv_path.parent.mkdir(exist_ok=True)

    write_header = not csv_path.exists()
    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=MARKET_INTEL_FIELDS)
        if write_header:
            writer.writeheader()
        row = {k: csv_safe(row_data.get(k, "")) for k in MARKET_INTEL_FIELDS}
        row["criteria_version"] = CRITERIA_VERSION
        row["date_captured"] = datetime.now().strftime("%Y-%m-%d")
        writer.writerow(row)


# ---------------------------------------------------------------------------
# Step 7 -- HTML output
# ---------------------------------------------------------------------------

def escape_deep(value):
    """HTML-escape every string inside nested dicts and lists.

    Everything in `results` comes from a model or a web page, so none of it
    is trusted to be safe HTML.
    """
    if isinstance(value, str):
        return escape(value, quote=True)
    if isinstance(value, dict):
        return {k: escape_deep(v) for k, v in value.items()}
    if isinstance(value, list):
        return [escape_deep(v) for v in value]
    return value


def generate_html(results):
    results = escape_deep(results)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")  # seconds: batch runs must not overwrite
    filename = f"outputs/assessment_{timestamp}.html"
    Path("outputs").mkdir(exist_ok=True)

    hard = results.get("hard_disqualifier") or {}
    soft = results.get("soft_disqualifier") or {}
    fit = results.get("fit_assessment") or {}
    effort = results.get("effort") or {}
    company_summary = results.get("company_summary")
    company_name = results.get("company_name") or "Unknown Company"
    role_title = results.get("role_title") or "Unknown Role"

    hard_pass = hard.get("result") == "PASS"
    soft_pass = soft.get("result", "PASS") == "PASS"

    if not hard_pass:
        verdict, verdict_color, verdict_bg = "NO-GO", "#dc2626", "#fef2f2"
    elif not soft_pass:
        verdict, verdict_color, verdict_bg = "JUDGMENT CALL", "#d97706", "#fffbeb"
    else:
        verdict, verdict_color, verdict_bg = "GO", "#16a34a", "#f0fdf4"

    effort_tier = effort.get("tier", "N/A")
    effort_color = {"LOW": "#16a34a", "MEDIUM": "#d97706", "HIGH": "#dc2626"}.get(effort_tier, "#6b7280")

    # Citations: only http(s) URLs become clickable links
    citations_html = ""
    if company_summary and company_summary.get("citations"):
        items = []
        for c in company_summary["citations"]:
            c = str(c)
            if c.lower().startswith(("http://", "https://")):
                items.append(f'<li><a href="{c}" target="_blank" rel="noopener noreferrer">{c}</a></li>')
            else:
                items.append(f"<li>{c}</li>")
        citations_html = "<ul>" + "".join(items) + "</ul>"

    if company_summary and company_summary.get("summary"):
        summary_html = str(company_summary["summary"]).replace("\n", "<br>")
        company_html = f"<p>{summary_html}</p>{citations_html}"
    else:
        company_html = f"<p><em>{results.get('company_summary_error', 'Company summary unavailable.')}</em></p>"

    triggered = soft.get("triggered_criteria", [])
    triggered_html = ("<ul>" + "".join(f"<li>{c}</li>" for c in triggered) + "</ul>") if triggered else ""

    signals = effort.get("signals", [])
    signals_html = ("<ul>" + "".join(f"<li>{s}</li>" for s in signals) + "</ul>") if signals else ""

    hard_status_cls = "pass" if hard_pass else "fail"
    hard_status_txt = "PASS" if hard_pass else "HARD FAIL"
    soft_status_cls = "pass" if soft_pass else "warn"
    soft_status_txt = "PASS" if soft_pass else "SOFT FAIL"

    hard_open = "" if hard_pass else "open"
    soft_open = "open" if (hard_pass and not soft_pass) else ""
    body_open = "open" if hard_pass else ""

    if not hard_pass:
        next_steps_html = (
            "<li>Hard fail logged to market intelligence CSV.</li>"
            "<li>Keep the company on your radar in case your constraints or their requirements change.</li>"
        )
    elif not soft_pass:
        next_steps_html = (
            "<li>Review judgment call framing -- you decide whether to apply.</li>"
            "<li>If applying: address flagged criteria directly in the cover letter.</li>"
            "<li>Allocate time per effort estimate below.</li>"
        )
    else:
        next_steps_html = (
            "<li>Clear to apply -- allocate time per effort estimate.</li>"
            "<li>Use fit assessment to tailor cover letter if required.</li>"
        )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Assessment: {role_title} at {company_name}</title>
<style>
  body {{
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    margin: 0; padding: 24px; background: #f9fafb; color: #111827;
    max-width: 860px; margin-left: auto; margin-right: auto;
  }}
  .header {{
    background: {verdict_bg}; border: 2px solid {verdict_color};
    border-radius: 12px; padding: 24px 32px; margin-bottom: 24px;
  }}
  .verdict {{ font-size: 2rem; font-weight: 700; color: {verdict_color}; margin: 0 0 6px; }}
  .role-info {{ font-size: 1.05rem; color: #374151; }}
  .effort-badge {{
    display: inline-block; background: {effort_color}; color: white;
    padding: 4px 16px; border-radius: 999px; font-weight: 600;
    font-size: 0.9rem; margin-top: 10px;
  }}
  details {{
    background: white; border: 1px solid #e5e7eb;
    border-radius: 8px; margin-bottom: 14px;
  }}
  summary {{
    padding: 14px 20px; font-weight: 600; font-size: 0.95rem;
    cursor: pointer; list-style: none; color: #111827;
  }}
  summary:hover {{ background: #f3f4f6; border-radius: 8px; }}
  .body {{ padding: 0 20px 18px; font-size: 0.95rem; line-height: 1.6; }}
  .pass {{ color: #16a34a; font-weight: 600; }}
  .fail {{ color: #dc2626; font-weight: 600; }}
  .warn {{ color: #d97706; font-weight: 600; }}
  .next-steps {{
    background: #f0f9ff; border: 1px solid #bae6fd;
    border-radius: 8px; padding: 20px 24px; margin-top: 8px;
  }}
  .next-steps h2 {{ margin-top: 0; color: #0369a1; font-size: 1rem; }}
  a {{ color: #2563eb; }}
  ul {{ margin: 8px 0; padding-left: 20px; }}
  li {{ margin-bottom: 4px; }}
  p {{ margin: 6px 0; }}
  .meta {{ font-size: 0.78rem; color: #9ca3af; margin-top: 20px; text-align: right; }}
</style>
</head>
<body>

<div class="header">
  <div class="verdict">{verdict}</div>
  <div class="role-info"><strong>{role_title}</strong> at <strong>{company_name}</strong></div>
  <div class="effort-badge">Effort: {effort_tier} &mdash; {effort.get('time_estimate', 'N/A')}</div>
</div>

<details {hard_open}>
  <summary>Hard Disqualifiers &mdash; <span class="{hard_status_cls}">{hard_status_txt}</span></summary>
  <div class="body">
    <p><strong>Result:</strong> <span class="{hard_status_cls}">{hard.get('result', 'N/A')}</span></p>
    <p><strong>Reason:</strong> {hard.get('reason', 'N/A')}</p>
    {"<p><strong>Criterion:</strong> " + str(hard.get('criterion_code', '')) + "</p>" if not hard_pass else ""}
  </div>
</details>

<details {soft_open}>
  <summary>Soft Disqualifiers &mdash; <span class="{soft_status_cls}">{soft_status_txt}</span></summary>
  <div class="body">
    <p><strong>Result:</strong> <span class="{soft_status_cls}">{soft.get('result', 'N/A')}</span></p>
    {"<p><strong>Triggered criteria:</strong></p>" + triggered_html if triggered else ""}
    {"<p><strong>Framing:</strong> " + str(soft.get('framing', '')) + "</p>" if soft.get('framing') else ""}
  </div>
</details>

<details {body_open}>
  <summary>Fit Assessment</summary>
  <div class="body">
    <p>{fit.get('assessment', 'Not run.')}</p>
  </div>
</details>

<details {body_open}>
  <summary>Effort Estimate &mdash; <span style="color:{effort_color}">{effort_tier}</span></summary>
  <div class="body">
    <p><strong>Estimated time:</strong> {effort.get('time_estimate', 'N/A')}</p>
    <p><strong>Cover letter:</strong> {effort.get('cover_letter', 'N/A')}</p>
    <p><strong>Custom questions:</strong> {effort.get('custom_questions', 'N/A')}</p>
    <p><strong>Resume tweaks:</strong> {effort.get('resume_tweaks', 'N/A')}</p>
    <p><strong>Platform friction:</strong> {effort.get('platform_friction', 'N/A')}</p>
    {"<p><strong>Signals:</strong></p>" + signals_html if signals else ""}
  </div>
</details>

<details {body_open}>
  <summary>Company Summary &mdash; {company_name}</summary>
  <div class="body">
    {company_html}
  </div>
</details>

<div class="next-steps">
  <h2>Recommended Next Steps</h2>
  <ul>{next_steps_html}</ul>
</div>

<p class="meta">Generated {datetime.now().strftime("%Y-%m-%d %H:%M")} &nbsp;|&nbsp; {CRITERIA_VERSION} &nbsp;|&nbsp; {escape(llm.describe())}</p>

</body>
</html>"""

    with open(filename, "w", encoding="utf-8") as f:
        f.write(html)

    return filename


# ---------------------------------------------------------------------------
# Main pipeline
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Assess a job posting against your profile")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--url", help="URL of the job posting (fetched via Jina Reader)")
    group.add_argument("--file", help="Path to a text file containing the job posting")
    group.add_argument("--paste", action="store_true", help="Paste job posting text interactively")
    parser.add_argument("--no-open", action="store_true", help="Don't open the report in a browser")
    args = parser.parse_args()

    check_profile()
    llm.check_config()

    try:
        run_pipeline(args)
    except llm.LLMError as e:
        print(f"\nError: {e}")
        sys.exit(1)


def finish(html_file, args):
    print(f"Report: {html_file}")
    if not args.no_open:
        webbrowser.open(f"file://{os.path.abspath(html_file)}")


def run_pipeline(args):
    # Step 1: Extract job text
    job_text = extract_job_text(args)
    char_count = len(job_text)
    print(f"  {char_count:,} characters extracted.\n")

    results = {}

    # Validate Jina content looks like a job posting (URL fetches only)
    if args.url:
        # Very large fetches (>50k chars) are almost certainly full pages, not postings
        if char_count > 50_000:
            print(
                f"  Jina returned {char_count:,} characters -- likely the full page, not the posting.\n"
                "  Save the posting text to a file and use --file, or use --paste."
            )
            sys.exit(1)
        print("Validating fetched content...")
        if not validate_job_content(job_text):
            print(
                "  Jina returned content that doesn't look like a job posting "
                "(privacy policy, login wall, or empty page).\n"
                "  Save the posting text to a file and use --file, or use --paste."
            )
            sys.exit(1)
        print("  Looks good.\n")

    # Truncate to 15,000 characters to stay within token limits
    if len(job_text) > 15_000:
        job_text = job_text[:15_000]

    # Extract metadata (company name)
    print("Extracting company name...")
    company_name = extract_company_name(job_text)
    results["company_name"] = company_name
    print(f"  Company: {company_name}\n")

    # Step 2: Hard disqualifier check
    print("Step 2/5: Hard disqualifier check...")
    hard_data = check_hard_disqualifiers(job_text)
    results["hard_disqualifier"] = hard_data
    results["role_title"] = hard_data.get("role_title", "")

    if hard_data.get("result") == "HARD_FAIL":
        print(f"\n  HARD FAIL: {hard_data.get('reason')}")
        print(f"  Criterion: {hard_data.get('criterion_code')}")
        append_market_intelligence({
            "company_name": company_name,
            "role_title": hard_data.get("role_title", ""),
            "location": hard_data.get("location", ""),
            "failure_reason": hard_data.get("reason", ""),
            "criterion_code": hard_data.get("criterion_code", ""),
            "role_seniority": hard_data.get("role_seniority", ""),
        })
        print("  Logged to outputs/market_intelligence.csv")
        finish(generate_html(results), args)
        return

    print(f"  PASS: {hard_data.get('reason')}\n")

    # Step 3: Soft disqualifier + fit assessment
    print("Step 3/5: Soft disqualifier check + fit assessment...")
    fit_data = check_soft_and_fit(job_text)

    results["soft_disqualifier"] = {
        "result": fit_data.get("soft_result"),
        "triggered_criteria": fit_data.get("triggered_criteria", []),
        "framing": fit_data.get("framing", ""),
    }
    results["fit_assessment"] = {
        "assessment": fit_data.get("fit_assessment", ""),
    }
    if fit_data.get("role_title"):
        results["role_title"] = fit_data.get("role_title")

    soft_pass = fit_data.get("soft_result") == "PASS"
    if soft_pass:
        print("  Soft disqualifiers: PASS\n")
    else:
        triggered = fit_data.get("triggered_criteria", [])
        print(f"  Soft disqualifiers: SOFT FAIL -- {triggered}")
        print("  (Continuing to full output -- you decide.)\n")

    # Step 4: Effort estimation
    print("Step 4/5: Effort estimation...")
    effort_data = estimate_effort(job_text)
    results["effort"] = effort_data
    print(f"  {effort_data.get('tier')} -- {effort_data.get('time_estimate')}\n")

    # Step 5: Company summary via Perplexity
    print(f"Step 5/5: Company summary for {company_name}...")
    company_data, company_error = get_company_summary(company_name, results.get("role_title", ""))
    results["company_summary"] = company_data
    results["company_summary_error"] = company_error
    if company_error:
        print(f"  {company_error}\n")
    else:
        print("  Done.\n")

    # Step 6: Log soft fail to market intelligence
    if not soft_pass:
        append_market_intelligence({
            "company_name": company_name,
            "role_title": fit_data.get("role_title", ""),
            "location": fit_data.get("location", ""),
            "failure_reason": "; ".join(map(str, fit_data.get("triggered_criteria") or [])),
            "criterion_code": "; ".join(map(str, fit_data.get("triggered_criteria") or [])),
            "role_seniority": fit_data.get("role_seniority", ""),
        })
        print("  Soft fail logged to outputs/market_intelligence.csv\n")

    # Step 7: Generate HTML and open
    print("Assessment complete.")
    finish(generate_html(results), args)


if __name__ == "__main__":
    main()
