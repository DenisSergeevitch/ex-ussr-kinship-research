# Expected-event gaps by person

Use in Step 5 planning and when new facts change the timeline. `source-strategy.md` §12 lists coverage by record topic; this file keeps the person-specific view: which records should exist for a known life and which have not been found or checked.

A gap is a research lead, not proof that a person or event is missing, that a record was created or that it survived. Keep missing facts unknown and never fill a gap with a speculative event.

## Privacy and scope

Apply `privacy-and-safety.md`. Build rows only for people in scope with enough known dates, places and life events. For living and `unknown` people, do not look for records beyond supplied material or authorized scope, and do not put their details into shared reports. Skip intrusive checks.

## Build the table

1. Take each in-scope deceased person with known birth or death dates and places; add others only as the question requires.
2. Derive expected events from the known life, jurisdiction at the event date, estate, occupation or community and period: baptism/birth, marriage(s), confession lists, revision lists and censuses or family lists, military service, employment or education, migration, evacuation, deportation or forced labour, civil acts, death and burial. Choose relevant record types and creators with `source-strategy.md` §12, regional guides and `seed-sources.md`.
3. Compare with `artifact-register.csv`, `claims-register.csv`, `person-register.csv` and `search-log.csv`. A record counts as `FOUND` only when an artifact or claim is opened and registered; a search counts as `NOT-FOUND` only within its logged coverage.
4. Give each row one status (keep these tokens unchanged; localize the rest if needed):

| Status | Meaning |
|---|---|
| `OPEN` | Expected record not yet searched, or a lead not checked; name the next check in the note. |
| `FOUND` | Artifact or claim located; its evidence status is still assessed under `evidence-protocol.md`. |
| `NOT-FOUND` | Searched with stated coverage and no match; bound the negative result. |
| `BLOCKED` | Login, CAPTCHA, access, payment or user action blocks the route; state the blocker and continue elsewhere. |
| `NOT-APPLICABLE` | The record type or creator did not exist for this person, place and period; give the reason. |

5. Prioritize rows that would resolve identity or a relationship edge, then likely findable records with known coverage and close dates or places. Do not create a row for every imaginable document; omit checks without a useful route and note why.

## Template

Save in the case folder as `timeline-gaps.md` (outside the skill). Keep the status column before the reference columns so `OPEN` rows are countable. Use recorded or estimated dates and keep ranges rather than inventing exact dates.

| person_id | person | expected event | date range | place / jurisdiction at event | likely record type / creator | status | search_id / artifact_id / claim_id | note / next check |
|---|---|---|---|---|---|---|---|---|
| P-0001 | Ivan Petrov | baptism | 1898–1900 | ... | parish metric book | OPEN | | Check ... |
| P-0001 | Ivan Petrov | marriage | 1922–1926 | ... | ЗАГС act | FOUND | A-0004; C-0007 | ... |
| P-0002 | Maria Petrova | 1897 census | 1897 | ... | census return | NOT-APPLICABLE | | First general census; family outside the checked set |

## Updating and metric

- After a find, update the relevant rows and add expected events created by new facts (marriage, move, child, death).
- Keep negative results in `search-log.csv` and reference their `search_id` here; see “Negative findings” in `evidence-protocol.md`.
- The count of `OPEN` rows is the usual pass metric in `SKILL.md` (“Iteration goal and check”): recount it after the pass. A pass that finds a record without closing a gap is still not progress on that metric.
- Before delivery, reconcile open rows with the plan and report (Step 11); state found results, covered routes, remaining `OPEN`/`BLOCKED` gaps and limits. Do not publish living people's rows in shared copies.
