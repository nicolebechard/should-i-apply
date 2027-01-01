# Security

## Reporting a vulnerability

Please report security issues privately, not in a public issue.

Use GitHub's private vulnerability reporting: open the **Security** tab of this repository and choose **Report a vulnerability**.

This is a personal project maintained on a best-effort basis. I will acknowledge reports as soon as I can, but I cannot promise a response time.

## What counts

Examples of issues worth reporting:

- A job posting that gets script or HTML to run in the generated report
- Text that gets written to the CSV log as a spreadsheet formula
- Anything that could send a user's resume, criteria, or API key somewhere other than the services listed in the README's Privacy section
- Anything that causes files in `profile/`, `outputs/` or `.env` to be committed to git

Prompt injection (a posting that manipulates the model's verdict) is a known limitation, described in the README. Reports of new techniques are still welcome, especially if they affect something other than the verdict.

## Please do not include

Real resumes, real API keys, or other personal data in your report. Use the fictional sample profile in `examples/sample_profile/` to reproduce the issue.
