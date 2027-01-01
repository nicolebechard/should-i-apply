# Contributing

Thanks for your interest. This is a personal project, maintained on a best-effort basis, so please set your expectations accordingly.

## Issues

Bug reports are welcome. Use the bug report template and include the provider and models from the footer of your report. Never paste a real resume, real criteria, or an API key into an issue: reproduce the problem with the fictional sample profile in `examples/sample_profile/`.

## Pull requests

Pull requests are reviewed when I have time, and I may not accept changes that widen the project's scope. For anything larger than a small fix, open an issue first so we can agree on the approach.

Before you open a pull request:

1. Run the offline tests. Both must pass:
   ```bash
   python tests/check_hardening.py
   python tests/check_llm_and_funnel.py
   ```
2. If you changed anything in `prompts/` or `onboarding/`, run the four sample postings with the sample profile and confirm the verdicts still match `examples/postings/EXPECTED.md`. Say which provider and models you used.
3. Do not add dependencies unless there is no reasonable alternative. The tool handles resumes and API keys, so a small dependency list is a deliberate choice.
4. Make sure no personal data is included: no real names, resumes, companies you applied to, or keys.
