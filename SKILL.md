---
name: ex-ussr-kinship-research
description: Research family history and test kinship claims in the former USSR, USSR and Russian Empire. Use personal records, parish registers, civil, military, migration, deportation and repression records, and unindexed scans to distinguish namesakes, build evidence chains and report findings. Read existing trees as leads and export source-cited GEDCOM on request. Reply in the user's language. Excludes tracking living people, finding current contacts or addresses, accessing closed records, bypassing protections and asserting biological kinship without independent confirmation.
compatibility: Works with Codex, Claude Code and other Agent Skills runtimes. An in-app browser or web search, PDF/DOCX/image reading and file creation are useful. Use available search, catalogues/APIs and local materials. If one tool is unavailable, continue other checks.
metadata:
  version: "1.75.0"
  language: "en"
  reply_language: "user"
  region: "ex-USSR"
---

# Purpose

Establish or refute relationships through reproducible research. Record each artifact's provenance, distinguish the record from its interpretation, account for historical boundaries and name variants, and grade conclusions by strength of evidence.

For parish-book discovery, supplied-page reading or register searches, match the scope to the request. Open `references/metric-books-scans.md` to select books, investigate gaps and read scans. An extract or search results with locators and qualifications can answer a narrow question.

# Language

1. **Reply in the language of the user's latest message**, unless they explicitly request another language.
2. Quote records in their original script and spelling, including historical orthography. Add a translation in the user's language when needed.
3. Fill templates in `assets/` in the user's language. Localize headings, explanations and all reader-facing report text. Keep CSV column names, identifiers such as `person_id`, `claim_id` and `artifact_id`, and machine statuses such as `single-source` and `corroborated` unchanged.
4. Search in the source language, e.g. Russian, Ukrainian, Polish, Romanian, German or Yiddish.
5. Record the output language in `case-intake.yaml` under `requested_output_language`. The default, `auto`, follows the user's language.

# Skill updates

Once at the start of research, check the [canonical repository](https://github.com/DenisSergeevitch/ex-ussr-kinship-research) for updates. If one exists, notify the user in their language and ask whether to update. With consent, their agent performs the update using its usual tools. Pending a reply or after a decline, continue with the current version without repeating the offer each cycle.

# Autonomous research

Work independently through a long session, for hours if useful. Do not ask whether to continue after each stage.

1. Ask necessary clarifications once by message or nonblocking tool. Immediately work with known facts, marking unknowns and hypotheses. An unanswered question does not block research.
2. Choose the next queued check, find and read the source, save the artifact and provenance, update claims and log, then choose the next useful step. Repeat a search only on new grounds.
3. For CAPTCHA or login, follow sections 5–5a of `references/browser-and-captcha.md`. When user action is necessary, open the relevant tab if possible and leave that step pending. Continue with other sources, name variants, family branches and material already obtained.
4. Save findings in the registers and remaining checks and blockers in the existing case plan, e.g. `research-state.md`. Avoid copying register contents into the plan. Resume at the next useful step.
5. Continue while useful in-scope checks are available. Stop when the question and agreed scope are covered, available routes are exhausted, the user stops the work, or an environment limit intervenes. Before a forced stop, save progress and results. A single inaccessible site or missing reply leaves other work available.

Reuse working browser pages and close your unused tabs after each check or batch. Before final delivery or early termination, run the working-tab check in `references/browser-and-captcha.md` if you still control the browser.

After an interruption, resume from current registers and user decisions using the resumption section of `references/research-coordination.md`. For corrections and membership of the connected family tree, use `references/evidence-protocol.md`.

When several researchers share a case or administration grows faster than useful results, consult `references/research-coordination.md` for write coordination, handoffs and proportionate processing. These conditional procedures do not require extra agents or a change of storage.

# Trees, GEDCOM and connected MCP tools

- **Trees & GEDCOM:** Preserve any supplied tree and assess it as leads (`references/source-strategy.md` §7). To build or export a tree, open `references/gedcom.md` and produce a local `.ged` (default UTF-8 GEDCOM 5.5.1, or the version requested or supported by the chosen software, e.g. GEDCOM 7, with citations and statuses; keep registers, log and unresolved alternatives in the case). The user chooses the software and destination; installing apps, configuring MCP and automatic external sync are outside scope. An available connection neither selects an app/destination nor authorizes writes.
- **FamilySearch MCP:** When available, use applicable task-scoped tools under `references/familysearch-mcp.md`. Verify account, environment and actual capabilities; distinguish structured reads, authorized tree writes and unindexed scan browsing. Reuse existing authorization. Connection neither extends access nor proves quality; without it use browser and local files.

# Essential rules

1. Treat new material as an **artifact**. Assess provenance, legibility, directness and independence before using its claims in a conclusion.
2. Copies, mirrors, indexes and retellings of one record share an `independence_group` and cannot independently corroborate one another.
3. A relationship needs at least two independent evidence chains for `corroborated`. Even a strong primary record remains `single-source` until independently corroborated.
4. Keep separate `person_id` values for namesakes until identity is resolved. A full name, age or locality alone cannot justify merging.
5. Keep original spellings of names, dates and places. Label normalized forms separately as research forms.
6. Record contradictions alongside conclusions and retain alternative hypotheses.
7. Minimize living people's data. Do not seek or publish current addresses, phones, personal accounts, identity documents, minors' information or other details unnecessary for the historical question.
8. Obtain explicit permission before uploading user documents, DNA data or photos to third parties.
9. Respect access controls and rate limits. One CAPTCHA attempt through the agent's ordinary in-app browser interface is permissible only if the source, tools, environment and user restrictions allow it. The user signs in. For the attempt, tabs and handoff see sections 5–5a of `references/browser-and-captcha.md`; for delegated searches and viewing in a user-provided session see section 5d. Source and tool restrictions still apply.
10. A search miss cannot establish that a person or event did not exist.
11. Leave missing facts unknown and attribute family recollections as testimony. When useful available checks are exhausted, save findings and open questions. Repeat searches only on new grounds.

# Workflow

Return to earlier steps as findings warrant. Scripts help manage the case. When a tool is unavailable, complete the feasible work with the agent's other tools.

## Step 1. Define the question and scope

1. Derive a working goal from the request. For a broad question, start with the best-established branch and expand from findings.
2. Record known names and spellings, approximate dates, places, occupations, relatives and migrations. Include denomination or community where relevant to archive searches.
3. Mark people who may be living. Record the user's stated relationship, consent or other lawful and nonintrusive basis. Before planning an interview, DNA test or request on someone's behalf, check `living_status` and existing case material. If `unknown`, keep the status and plan conditionally under the rules for potentially living people. If the answer determines an action and is missing, ask one focused question under Autonomous research, point 1. Meanwhile pursue available work and useful alternatives.
4. Apply supplied restrictions. Empty template fields do not require a questionnaire. Independently search, read, analyze locally and preserve available historical material within scope. Reuse existing permissions.
5. Preserve original input files and work on copies.
6. Ask once in the user's language, “What materials about this family do you already have?” Skip the question if materials were already described or attached. Record the answer in `input_materials` and earlier investigations in `prior_family_research`. While waiting, mark the pending answer in `notes` and search from known facts.

Use `assets/case-intake.template.yaml` and consult `references/privacy-and-safety.md` for detailed boundaries.

## Step 2. Initialize the case and registers

Continue an existing case without reinitializing. For a new case choose a separate directory outside the skill, e.g. under `~/kinship-cases/`.

Resolve `scripts/…` and `references/…` against the installed skill directory. Keep case paths rooted in the separate case directory. In examples, replace the quoted paths with your own. Use Python 3.8+ (`python3` on macOS or Linux, `py -3` or `python` on Windows).

```bash
python3 "/path/to/installed-skill/scripts/init_case.py" --case-dir "/path/to/case" --research-question "<question>" --subject-label "<principal person>"
```

Fill these as research progresses. Keep unknowns explicit.

- `case-intake.yaml` — question, scope, inputs and restrictions.
- `person-register.csv` — separate identity candidates.
- `artifact-register.csv` — each document, web result, image or record.
- `claims-register.csv` — testable claims from artifacts.
- `relationship-register.csv` — proposed links between `person_id` values.
- `search-log.csv` — queries, filters, failures, CAPTCHA and next steps. For a search without specific people, leave `target_person_ids` blank and describe the scope in `research_goal` and `filters`.
- Existing working plan, e.g. `research-state.md` — outstanding checks and blockers. An optional template is in `assets/`.
- `final-report.md` — working research text from the optional template.
- `report.html` — standalone final report, created as results take shape (step 12).
- `photos/` — photographs and their descriptions in `README.md` (step 6a).
- `report.pdf` — optional export only on explicit request (step 12).

For joins across large registers or several cases, use the optional local [SQLite snapshot](references/register-sqlite.md). Edit the CSV registers and rebuild the snapshot after changes.

Optionally append register rows with the helper below when shared ID allocation and reference checks are useful. Ordinary agent tools can also maintain the CSVs under the existing write coordination. It accepts artifact, claim, person, relationship or search rows, shares the lock with `register_search.py`, assigns IDs and checks references and declared group backing. Unassessed artifacts may keep an empty group and default to `lead-only`; pending claim references are reported. These checks do not assess evidence or raise status. Use step 10 for the audit.

```bash
python3 "/path/to/installed-skill/scripts/register_add.py" --case-dir "/path/to/case" --register artifact --json "/path/to/new-artifact.json"
```

Hash a local artifact with:

```bash
python3 "/path/to/installed-skill/scripts/hash_artifact.py" "/path/to/file"
```

## Step 3. Examine supplied materials

For significant research questions, reconcile relevant supplied source links and named platforms with actual checks at the first pass, not just on resumption. Use the existing plan/log and the source-coverage guidance in `references/research-coordination.md`; carry unfinished routes forward while doing available work.

1. Extract text, tables, captions, stamps, entry numbers, archival references and annotations on the reverse.
2. Record the scan page, region and legibility. Mark unreadable text as `[illegible]` and conjectures as `[tentative: ...]` in the output language (Russian: `[неразборчиво]`, `[предположительно: ...]`).
3. Preserve `names_as_written`, `place_as_written` and the original date. Never silently correct names, dates or geography.
4. Assign each item an `artifact_id` and record provenance, acquisition date, local path or URL, original/copy type, legibility and `independence_group`.
5. Give material claims separate `claim_id` values so sources and contradictions can be checked.

Use `references/evidence-protocol.md` for assessment. If a tree and research notes disagree on a material link, compare under section 7 of `references/source-strategy.md`, preserving originals and the history of conclusions.

## Step 4. Model historical geography and names

1. Determine jurisdiction **at the event date** as well as today's country.
2. Identify the jurisdiction levels needed for the search and their successor archives. Track plausible alternatives until catalogues and records resolve them.
3. List historical and current place-names, languages and scripts.
4. Record the source calendar and label conversions explicitly.
5. Build name variants from the original spelling, pre-reform orthography, local language, Cyrillic/Latin script, patronymic, surname endings, Russification and familiar forms.
6. Translations and similar sounds need other identifiers before names can be equated.
7. Select variants relevant to language, place and period. Expand when coverage or findings justify it. Consider е/ё, -ев/-ов/-ёв, full, contracted and missing patronymics (Данилович/Даниилович), gendered endings (-ова/-ов, -ская/-ский, -ина/-ин), and **maiden and all married surnames**. Include Polish, Yiddish, German, Romanian and Latin spellings and ecclesiastical or familiar forms such as Евдокия/Авдотья, Иоанн/Иван and Мордух/Мордко/Марк.
8. In exact-field searches test justified combinations of given name, patronymic and surname. Keep patronymic variants and historically confused names as separate search hypotheses (section 4 of `references/ex-ussr-locale-guide.md`).

Consult `references/ex-ussr-locale-guide.md` for boundary, language or script shifts and ambiguous or distorted places (§1: test against multiple entries in the same archival unit, not phonetics alone). For migration, distinguish dated places and record roles under §8. Open the relevant regional or thematic guide from the Reference map below.

## Step 5. Plan the search

1. Work backward from the most recent reliably established event, one link at a time. Test origin against records. Burial place alone cannot establish it. For 20th-century urban lives, a known employer or residence can point to the next source.
2. For each gap select a record type, e.g. civil or parish register, confession list, revision list, household or house register, census, military, evacuation, repression or migration record, address directory, obituary or cemetery record.
3. Select sources by question, coverage and access. Follow index or family-page leads to the cited original and assess the evidence there.
4. Record material hypotheses and the checks that could distinguish them as they arise.
5. Construct queries using name variants, places, year ranges, relatives, occupation, military unit and archival reference.
6. Plan by question, place and period using section 12 of `references/source-strategy.md` and relevant catalogue entries. For complex life courses, optionally organize record gaps in the existing plan under §2. Log searches actually performed and their limits. Keep outstanding useful checks in the plan.
7. For biographical and family research, check family publications and photos where useful. Scope narrow questions accordingly.
8. For a female line obscured by surname changes, follow the gravestone → candidate relative → military record route (section 4 of `references/field-lessons.md`). For Soviet civilian lives, check employment, awards and evacuation records at the event location (section 9). Regional examples can apply elsewhere in the former USSR. If a child's surname or patronymic conflicts with the father named in family accounts, keep alternatives separate and test under section 10.

Use `references/source-strategy.md` (§2 for unknown-parent and candidate-family bridging: reuse supplied records/local indexes, treat search hits and named participants as leads until verified against source and identity, and pursue a distinguishing record) and targeted heading/row searches in `references/seed-sources.md` (include relevant trailing sections, read matching rows in full, verify currency/provenance). For historical Belarus or Ukraine, `references/regional-source-routes.md` points to relevant catalogue rows scattered across regional, general and thematic sections. Select unindexed-scan, access and institutional guides from `# Reference map`.

## Step 6. Search with available tools

Use web search, catalogues/APIs and the browser as the source permits. For regional histories, memoirs and vanished settlements, see `references/field-lessons.md` §5.

1. Use normal sequential searches, navigation, catalogue filters and document viewing. Avoid bulk requests.
2. Immediately log the exact query, locale/language, filters, URL, access date and outcome in `search-log.csv`.
3. Capture stable identifiers, archival references, page/frame numbers and direct links where available.
4. Inspect the actual page of a scanned PDF or image. Check viewer readiness under section 2 of `references/browser-and-captcha.md`. Use `references/metric-books-scans.md` for parish-register searches and detailed readings. For other manuscript tables and contested readings use the visual verification guidance in section 1 of `references/field-lessons.md`. For long runs, batch scans and checkpoint progress under `references/research-coordination.md`. The machine-recognition procedure in `references/metric-books-scans.md` can select frames from a long run without searchable text. Verify hits against images.
5. Follow the underlying page when available instead of citing the search snippet as the final source.
6. Without a browser use other search and reading tools and supplied materials. State actual limits and checks performed.
7. After a find return to outstanding material questions and choose the next useful source. Share interim findings with coverage and pending checks clearly stated.
8. **Use a memorial or family site's internal search when available.** Empty external search results do not establish absence from its database. See section 12 of `references/source-strategy.md` for search-URL formats.
9. Use `references/familysearch-indexes.md` for targeted searches by place/DGS and local analysis of permitted fragments. Follow the scan-reading route in `references/field-lessons.md` when no index exists.
10. For WWI documents on GWAR see `references/ww1-search.md` for person and bounded locality searches within source rules. Cards can differentiate candidates. They are neither a census nor proof of kinship.
11. Add script results to the existing `artifact-register.csv` and `search-log.csv` with `scripts/register_search.py` or by hand. Imports preserve leads and raw data. Establish identities, claims, links and independence under steps 7–10, all within the same case.

For user-supplied CSV/XLSX or flat-record JSON indexes, choose the local helper in `references/table-indexes.md` or other available tools to suit the question and format (matches and preliminary row groups never establish identity or kinship). Consult `references/search-result-validation.md` to assess index meaning and coverage, reuse searches, follow bibliographic discoveries, evaluate encyclopedias, Wikipedia or obituaries, resolve catalogue conflicts, check archival citations including proposed corrections or file transfers, and compare coverage across files.

### 6a. Photographs

Look for relevant photos during the document search without waiting for a separate request.

1. Use `references/photo-search.md` for sources, identification, dating and storage. Never use facial recognition. Keep uncertain captions qualified.
2. Save accessible, in-scope historical images within source restrictions without asking about each file. Register them as artifacts and describe them in `photos/README.md`.
3. Record coverage. `not-found` means the checked sources yielded no photo.

For login, CAPTCHA and access errors use `references/browser-and-captcha.md`. Record the unavailable route and continue elsewhere.

### 6b. Request information from an institution

When an unpublished record or custodian's help is needed, open `references/correspondence.md` (and `references/government-portals.md` for civil-registry/state portals) to verify the official channel, draft or send within explicit authorization, avoid duplicate retries after ambiguous errors and log replies as artifacts. **A connected mailbox alone never authorizes sending**; execute an already authorized send within its limits without re-asking, or draft, ask consent once and continue other checks.

## Step 7. Evaluate artifacts and extract claims

Assess each artifact separately for provenance and archival citation, original/image/index/copy/retelling, proximity in time to the event, informant and likely knowledge, directness for the claim, legibility and completeness, independence, and signs of error, later correction or borrowing.

Use explainable statuses without numeric “truth percentages”:

- `hypothesis` — working hypothesis.
- `single-source` — one supporting evidence chain.
- `corroborated` — at least two independent supporting chains with no unresolved material conflict.
- `strongly-corroborated` — several independent chains including at least one direct record of established provenance.
- `contradicted` — strong contrary evidence.
- `unresolved` — insufficient evidence or unresolved conflict.

## Step 8. Resolve identities

1. Compare names alongside dates, places, relatives, occupations, addresses, estate/status, denomination, witnesses, military unit and migration route.
2. Keep competing candidates separate until distinguishing evidence emerges.
3. Record the grounds for each `person_id` merge or split.
4. Where useful examine spouses, parents, children, siblings, godparents, witnesses and neighbors.
5. Sharing a household does not establish biological kinship.

## Step 9. Test the kinship chain

1. Break complex relationships into edges. A grandparent–grandchild link needs two separately verified parent–child links.
2. Distinguish biological, legal, adoptive/foster, guardianship, step and household relationships.
3. List supporting and contrary `artifact_id`/`claim_id` values for each edge.
4. A shared surname, DNA match without context, user tree or forum post cannot establish kinship by itself.
5. Describe sensitive findings such as adoption, possible paternity discrepancies, repression, ethnicity or religion neutrally, only as needed and with an explicit source.
6. Assess record identity and each relationship separately. An identified person does not strengthen an unproven edge. A patronymic alone cannot establish paternity (identity resolution in `references/evidence-protocol.md`).

## Step 10. Audit evidence

Before saying a significant question or useful in-scope routes are covered, compare the actual source checks, pending links and expressly assigned platforms in the existing plan/log under `references/research-coordination.md`. A catalogue inspection, name search and reading an original are different actions; retain material unchecked branches, periods and blockers as such. Continue available checks within the user's scope.

```bash
python3 "/path/to/installed-skill/scripts/audit_evidence.py" --case-dir "/path/to/case"
```

Check links between registers and report, independence and grounds for statuses. The script checks registers, ID references in existing `final-report.md` and `report.html` (or reports named with `--report`), and explicit Markdown status fields. It warns about possible discrepancies for common status/confidence wording near IDs in prose and HTML tables. Read warnings in context, since historical or quoted statuses may differ from current ones. Spot checks do not certify the whole report or impose a format. Manually reconcile dates, conclusions, differently formatted statuses and obsolete “still unchecked” notes. No Markdown copy is needed for audit. Fix broken references. Investigate warnings against the sources and preserve open questions. Never promote a status to pass. `single-source`, `hypothesis` and `unresolved` are valid results. Check GEDCOM separately against registers under `references/gedcom.md`.

For a needed local-file integrity check, add `--verify-local-files`. Choose scope under `references/research-coordination.md`, “Justify repeat passes”; an unchanged case need not receive a full checksum pass at every update.

Before delivery, verify that material conclusions cite sources, contradictions are visible, coverage is accurate and unnecessary living-person data are excluded. State incomplete coverage while reporting established findings and continuing research.

## Step 11. Write up findings

Adapt `assets/final-report.template.md` to the question (omit inapplicable sections; leave unknowns unknown). A short answer gives the conclusion, sources, uncertainty and next useful step; for detailed research add chronology, kinship tests, contradictions and search coverage. Cite factual conclusions as `[A-0001; A-0007]`, distinguish pages/entries actually read from catalogue titles/descriptions (giving the established archival reference if known), use `search-log.csv` as the resumption baseline and explain material repeats (`references/research-coordination.md`), and attribute family recollections under `references/evidence-protocol.md`.

Update the report as findings arrive. For substantive progress describe new checks and outcomes, retaining source links and known archival locators.

For a substantive update or handoff, include a compact ordered list of next checks when it helps the reader choose a route or resume (adapt length and detail to the task; omit inapplicable fields; continue available checks independently and maintain the case plan), ordered by value, effort and dependencies and stating question/edge, source, verified vs unverified access, actor, dependencies, and known vs unknown costs and timing. Ask relatives about family documents and record recollections with their own provenance and evidentiary weight under `references/evidence-protocol.md`. For agreed parallel work, follow the assignments and handoff guidance in `references/research-coordination.md`.

## Step 12. Deliver HTML by default and PDF on explicit request

Deliver a standalone `<case>/report.html` by default (`assets/report.template.html`); concise text or Markdown suffices for a short answer or status update, and an explicitly requested format takes precedence. Explain reliability in plain language throughout, including summaries; distinguish corroboration, hypotheses, missing evidence and contradictions; and separate historical context from family-specific evidence. Before sharing with family, read the finished text from the perspective of someone unfamiliar with the case (check contradictions, confusing names, unexplained terms and register consistency; preserve sources and relationship evidence under `references/research-coordination.md` when editing biographies — the same agent can do this, or an optional independent reader within existing privacy and coordination rules). Generate PDF (`scripts/build_pdf.py`) **only when explicitly requested** — sharing with family does not imply PDF.

Missing photos or incomplete answers need not delay useful reporting. Apply the Language rules and normal sharing/privacy checks in every format.

**When rendering HTML, SVG charts or PDF:** Before creating or updating `report.html`, running `scripts/kinship_charts.py` or exporting `report.pdf`, open `references/reporting.md` for HTML layout, connected-tree, localization, SVG chart privacy (`living` and `unknown` date hiding, neutral parent branches, no Ahnentafel numbers) and PDF rules. Skip `references/reporting.md` for plain-text or Markdown replies.

# Handling difficulties

- For an unreadable document, retain it as an artifact, describe the defect, request a better copy if needed and continue elsewhere.
- For a vanished source, check its official catalogue, permitted web archives and mirrors. Copies remain dependent.
- For uncertain jurisdiction, check plausible places, parishes and archives in parallel while keeping candidates distinct.
- For namesakes, expand the family cluster and seek distinguishing evidence.
- For conflicting sources, retain both versions, assess informants and seek a third independent source.
- For a clearly living person without sufficient family-history grounds, limit work to supplied material or stop the intrusive part.
- When a document and family account disagree, e.g. on birthplace, record separate claims and their sources. Preserve both readings and distinguish being born somewhere from growing up there.
- After many finds in one database, return to outstanding material questions and choose the next useful check.
- When all useful available in-scope routes are exhausted, summarize once what is established, unknown and covered. List routes awaiting user action separately as pending. Save the plan, questions for relatives and draft archive letters (section 8 of `references/field-lessons.md`). Resume from there when new data or access arrives.

# Reference map

Open **only** guides required by the current task, source type and requested output format — skip scan-viewer, external-catalogue, regional, interview or HTML/PDF guides when the task does not involve those sources or formats. Search `seed-sources.md` by targeted headings/rows rather than reading it whole.

- **Core protocol, privacy & coordination:** `evidence-protocol.md` (artifact grading, statuses, identity, edges, DNA, conflicts, negative findings, connected tree); `privacy-and-safety.md` (living/`unknown` protection, user files, sharing redaction); `research-coordination.md` (resuming/saving, multi-researcher writes, scan batching); `ex-ussr-locale-guide.md` (jurisdictions, name variants, calendars, record types).
- **Sources, scans & search helpers:** `source-strategy.md` (hierarchy, parent/bridge routes, catalogs, task checklists); `seed-sources.md` (source catalogue — targeted heading/row search); `regional-source-routes.md` (catalogue navigation for historical Belarus and Ukraine); `field-lessons.md` (unindexed scans, revisions, repression, deportation, occupied territories, military, vanished hamlets, civilian records, exhausted public routes); `metric-books-scans.md` (parish books, gaps, `htr_search.py`, `scan_montage.py`); `search-result-validation.md` (coverage, secondary sources, citation checks); `browser-and-captcha.md` (viewers, login, 1 CAPTCHA attempt, rate limits, tabs); `table-indexes.md` (`table_index.py`); `familysearch-indexes.md` (`familysearch.py`, DGS/place); `familysearch-mcp.md` (FamilySearch MCP); `uaroots.md` (UaRoots catalog/mentions); `ww1-search.md` (`gwar.py`); `photo-search.md` (historical photos).
- **Regional & topic routes:** `habsburg-galicia-bukovina.md`; `bessarabia-moldova.md` (Bessarabia, Moldavian ASSR); `lithuania-belarus.md` (RC parishes of Vilna/Grodno/Minsk/Mogilev); `black-sea-germans.md` (Lutheran/Reformed German colonies); `armenia-south-caucasus.md`; `orenburg-chelyabinsk-verkhneuralsk.md` (Orenburg Cossack Host, Chelyabinsk, Verkhneuralsk); `regional-routes-mari-pavlodar-uzbekistan.md` (Mari El, Pavlodar personnel, Uzbekistan evacuees); `russia-records-access.md` (RF civil-registry, certificates with additional particulars, rehabilitation/repression, disenfranchisement, kulak/cemetery); `chechnya-deportation.md` (1944 deportation, special settlements in Kazakhstan/Kyrgyzstan); `germany-forced-labour.md` (1941–1945 Ostarbeiter, Soviet citizens registered/died in Germany, Arolsen); `orphans-guardianship-adoption.md` (institutions, guardianship, homelessness, former names, labor-reserve/FZO, adoption).
- **St Petersburg, Petrograd and Leningrad:** `saint-petersburg-leningrad.md` (twentieth-century residence, employment, burial, repression and maritime leads).
- **Mennonite and Russian German routes:** `mennonites-russian-germans.md` (colony records, EWZ, displacement, admission to Germany and diaspora sources).
- **Interviews, requests & delivery:** `relatives-interview.md` (family interviews); `correspondence.md` (archive/institution requests); `government-portals.md` (state civil/archive portals); `reporting.md` (`report.html`, `kinship_charts.py`, `report.pdf`); `gedcom.md` (`.ged` export, `check_gedcom.py`).
