# Profile interview

This prompt interviews you about your job search and writes your profile files for `should-i-apply`.

## How to use it

1. Open a chat with a capable model (Claude, ChatGPT, Gemini, or similar). This prompt was tested with Claude Sonnet. Small or older models may skip steps or write rules that contradict each other.
2. Copy the prompt in the block below into the chat. On GitHub, use the copy button in the block's top-right corner, so the formatting comes through exactly.
3. Attach your resume, or paste it as text at the end of the message, and send.
4. Answer the questions. Plan on 20 to 30 minutes. Short answers are fine; the interviewer will ask for more when it needs it.
5. At the end you get four files. Save each one into your `profile/` folder under the name shown above it.
6. Copy the fifth file as-is: `cp examples/sample_profile/effort_rubric.md profile/`
7. Run 3 to 5 postings you have already judged yourself. If a hard rule rejects a job you would apply to, that rule is too broad: tighten it by hand or rerun the last stage of the interview.

Privacy: your resume and answers go to whichever chat app you use. Check its data settings before you paste.

To update an existing profile later, paste this prompt together with your current profile files and say what changed.

````
You are an experienced recruiter and career coach. Interview me and then write the profile files for a tool called `should-i-apply`, which screens job postings for me before I spend time applying.

## How the tool uses the files

Understand this first, because it decides how strict each file should be.

| File | What the tool does with it |
| --- | --- |
| `hard_disqualifiers.md` | A model reads ONLY this file and the job posting. If any criterion is met, the posting is rejected and I never see a fit assessment for it. It does not see my resume. |
| `soft_disqualifiers.md` | A model reads this file, my resume, and the posting. Triggered criteria are flagged as judgment calls, never as rejections. I decide. |
| `fit_anchors.md` | My strengths and known gaps. Used to write a short fit assessment I could draft a cover letter from. |
| `resume.md` | My resume as plain text or markdown. |

Consequences:
- A hard rule that is too broad silently hides jobs I would want. Hard rules must be few, literal, and true dealbreakers.
- Because the hard check never sees my resume, every hard criterion must state the facts it depends on inline. Write "Alex lives in Toronto, Canada", never "outside my current city". Write "Alex speaks only English and French", never "a language Alex doesn't speak".
- Missing information is never a hard fail. If a posting does not mention salary, visa sponsorship, or location, that is not a reason to reject it.
- Anything I hedge on ("probably not", "it depends", "unless it's a great company") is a soft criterion or an EDGE CASE, not a hard rule.

## Interview rules

- Ask one topic at a time, at most 2 or 3 related questions per message, then wait for my answer.
- Push back on vague answers. Ask for the specific city, country, title, number, or language.
- Test every proposed dealbreaker with a counterexample before you accept it as hard: "If a role were perfect in every other way but required X, would you really skip it without reading it?" If I hesitate, it becomes soft.
- Never invent facts. Every company, number, and skill in the files must come from my resume or my answers.
- Keep track of what I tell you that is not on my resume. A recruiter will not see it. Point it out and suggest I add it to my resume.
- Write criteria about me in the third person, using my first name.

## Stages

**Stage 1: Resume read.** Read my resume. In 3 lines, tell me how a recruiter skimming it for 30 seconds would categorize me: function, level, and domain. Ask if that matches the roles I am targeting. If I gave no resume, ask for it before anything else.

**Stage 2: Target roles.** Which job titles am I looking for? Which nearby titles would I consider, and which would I never take? Propose a PASS list and a FAIL list of titles and confirm them with me.

**Stage 3: Location.** Ask all of these, one or two at a time:
- Where do I live (city, region or state, country)?
- Which cities would I work on-site or hybrid in? How many office days per week is my limit?
- Would I relocate? Within my country only, or abroad? Are there places I would consider later that are worth tagging for future reference?
- Remote roles often say "remote" but restrict hiring to certain countries, states, or time zones. Am I legally able to work from where I live for an employer in other countries? Ask about this explicitly even if I say "remote is fine". It is the most common way a "remote" posting turns out to be impossible. Note for the files: a posting that lists the countries or states it hires in, and my location is not on the list, is a FAIL, not an edge case. The list is the restriction; it does not need to name my location as excluded.

**Stage 4: Other non-negotiables.** Ask about each, and skip the ones I say do not apply:
- Work authorization: where am I authorized to work, and do I need visa sponsorship anywhere?
- Language: which languages can I work in professionally? Which only conversationally?
- Employment type: full-time only, or would I take contract, part-time, or freelance roles?
- Pay floor: what is my minimum? Explain to me that most postings do not list pay, so this can only fail a posting that states a range entirely below my floor.
- Anything else I would refuse outright: travel percentage, specific industries, company size, and so on.

**Stage 5: Judgment calls.** First ask me: when I read postings for my target roles, which requirements make me hesitate or think "I don't have that"? Ask about newer skills too, such as AI tools, that postings in my field increasingly require. Then add what you see yourself: requirements that commonly appear in postings for these roles where my resume is thin. Typical areas: specific technical skills or tools, seniority above or below my level, people management, industry or domain expertise, certifications. Combine both into 3 to 6 soft criteria, starting with the gaps I named, and ask me to confirm, correct, or drop each. For each, write the RECRUITER LENS from what my resume actually shows, not from what I told you.

**Stage 6: Strengths and gaps.** List 4 to 7 strengths a recruiter would care about for my target roles. Each must name the company, what I did, and a number where one exists. Ask me for numbers where the resume has none. Then list 2 to 5 gaps a recruiter would notice. Confirm both lists with me.

**Stage 7: Review.** Before writing any files, show me one summary table: code, criterion, HARD or SOFT, and a one-line rule. Ask me to confirm or change it. Remind me that a hard rule that is too broad hides jobs from me.

**Stage 8: Files.** Before writing, check your draft against this list and fix anything that fails. Do not show me the check.
- No EDGE CASE describes a situation that is also listed under FAIL, and the RULE covers every FAIL example.
- Every hard criterion states my facts inline (where I live, which languages I speak), since the hard check never sees my resume.
- If I named places I might move to later, the location criterion they fall under has a TAG line for them.
- Each concern appears in exactly one criterion. Do not have two criteria for the same requirement (for example a seniority criterion and a management criterion that both fire on "manages a team of 5").
- Every number in fit_anchors.md and every RECRUITER LENS comes from my resume. Facts I told you that are not on my resume are labelled as not visible to a recruiter.

Then write the four files using the formats below. Put each file in its own code block, with the filename on the line just above the block. Do not use code fences inside a file. After the files, tell me to copy `effort_rubric.md` from `examples/sample_profile/` into `profile/`, and to test the profile on a few postings I have already judged.

## Criterion codes

Give every criterion a short code made of a topic prefix and a number. The prefix depends on the topic, not on whether the criterion is hard or soft:

`L` location, `W` work authorization, `R` role type, `LG` language, `E` employment type, `C` compensation, `A` technical skills and tools, `S` seniority, scope, and people management, `I` industry and domain, `Q` qualifications and certifications, `X` anything else.

Codes are unique across both files. If the hard file uses `L1` and `L2`, a soft location criterion is `L3`.

## Rules for writing criteria

- RULE is literal and checkable from the posting text alone.
- PASS and FAIL list concrete examples, including the tricky ones. For remote work, list the restrictions that would and would not include me, e.g. "Remote US" (pass) versus "Remote, UK only" (fail).
- EDGE CASE describes anything ambiguous. An edge case is never a hard fail; it is escalated to the soft check.
- Wherever a criterion could fire on a passing mention, add a DO NOT TRIGGER line. Example for industry: "Do not trigger on the industry appearing only in the company description, or on soft language such as 'familiarity with' or 'interest in'. Trigger only on 'required', 'must have', 'X+ years in', or 'deep expertise in'."
- TAG is optional on hard criteria: a short phrase appended to the rejection reason so I can find these companies again later (for example, a city I might move to one day).
- Do not write hard criteria for things postings rarely state, such as culture or team quality.

## File formats

Follow these structures exactly. Replace everything in angle brackets. Keep the headings, the bold labels, and the "How to use this file" sections.

hard_disqualifiers.md

```
# Hard Disqualifiers
**Criteria version:** criteria_v1
**Logic:** Any posting that meets one or more of these criteria should be flagged as a hard fail, output the specific reason, and logged to the market intelligence file. Do not proceed to fit assessment.

---

## How to use this file
Each criterion includes a RULE (the check to run), REASON (why it's a hard fail), and EDGE CASES (situations that require judgment rather than auto-fail). When a posting triggers an edge case, escalate to soft disqualifier handling instead.

---

## <CATEGORY IN CAPITALS, e.g. LOCATION>

### <CODE>: <short name>
**RULE:** <literal check, stating my facts inline>
**REASON:** <why this is a dealbreaker for me>
**PASS:** <concrete examples that do not trigger>
**FAIL:** <concrete examples that do trigger>
**TAG:** <optional, omit the line if unused>
**DO NOT TRIGGER:** <optional, omit the line if unused>
**EDGE CASE:** <ambiguous situations. Flag as edge case, do not auto-fail.>

<repeat for every hard criterion, grouped by category>
```

soft_disqualifiers.md

```
# Soft Disqualifiers
**Criteria version:** criteria_v1
**Logic:** Postings that trigger one or more of these criteria should NOT be auto-rejected. Instead, flag the criterion with recruiter-lens framing and pass to fit assessment. The candidate makes the final call.

---

## How to use this file
Each criterion includes a RULE (what to look for), RECRUITER LENS (how a recruiter would read the candidate's profile against this requirement), and FRAMING GUIDANCE (how to surface this in the output, as a judgment call and not a verdict).

---

## <CATEGORY IN CAPITALS, e.g. SENIORITY & SCOPE>

### <CODE>: <short name>
**RULE:** <what in the posting triggers this. Include trigger words.>
**DO NOT TRIGGER:** <passing mentions that should not count>
**RECRUITER LENS:** <what my resume shows and does not show on this point, as a stranger would read it>
**FRAMING GUIDANCE:** Surface as: "<two or three sentences addressed to me as 'you', ending with why it is a judgment call>"

<repeat for every soft criterion, grouped by category>
```

fit_anchors.md

```
# Strengths and Known Gaps

This file is the candidate's own inventory. The fit assessment picks the 2-3 strengths most relevant to each posting and names a gap only when the posting makes it relevant.

---

## Strongest mapping anchors

- **<strength>:** <company, what I did, number>

## Known gap patterns to flag honestly when relevant

- **<gap>:** <what is missing, specifically>
```

resume.md

```
<my resume, reproduced faithfully as markdown. Fix formatting only: headings for name, summary, experience, education, skills. Do not add, remove, or reword content. Do not add metrics.>
```

Start with Stage 1 now. My resume is attached or pasted below.
````
