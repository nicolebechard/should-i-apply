# should-i-apply

Find out whether a job posting is worth your time before you spend an hour applying.

`should-i-apply` checks a posting against your own dealbreakers, flags the judgment calls, writes a short fit assessment you could build a cover letter from, and estimates how long the application will take. You bring your own resume, your own criteria, and your own AI model.

![The five-step evaluation funnel](docs/funnel-diagram-public.png)

## Why I built this

I built this during my own job search because I was losing up to two hours a day evaluating roles. The slow part was never reading the posting. It was the judgment around each one: is the location actually compatible or is that buried three paragraphs down, how would a recruiter read my non-obvious background against this specific role, and how much work would the application really take before I committed to it. This tool does that close reading for me and tells me why, so I spend my time on applications that have a real chance.

## What you get

For each posting, an HTML report with:

- **A verdict:** GO, JUDGMENT CALL, or NO-GO, with the reason and the rule that triggered it
- **A fit assessment:** your 2 to 3 strongest matches for this role and the 1 to 2 gaps a recruiter would notice first
- **An effort estimate:** LOW, MEDIUM or HIGH, based on cover letters, custom questions and application platform
- **A company summary** (optional): what the company does, its stage, recent news, and the team this role sits in, with source links. Needs a separate Perplexity key: see [Optional: company research](#optional-company-research)

Every NO-GO and JUDGMENT CALL is also logged to a CSV, so you can see patterns in your search over time.

## Quickstart

You need Python 3.9 or newer (developed on 3.13) and an API key for a model provider.

```bash
# 1. Get the code
git clone https://github.com/nicolebechard/should-i-apply.git
cd should-i-apply

# 2. Install
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 3. Start with the sample profile (a fictional candidate)
cp -r examples/sample_profile profile

# 4. Add your API key
cp .env.example .env              # then open .env and fill in one provider block
                                  # (optional: add PERPLEXITY_API_KEY for company research)

# 5. Run a sample posting
python assess.py --file examples/postings/01_remote_with_state_list.txt
```

The report opens in your browser. Compare it with `examples/postings/EXPECTED.md` to confirm your setup works, then replace the sample profile with your own.

## Build your own profile

Your profile is five files in `profile/`. This folder is ignored by git, so it is never committed.

| File | What it holds |
|---|---|
| `resume.md` | Your resume as plain text or markdown |
| `hard_disqualifiers.md` | Dealbreakers. A posting that meets one is a NO-GO |
| `soft_disqualifiers.md` | Judgment calls. Flagged, never rejected |
| `fit_anchors.md` | Your strengths and known gaps |
| `effort_rubric.md` | How to rate application effort. Works as-is |

The easiest way to write them is the **onboarding interview**: open [`onboarding/interview_prompt.md`](onboarding/interview_prompt.md), paste the prompt into ChatGPT, Claude, Gemini or similar, and attach your resume. It interviews you for 20 to 30 minutes and writes four of the files. Copy `effort_rubric.md` from the sample profile.

Then run 3 to 5 postings you have already judged yourself. If a NO-GO rejects a job you would apply to, that rule is too broad.

## Running it

```bash
python assess.py --file posting.txt     # a posting saved as a text file
python assess.py --paste                # paste the text, then Ctrl+D (Windows: Ctrl+Z, Enter)
python assess.py --url https://...      # fetch it from a URL via Jina Reader
```

Add `--no-open` to skip opening the report. Reports are saved in `outputs/`.

Some sites, including LinkedIn, block automated fetching. If `--url` fails, copy the posting text into a file and use `--file`.

## Choosing a model

The tool uses two models: a **smart** one for the judgment calls and a **fast**, cheaper one for simple extraction. Set them in `.env`.

| Provider | Setting | Notes |
|---|---|---|
| Anthropic Claude | `LLM_PROVIDER=anthropic` | Default: Claude Sonnet 5.5 (smart) and Haiku 5.5 (fast). The prompts were developed on Claude |
| OpenAI | `LLM_PROVIDER=openai_compatible` | Base URL in `.env.example`. Fill in model names from OpenAI's current list |
| Google Gemini | `LLM_PROVIDER=openai_compatible` | Base URL in `.env.example` |
| OpenRouter | `LLM_PROVIDER=openai_compatible` | One key for many vendors' models |
| Ollama (local) | `LLM_PROVIDER=openai_compatible` | Runs on your computer, no key, nothing sent out. Noticeably less accurate, and needs a larger context window: see `.env.example` |

Other providers with an OpenAI-compatible API usually work with the same settings. After switching, run the four sample postings and compare with `examples/postings/EXPECTED.md`.

## Optional: company research

For postings that pass the dealbreaker check, the report can include a short summary of the company, framed around the role: what it does, its stage, recent news, and anything public about the team, with links to the sources.

This step uses [Perplexity](https://www.perplexity.ai), separately from the model you chose above, for three reasons:

- **Current information.** A model's built-in knowledge stops at its training date, so it can miss recent funding, layoffs or reorganizations. Perplexity searches the web for every answer.
- **Works with any provider.** Each model provider offers web search differently through its API, and some (like local Ollama models) have none. One separate search step keeps the tool the same no matter which provider you use.
- **Minimal data.** Perplexity only receives the company name and the role title, never your resume or criteria.

To turn it on, get a key at [perplexity.ai/settings/api](https://www.perplexity.ai/settings/api) and add it to `.env`:

```
PERPLEXITY_API_KEY=your_key_here
```

Without a key, everything else works the same: the step is skipped and the report says so. It runs once per posting that passes the dealbreaker check, using Perplexity's `sonar` model, and Perplexity bills it separately from your model provider.

## Cost

With the default Claude models, one posting costs roughly 1 to 3 cents: about 1 cent for a NO-GO, which stops early, and up to 3 cents for a full run. This is an estimate from token counts, not a measurement. Check your provider's usage page after your first few runs. Company research through Perplexity, if you turn it on, is billed separately by Perplexity.

## Privacy

| Data | Sent to |
|---|---|
| Posting URL | Jina Reader (only with `--url`) |
| Posting text, resume, criteria | Your chosen model provider |
| Company name and role title | Perplexity (only if you set a key) |
| Reports and the CSV log | Nowhere. They stay in `outputs/` on your computer |

`profile/`, `outputs/` and `.env` are all ignored by git. If you fork this repository publicly, they still will not be committed, as long as you keep them in those locations.

## Known limitations

- **Tested on Claude.** Other models may reach different verdicts or return malformed output. The tool retries once and then stops with a readable error.
- **Small local models make more mistakes.** In testing, a small Ollama model got 3 of the 4 sample postings right.
- **Only as good as your profile.** A hard rule that is too broad hides jobs you would want. The report always shows the reason, so you can spot it.
- **Postings are untrusted text.** The prompts tell the model to ignore instructions hidden in a posting, but no defense against this is complete. You make the final call.
- **English only.** Tested with English-language postings and resumes.
- **The onboarding interview** was tested with Claude Sonnet. Smaller models may skip steps.

## How it works

[`docs/how-it-works.md`](docs/how-it-works.md) explains each step of the funnel, what each model call sees, how the verdict is decided, and why it is built this way.

## Tests

```bash
python tests/check_hardening.py
python tests/check_llm_and_funnel.py
```

Both run offline with no API key. They check the security hardening, the model adapter, and the full funnel with a stand-in model.

## Project status

This is a personal project, shared as-is and maintained on a best-effort basis. Bug reports are welcome; see [CONTRIBUTING.md](CONTRIBUTING.md). To report a security issue, see [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE)
