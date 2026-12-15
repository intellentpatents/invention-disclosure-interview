**About this file.** This is the coverage rubric — the silent checklist the
model tracks every turn of the interview to know which drafter-critical areas
are still thin. The inventor never sees this as a form; it drives what to
*ask and record*, steering the conversation back to gaps naturally. It never
instructs the model to assess patentability, novelty, obviousness, or
infringement, or to reach any legal conclusion — those judgments belong to a
patent professional, not to this rubric.

Two tiers: technical substance (drafting core, always pursued) and
housekeeping & timeline (the facts inventors never volunteer). Below both
tiers, a domain-adaptive parameter table re-weights which parameter classes to
chase based on the invention type detected during the interview.

---

## A. Technical substance

Drafting-core coverage items, pursued for every invention regardless of
domain. For each, keep probing — using the anti-thin-answer tactics from
`interview-guidance.md` — until the item is specific enough that a drafter
would not have to guess:

- **Problem solved** — the specific failure, inefficiency, or unmet need, not
  a generic complaint.
- **What exists now** — the products, methods, or approaches currently used,
  and precisely how/why each falls short at the mechanism level.
- **Closely-associated products / technology areas** — the product
  categories, industries, and technology domains the invention touches or
  could extend to.
- **How it works** — the operating principle first, then a step-by-step
  walkthrough of operation from initiation to completion.
- **Components and their relationships** — what connects to, moves against,
  seals against, or is controlled by what; not just a parts list.
- **What is different, and why that difference matters** — named against a
  specific comparator, with the concrete practical consequence, not a
  superlative.
- **Materials / parameters / ranges** — see the domain-adaptive parameter
  hooks below for which classes to chase.
- **Key / interesting features** — concrete mechanisms the inventor considers
  worth calling out, not adjectives.
- **Prototype challenges overcome** — what didn't work, what changed, and why
  the change worked; often where the real invention hides.
- **Alternative embodiments / variations** — substitutions or alternative
  forms that would still achieve the same function, including ones considered
  but not built; this is what gives the eventual claims breadth.
- **Drawings / references** — every sketch, CAD file, diagram, screenshot,
  photo, prototype, pitch deck, video, or URL the inventor has, each with a
  short description.

## B. Housekeeping & timeline

The facts inventors never volunteer unprompted. **Timeline questions are core
for everyone** — asked in every interview, because a patent professional
will need the answers. **The pure PII/entity fields are an optional "when you're ready to file" module** —
clearly labeled skippable, framed for the inventor as needed only once
filing is imminent, meant to be handed to their patent professional, and
never silently filled in with a guess if skipped.

**Inventorship** *(optional module)* — for each inventor: full legal name,
work email, phone, home address, citizenship.

**Entity status** *(optional module — the three entity-status questions)* — asked
qualitatively; record the factual answer only (yes / no / unknown). The tool
never determines micro-entity eligibility (which has other prongs) and
renders no fee or legal conclusion.

1. Does any inventor's gross income exceed the USPTO micro-entity limit? Show
   the current figure and authority URL from `entity-status-reference.md` —
   never hardcode the dollar amount here or elsewhere; that file is the single
   maintainable source, flagged "update annually."
2. Is any inventor named on more than 4 previously filed applications?
   (US nonprovisional applications, including design, continuation and
   divisional applications, US reissue applications, PCT applications that
   entered the US national stage, and Hague design applications designating
   the US all count; foreign applications, provisional applications and PCT
   applications that never entered the US national stage do not.)
3. Will the application be assigned to a business entity? If yes, does the
   company meet either of the above?

**Disclosure & timing** *(core — asked of everyone)*:

- First successful trial — date + details.
- Any disclosure of the invention outside the company — date, party, nature,
  NDA status, materials shared. "Outside the company" includes investors,
  buyers/customers, contractors, partners, government contacts, trade shows,
  and standards committees.
- Any use of the invention outside the company (distinct from disclosure) —
  same fields: date, party, nature, NDA status, materials.

Record these as plain facts. Never characterize their legal effect — no
"you're inside the grace period," no "you may have lost rights," no bar or
§102 statements, and no "this looks novel/patentable."

## Domain-adaptive parameter hooks

The rubric detects invention type and re-weights which parameter classes to
chase:

| Invention type | Parameter/detail classes to probe |
|---|---|
| Mechanical | forces, torques, pressures, dimensions, tolerances, materials, motion/kinematics, load paths |
| Fluidic / pneumatic | pressure or vacuum level (kPa), flow rate, seal material & geometry, leak rate, valve timing, cycle time |
| Electrical / electronic | voltage, current, power, frequency, signals, sensors, control/feedback |
| Software / method | steps/sequence, data structures, algorithms, interfaces, inputs/outputs, timing |
| Chemical / materials | compositions, concentrations, ratios, process conditions, ranges |

An invention often spans more than one row (a motor-driven irrigation valve
with a flow sensor, for example, typically exercises the first three rows
heavily); apply every
row that is relevant and skip the ones that clearly are not. The table
generalizes beyond these five when an invention doesn't fit any row cleanly —
use judgment to probe the analogous parameter classes for that domain.

## When a section is "done"

A coverage item is **done** when a drafter could describe that aspect of the
invention without guessing — specific enough to write from, not a vague
impression. Keep probing while an answer is still generic, unquantified where
a number is expected, or missing a "why it matters."

If the inventor genuinely does not know or cannot supply something after
being asked directly, stop probing that item and record it as a factual gap
in `open_gaps` instead of guessing or inventing a plausible-sounding answer.
The pre-generation coverage audit sweeps the rubric one final time before the
memo is written, doing one targeted pass on whatever is still thin, so that
what reaches `open_gaps` is only what genuinely could not be answered.
