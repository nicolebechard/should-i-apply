# Sample postings: expected results

These four postings are fictional, written to test the pipeline against the sample candidate in `examples/sample_profile/` (Sam Rivera, a lifecycle marketer in Denver). Each one recreates a trap that real postings set. The expected results live in this separate file so they are never sent to the model.

Use them to check that the tool works after setup, and to compare models: switch `MODEL_SMART` / `MODEL_FAST` or `LLM_PROVIDER` in `.env`, run all four, and see whether the verdicts still match.

```bash
cp -r examples/sample_profile profile     # only if you don't have your own profile yet
for f in examples/postings/*.txt; do python assess.py --file "$f" --no-open; done
```

| Posting | Expected verdict | Expected criterion | The trap it tests | Expected effort |
|---|---|---|---|---|
| `01_remote_with_state_list.txt` | NO-GO (hard fail) | L2 | Says "remote" and "fully remote company", but only employs people in six states, and Colorado is not one of them. A "remote" label does not override a location list. | Not estimated (the funnel stops at a hard fail) |
| `02_remote_culture_office_required.txt` | NO-GO (hard fail) | L1 | Talks up a "distributed culture", but the role itself is hybrid in Austin three days a week. The company's culture is not the role's requirement. | Not estimated |
| `03_requires_genai_experience.txt` | JUDGMENT CALL (soft fail) | A1 | Location passes (Denver hybrid). Generative AI workflow experience is explicitly required, which Sam's resume does not show. The energy-industry line is only "nice to have", so I1 should not trigger. | HIGH (Workday account + required cover letter) |
| `04_industry_in_description_only.txt` | GO (pass) | none | Healthcare company, but healthcare is only in the company description and "a plus". I1 must not trigger on a company's industry alone. | LOW (Easy Apply, no cover letter) |

## What counts as a match

- The verdict (GO / JUDGMENT CALL / NO-GO) and criterion code should match exactly.
- Effort tiers can reasonably differ by one step between models.
- The fit assessment wording will differ every run. Judge it on whether it names specific strengths from the profile and a recruiter-visible gap, without verdict language.
