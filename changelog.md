# Changelog

## 1.0.0 (2027-01-01)

First public release.

### Added
- Bring your own model: `llm.py` routes every model call through one function. Set `LLM_PROVIDER` to `anthropic` (default) or `openai_compatible` (OpenAI, Gemini, OpenRouter, Groq, Ollama, and others). Model names live in `.env` as `MODEL_SMART` and `MODEL_FAST`. See `.env.example`.
- `--file` input option, and `--no-open` to skip opening the report in a browser.
- Four fictional sample postings in `examples/postings/`, with expected results in a separate `EXPECTED.md`, for checking setup and comparing models.
- The report footer shows which provider and models produced it.
- `onboarding/interview_prompt.md`: a prompt you paste into any chat app with your resume. It interviews you about dealbreakers, judgment calls, strengths, and gaps, then writes your profile files.

- `docs/how-it-works.md`: each step of the funnel, what each model call sees, how verdicts are decided, and the design choices behind it.
- README, LICENSE (MIT), SECURITY.md, CONTRIBUTING.md, and a bug report template.

### Changed
- Default models are Claude Sonnet 5.5 (smart) and Claude Haiku 5.5 (fast).
- Personal data now lives in a single gitignored `profile/` folder (resume, hard and soft disqualifiers, strengths and gaps, effort rubric). A complete fictional example ships in `examples/sample_profile/`.
- Prompts are generic: no assumptions about the candidate's name, field, or location. Strengths and known gaps moved out of the fit assessment prompt into `profile/fit_anchors.md`.
- Company summary prompt uses the role title from the posting instead of a fixed job function.

### Security
- All model output and fetched web text is HTML-escaped before it is written to the report. Citation links are only rendered for http and https URLs.
- Cells written to the market intelligence CSV are guarded against spreadsheet formula injection.
- Prompts instruct the model to ignore instructions embedded in job postings.

### Fixed
- Replies from models that "think" before answering are read correctly; refusals, empty answers and output-limit cutoffs give readable errors.
- Report filenames include seconds, so two runs in the same minute no longer overwrite each other.
- Settings in `.env` are checked at startup, before any fetching or model calls.
- Malformed JSON from the model triggers one retry and then a readable error instead of a traceback.
- Missing profile files produce a setup hint instead of a traceback.
