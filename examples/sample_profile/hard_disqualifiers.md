# Hard Disqualifiers
**Criteria version:** criteria_v1
**Logic:** Any posting that meets one or more of these criteria should be flagged as a hard fail, output the specific reason, and logged to the market intelligence file. Do not proceed to fit assessment.

> Sample data for the fictional candidate Sam Rivera. Keep the structure, replace the facts with your own.

---

## How to use this file
Each criterion includes a RULE (the check to run), REASON (why it's a hard fail), and EDGE CASES (situations that require judgment rather than auto-fail). When a posting triggers an edge case, escalate to soft disqualifier handling instead.

Give every criterion a short unique code (L1, R1, ...). The code appears in reports and in the market intelligence log.

---

## LOCATION

### L1: On-site or hybrid required outside the Denver metro area
**RULE:** The role requires regular physical presence in a city other than the Denver, Colorado metro area (Denver, Boulder, Aurora, Lakewood).
**REASON:** Sam is based in Denver with no plans to relocate in the near term.
**PASS:** On-site in Denver. Hybrid in Denver or Boulder.
**FAIL:** On-site or hybrid in Austin, New York, San Francisco, Chicago, or any city outside the Denver metro area.
**TAG:** If the required city is Seattle or Portland, add "Pacific Northwest relocation candidate" to the hard fail reason. This preserves the company for future reference if relocation plans change.
**EDGE CASE:** If the posting says "hybrid" but the required city is unclear, flag as edge case. Do not auto-fail.

### L2: Remote role restricted to a geography that excludes Colorado
**RULE:** The posting explicitly restricts remote work to a geography that does not include Colorado, USA (e.g., "EU only," "Canada only," "UK only," "remote in California, Texas, or New York only," "not available to Colorado residents").
**REASON:** Sam cannot legally work as a remote employee from Colorado for a role that restricts employment to a country or a list of US states she does not live in. A "remote" label does not override a state or country list.
**PASS:** Remote with no geographic restriction. Remote US. Remote North America. Remote Americas. Remote with a US timezone preference. Remote Colorado.
**FAIL:** Remote EU only. Remote UK only. Remote Canada only. Remote within a list of US states that does not include Colorado. Any posting that explicitly excludes Colorado residents.
**EDGE CASE:** If the posting says "remote" with no restriction but lists only non-US offices, flag as edge case. Do not auto-fail.

### L3: Requires relocation with no remote option
**RULE:** The posting explicitly requires relocation to a city outside the United States and does not offer remote work.
**REASON:** Sam is not willing to relocate outside the United States at this time.
**PASS:** Relocation to another US city (note: this will usually be caught by L1; log it for future reference).
**FAIL:** Relocation required to Europe, Canada, APAC, or any non-US location with no remote option.

---

## ROLE TYPE

### R1: Not a marketing role
**RULE:** The role is clearly not a marketing or closely adjacent function (e.g., pure engineering, pure sales, pure finance, pure operations).
**REASON:** Sam is searching for marketing roles specifically.
**PASS:** Lifecycle Marketing Manager, Growth Marketing Manager, Retention Marketing Lead, CRM Marketing Manager, Head of Lifecycle, Director of Growth Marketing, Marketing Operations with a lifecycle focus.
**FAIL:** Software Engineer, Account Executive, Sales Development Representative, Financial Analyst, Customer Support Specialist, Data Engineer.
**EDGE CASE:** "Product Marketing Manager" or "Customer Success Manager" with a heavy lifecycle messaging component. Flag as edge case, do not auto-fail.

---

## LANGUAGE

### LG1: Requires professional proficiency in a language Sam does not have
**RULE:** The posting lists professional fluency in a language other than English as a hard requirement (not "nice to have").
**REASON:** Sam is a native English speaker with conversational Spanish only. A professional fluency requirement in any non-English language is a hard barrier.
**PASS:** English required. English preferred. Multilingual team but English is the working language.
**FAIL:** "Professional fluency in Spanish required." "Native German speaker required." "French fluency required."
**EDGE CASE:** If a language is listed under "nice to have" or "bonus," escalate to soft disqualifier, do not auto-fail.
