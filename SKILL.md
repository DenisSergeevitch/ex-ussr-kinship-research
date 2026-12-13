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

Match scope to narrow requests (e.g. parish-book discovery, page reading or register search); open `references/metric-books-scans.md` for parish books, gaps and scans; an extract or search results with locators and qualifications can answer a narrow question.

# Language

1. **Reply in the language of the user's latest message**, unless they explicitly request another language.
2. Quote records in original script and spelling (including historical orthography); translate into the user's language when needed.
3. Localize `assets/` templates, headings and reader-facing text in the user's language. Keep CSV column names, IDs (`person_id`, `claim_id`, `artifact_id`) and machine statuses (`single-source`, `corroborated`, etc.) unchanged.
4. Search in the source language (Russian, Ukrainian, Polish, Romanian, German, Yiddish, etc.).
5. Record output language in `case-intake.yaml` (`requested_output_language`, default `auto`).

# Skill updates

Once at research start, check the [canonical repository](https://github.com/DenisSergeevitch/ex-ussr-kinship-research) for updates. If available, notify the user in their language and ask whether to update (with consent, update via usual tools). Pending reply or after decline, continue with the current version without repeating the offer each cycle.

# Autonomous research

Work independently across long sessions without asking to continue after each stage.

1. Ask necessary clarifications once via message or nonblocking tool; immediately work with known facts, marking unknowns and hypotheses.
2. Run the loop: pick next queued check → read source → save artifact/provenance → update claims and `search-log.csv` → pick next useful check. Repeat a search only on new grounds.
3. For CAPTCHA and login follow `references/browser-and-captcha.md` §§5–5a (open the tab if possible when user action is needed, mark pending and continue other sources, name variants, branches and obtained material); for working-tab reuse, post-batch cleanup and pre-delivery or early-termination tab checks (if you still control the browser), follow §9.
4. Save findings in CSV registers and remaining checks/blockers in the case plan (e.g. `research-state.md`) without duplicating register contents. Stop only when scope is covered, available routes are exhausted, the user stops work or an environment limit intervenes (save progress and results first). A single inaccessible site, unanswered question or missing reply leaves other work available.
5. On resumption, multi-researcher writes, handoffs or disproportionate overhead, follow `references/research-coordination.md` (resuming from current registers and user decisions; no extra agents or storage change required). For corrections and connected-tree membership, see `references/evidence-protocol.md`.

# Trees, GEDCOM and connected MCP tools

- **Trees & GEDCOM:** Preserve any supplied tree and assess it as leads (`references/source-strategy.md` §7). To build or export a tree, open `references/gedcom.md` and produce a local `.ged` (default UTF-8 GEDCOM 5.5.1 or requested/supported version, e.g. GEDCOM 7, with citations and statuses; keep registers, log and unresolved alternatives in the case). The user chooses software and destination; app installation, MCP setup and external auto-sync are out of scope. An available connection neither selects an app/destination nor authorizes writes.
- **FamilySearch MCP:** When available, use task-scoped tools under `references/familysearch-mcp.md`. Verify account, environment and actual capabilities; distinguish structured reads, authorized tree writes and unindexed scan browsing; reuse existing auth. Connection neither extends access nor proves quality; without it use browser and local files.

# Essential rules

1. Treat new material as an **artifact**. Assess provenance, legibility, directness and independence before using its claims in a conclusion.
2. Copies, mirrors, indexes and retellings of one record share an `independence_group` and cannot independently corroborate one another.
3. A relationship needs at least two independent evidence chains for `corroborated`. Even a strong primary record remains `single-source` until independently corroborated.
4. Keep separate `person_id` values for namesakes until identity is resolved. A full name, age or locality alone cannot justify merging.
5. Keep original spellings of names, dates and places. Label normalized forms separately as research forms.
6. Record contradictions alongside conclusions and retain alternative hypotheses.
7. Minimize living people's data. Do not seek or publish current addresses, phones, personal accounts, identity documents, minors' information or other details unnecessary for the historical question.
8. Obtain explicit permission before uploading user documents, DNA data or photos to third parties.
9. Respect access controls and rate limits. One CAPTCHA attempt through the agent's ordinary in-app browser interface is permissible only if the source, tools, environment and user restrictions allow it. The user signs in. For the attempt, tabs and handoff see `references/browser-and-captcha.md` §§5–5a; for delegated searches/viewing in a user-provided session see §5d. Source and tool restrictions still apply.
10. A search miss cannot establish that a person or event did not exist.
11. Leave missing facts unknown and attribute family recollections as testimony. When useful available checks are exhausted, save findings and open questions. Repeat searches only on new grounds.

# Workflow

Return to earlier steps as findings warrant. Scripts are optional helpers; when a tool is unavailable, finish feasible work with other tools.

## Step 1. Define the question and scope

1. Derive a working goal; for broad questions, start with the best-established branch and expand.
2. Record known names/spellings, approximate dates, places, occupations, relatives, migrations and denomination/community where relevant.
3. Mark potentially living people (`living_status`) and record the user's relationship, consent or lawful nonintrusive basis. Before planning an interview, DNA test or request on someone's behalf, check `living_status` and case material; if `unknown`, keep `unknown` and plan conditionally under potentially-living rules (ask one focused question only if missing and action-determining, while continuing other work and useful alternatives).
4. Apply supplied restrictions; empty template fields do not require a questionnaire. Independently search, read, analyze locally and preserve available historical material within scope; reuse existing permissions.
5. Preserve original input files and work on copies.
6. Ask once in the user's language, “What materials about this family do you already have?” (skip if already described/attached). Record answers in `input_materials` and prior work in `prior_family_research`; mark pending reply in `notes` while searching from known facts.

Use `assets/case-intake.template.yaml` and consult `references/privacy-and-safety.md` for boundaries.

## Step 2. Initialize the case and registers

Continue an existing case without reinitializing. For a new case choose a separate directory outside the skill (e.g. `~/kinship-cases/`). Resolve `scripts/…` and `references/…` against the installed skill directory; keep case paths rooted in the case directory. Use Python 3.8+ (`python3` on macOS/Linux, `py -3`/`python` on Windows).

```bash
python3 "/path/to/installed-skill/scripts/init_case.py" --case-dir "/path/to/case" --research-question "<question>" --subject-label "<principal person>"
```

Case files (fill progressively; keep unknowns explicit):
- `case-intake.yaml` (question, scope, inputs, restrictions), `person-register.csv` (distinct candidates), `artifact-register.csv` (documents/results/images), `claims-register.csv` (testable claims), `relationship-register.csv` (proposed `person_id` links).
- `search-log.csv` (queries, filters, failures, CAPTCHA, next steps; leave `target_person_ids` blank for non-person searches and state scope in `research_goal`/`filters`).
- Case plan e.g. `research-state.md` (checks/blockers; optional template in `assets/`), `final-report.md` (working text), `report.html` (standalone deliverable, Step 12), `photos/` + `photos/README.md` (Step 6a), `report.pdf` (only on explicit request, Step 12).

Optional helpers: `references/register-sqlite.md` for local SQLite joins across large registers/cases (always edit CSVs and rebuild); `register_add.py` to append artifact/claim/person/relationship/search rows with shared `register_search.py` locking, ID allocation and reference/declared-group checks (ordinary agent tools can also maintain CSVs under existing write coordination; unassessed artifacts may keep an empty group and default to `lead-only`; pending claim references are reported; never assesses evidence or raises status — use Step 10); `hash_artifact.py` for local SHA-256:

```bash
python3 "/path/to/installed-skill/scripts/register_add.py" --case-dir "/path/to/case" --register artifact --json "/path/to/new-artifact.json"
python3 "/path/to/installed-skill/scripts/hash_artifact.py" "/path/to/file"
```

## Step 3. Examine supplied materials

1. Extract text, tables, captions, stamps, entry numbers, archival references and reverse-side notes.
2. Record scan page, region and legibility; mark unreadable text `[illegible]` and conjectures `[tentative: ...]` in the output language (Russian: `[неразборчиво]`, `[предположительно: ...]`).
3. Preserve `names_as_written`, `place_as_written` and original dates; never silently normalize or correct them.
4. Assign each item an `artifact_id` (with provenance, acquisition date, path/URL, original/copy type, legibility, `independence_group`) and give material claims separate `claim_id` values.

Assess under `references/evidence-protocol.md`; resolve tree-vs-notes conflicts under `references/source-strategy.md` §7 while preserving originals and conclusion history.

## Step 4. Model historical geography and names

1. Determine jurisdiction **at the event date** and today's country, plus successor archives; track plausible alternatives until records resolve them.
2. List historical/current place-names, languages, scripts and source calendar (label conversions explicitly).
3. Derive justified name variants separately from original spellings (expand when coverage or findings justify it): pre-reform orthography, local languages/scripts (Russian, Ukrainian, Polish, Yiddish, German, Romanian, Latin), `е/ё`, `-ев/-ов/-ёв`, gendered endings, full/contracted/missing patronymics, ecclesiastical/familiar variants, and **maiden and all married surnames**. Translations or phonetic similarity alone never equate names or places; keep patronymic variants and historically confused names as separate hypotheses.

Consult `references/ex-ussr-locale-guide.md` (§1 boundary shifts & ambiguous/distorted places — test against multiple entries in the same archival unit, not phonetics alone; §§3–4 name/query matrix & exact-field combinations; §8 dated migration places/roles) and open relevant regional/topic guides from `# Reference map`.

## Step 5. Plan the search

1. Work backward from the most recent reliably established event, one link at a time. Test origin against records — burial place alone cannot establish it; for 20th-century urban lives, employer or residence often points to the next source.
2. Select record types and sources by question, coverage and access (`references/source-strategy.md` §12), formulate distinguishing checks for material hypotheses and construct queries from variants, places, year ranges, relatives, occupation, unit and call numbers.
3. Follow index or family-page leads to cited originals; include family publications/photos where useful; log performed searches/limits and keep open checks in the case plan.
4. For complex trajectories see `references/field-lessons.md` (§4 surname-change female lines: gravestone → relative → military; §9 Soviet civilian employment/awards/evacuation at event location — regional examples generalize; §10 conflicting father/patronymic — keep alternatives separate).

Consult `references/source-strategy.md` (§2 unknown-parent/candidate-family bridging and complex-life-course gap notes: reuse supplied records/local indexes, treat hits and named participants as leads, pursue a distinguishing record) and run targeted heading/row searches in `references/seed-sources.md` (include relevant trailing sections, read matching rows in full, verify currency/provenance). Open scan, access and institutional guides from `# Reference map`.

## Step 6. Search with available tools

Use web search, catalogues/APIs and browser as permitted (for regional histories/vanished settlements see `references/field-lessons.md` §5).

1. Use normal sequential queries, filters and viewing; avoid bulk requests.
2. Immediately log exact query, language, filters, URL, date and outcome in `search-log.csv`.
3. Capture stable IDs, archival references, page/frame numbers and direct links where available.
4. Inspect actual scan/PDF pages: check viewer readiness (`references/browser-and-captcha.md` §2), parish books and machine recognition for unindexed runs (`references/metric-books-scans.md`), unindexed scan reading and contested manuscript tables (`references/field-lessons.md` §1) and scan batching/checkpoints (`references/research-coordination.md`); verify machine text against images.
5. Open underlying pages/cards when available rather than citing search snippets as final sources.
6. Without a browser, continue with other tools and supplied materials, stating actual limits and checks performed.
7. After a find (or many finds in one database), return to outstanding material questions, choose the next useful source and share interim findings with coverage and pending checks stated.
8. **Use a memorial or family site's internal search when available** (empty external search ≠ absence; URL patterns in `references/source-strategy.md` §12).
9. Use specialized helpers as needed: `references/familysearch-indexes.md` (place/DGS and permitted local fragments), `references/ww1-search.md` (GWAR WWI cards differentiate candidates; neither census nor kinship proof), `references/table-indexes.md` (supplied CSV/XLSX/JSON indexes — matches/groups never establish identity/kinship) and `references/search-result-validation.md` (index meaning/coverage, search reuse, bibliographic indexes, Wikipedia/obituaries, catalogue conflicts, citation corrections/transfers).
10. Import script outputs into existing `artifact-register.csv` and `search-log.csv` via `scripts/register_search.py` or by hand (imports preserve leads/raw data; resolve identities, claims, links and independence under Steps 7–10 in the same case).

### 6a. Photographs

Look for relevant photos during document searches without waiting for a separate request. Follow `references/photo-search.md` (never use facial recognition; qualify uncertain captions), save accessible in-scope historical images within source rules without asking per file, register them as artifacts with descriptions in `photos/README.md`, and record coverage (`not-found` = checked sources only). For login, CAPTCHA or access errors use `references/browser-and-captcha.md`, log the unavailable route and continue elsewhere.

### 6b. Request information from an institution

When unpublished records or custodian help are needed, open `references/correspondence.md` (and `references/government-portals.md` for civil-registry/state portals) to verify the official channel, draft or send within explicit authorization, avoid duplicate retries after ambiguous errors and log replies as artifacts. **A connected mailbox alone never authorizes sending**; execute an already authorized send within its limits without re-asking, or draft, ask consent once and continue other checks.

## Step 7. Evaluate artifacts and extract claims

Assess each artifact separately for provenance and archival citation, original/image/index/copy/retelling, proximity to event, informant knowledge, directness, legibility/completeness, independence, and signs of error, later correction or borrowing.

Use explainable statuses without numeric “truth percentages”:
- `hypothesis` — working hypothesis.
- `single-source` — one supporting evidence chain.
- `corroborated` — at least two independent supporting chains with no unresolved material conflict.
- `strongly-corroborated` — several independent chains including at least one direct record of established provenance.
- `contradicted` — strong contrary evidence.
- `unresolved` — insufficient evidence or unresolved conflict.

## Step 8. Resolve identities

1. Compare names with dates, places, relatives, occupations, addresses, estate/status, denomination, witnesses, military unit and migration route; examine wider family clusters (spouses, siblings, godparents, witnesses, neighbors).
2. Keep competing candidates separate until distinguishing evidence emerges, and record grounds for each `person_id` merge or split.
3. Sharing a household does not establish biological kinship.

## Step 9. Test the kinship chain

1. Split multi-step links into edges (grandparent–grandchild requires two separately verified parent–child links) and distinguish biological, legal, adoptive/foster, guardianship, step and household ties.
2. List supporting and contrary `artifact_id`/`claim_id` values per edge. A shared surname, context-free DNA match, user tree or forum post cannot establish kinship alone.
3. Assess identity and each relationship separately (identifying a person does not strengthen an unproven edge; a patronymic alone cannot prove paternity — `references/evidence-protocol.md`).
4. State sensitive findings (adoption, paternity discrepancies, repression, ethnicity, religion) neutrally, only as needed and with explicit sources.

## Step 10. Audit evidence

```bash
python3 "/path/to/installed-skill/scripts/audit_evidence.py" --case-dir "/path/to/case"
```

Verify register–report links, independence and status grounds. The script checks registers, ID references and explicit status fields in `final-report.md` and `report.html` (or `--report`; no Markdown copy required). Spot checks neither certify the whole report nor impose a format. Read prose/table warnings in context (quoted/historical statuses may differ), manually reconcile dates, conclusions, non-standard status text and stale “still unchecked” notes, investigate warnings against sources, preserve open questions and fix broken references. **Never promote a status to pass** — `single-source`, `hypothesis` and `unresolved` are valid outcomes. Check GEDCOM separately under `references/gedcom.md`.

Add `--verify-local-files` when a local checksum check is warranted (`references/research-coordination.md`, “Justify repeat passes”; unchanged cases need not re-hash every update). Before delivery confirm material citations, visible contradictions, accurate coverage and exclusion of unnecessary living-person data; state incomplete coverage while reporting established findings and continuing research.

## Step 11. Write up findings

Adapt `assets/final-report.template.md` (omit inapplicable sections; keep unknowns explicit). Short answers state conclusion, sources, uncertainty and next useful step; detailed reports add chronology, kinship tests, contradictions and coverage. Cite factual conclusions as `[A-0001; A-0007]`, distinguish pages/entries actually read from catalogue titles/descriptions (giving archival references if known), use `search-log.csv` as the resumption baseline explaining material repeats (`references/research-coordination.md`), and attribute family recollections (`references/evidence-protocol.md`).

Update as findings arrive, preserving links and call numbers. For substantive updates or handoffs, include a compact next-checks list when it helps the reader choose a route or resume (adapt length/detail to the task; order by value, effort and dependencies; state question/edge, source, verified vs unverified access, actor, dependencies and known vs unknown cost/timing; omit inapplicable fields; continue available checks independently and maintain the case plan). Ask relatives about family documents and record recollections with provenance and weight (`references/evidence-protocol.md`). Follow `references/research-coordination.md` for agreed parallel work.

## Step 12. Deliver HTML by default and PDF on explicit request

Deliver a standalone `<case>/report.html` by default (`assets/report.template.html`); concise text or Markdown suffices for short answers/updates, and an explicit format request takes precedence. Explain reliability in plain language throughout (including summaries), separating corroboration, hypotheses, missing evidence, contradictions, and historical context vs family-specific evidence. Before sharing with family, do a cold read from an outsider's perspective (check contradictions, confusing names, unexplained terms and register consistency; preserve sources and relationship evidence under `references/research-coordination.md` when editing biographies — same agent or optional independent reader within privacy/coordination rules). Generate PDF (`scripts/build_pdf.py`) **only when explicitly requested** — sharing with family does not imply PDF. Apply Language and privacy/sharing checks in every format without letting missing photos or open gaps delay useful reporting.

**When rendering HTML, SVG charts or PDF:** Before creating or updating `report.html`, running `scripts/kinship_charts.py` or exporting `report.pdf`, open `references/reporting.md` for HTML layout, connected-tree, localization, SVG chart privacy (`living` and `unknown` date hiding, neutral parent branches, no Ahnentafel numbers) and PDF rules. Skip `references/reporting.md` for plain-text or Markdown replies.

# Handling difficulties

- **Unreadable or vanished source:** Retain an unreadable item as an artifact, note the defect, request a better copy if needed and continue elsewhere. For a vanished source check official catalogues, permitted web archives and mirrors (copies remain dependent).
- **Uncertain jurisdiction:** Check plausible places, parishes and archives in parallel while keeping candidates distinct.
- **Conflicting sources:** Retain both versions, assess informants and seek a third independent source.
- **Document vs family account:** Record separate claims with sources, preserve both readings and distinguish being born somewhere from growing up there.
- **Living person without sufficient grounds:** Limit work to supplied material or stop the intrusive part.
- **Exhausted routes:** Summarize once what is established, unknown and covered; list user-action routes separately as pending; save the plan, questions for relatives and draft archive letters (`references/field-lessons.md` §8) for later resumption.

# Reference map

Open **only** guides needed for the current task, source type and output format — skip scan-viewer, external-catalogue, regional, interview or HTML/PDF guides otherwise. Search `seed-sources.md` by targeted headings/rows rather than reading it whole.

- **Core protocol, privacy & coordination:** `evidence-protocol.md` (grading, statuses, identity, edges, DNA, conflicts, negative findings, connected tree); `privacy-and-safety.md` (living/`unknown`, user files, sharing redaction); `research-coordination.md` (resuming/saving, parallel writes, scan batching); `register-sqlite.md` (optional SQLite register snapshot); `ex-ussr-locale-guide.md` (jurisdictions, names, calendars, record types).
- **Sources, scans & search helpers:** `source-strategy.md` (hierarchy, bridging, catalogs, checklists); `seed-sources.md` (source catalogue — targeted heading/row search); `field-lessons.md` (unindexed scans, revisions, repression, deportation, occupation, military, vanished hamlets, civilian records, exhausted routes); `metric-books-scans.md` (parish books, gaps, `htr_search.py`, `scan_montage.py`); `search-result-validation.md` (coverage, secondary sources, citations, transfers); `browser-and-captcha.md` (viewers, login, 1 CAPTCHA attempt, rate limits, tabs); `table-indexes.md` (`table_index.py`); `familysearch-indexes.md` (`familysearch.py`, DGS); `familysearch-mcp.md` (FamilySearch MCP); `uaroots.md` (UaRoots catalog/mentions); `ww1-search.md` (`gwar.py`); `photo-search.md` (historical photos).
- **Regional & topic routes:** `habsburg-galicia-bukovina.md`; `bessarabia-moldova.md` (Bessarabia, Moldavian ASSR); `lithuania-belarus.md` (Vilna/Grodno/Minsk/Mogilev RC parishes); `black-sea-germans.md` (Lutheran/Reformed colonies); `mennonites-russian-germans.md` (colonies, EWZ, displacement, diaspora); `armenia-south-caucasus.md`; `orenburg-chelyabinsk-verkhneuralsk.md` (Orenburg Cossacks, Chelyabinsk, Verkhneuralsk); `saint-petersburg-leningrad.md` (St Petersburg/Petrograd/Leningrad: 20th-c. residence, work, burial, repression, maritime); `regional-routes-mari-pavlodar-uzbekistan.md` (Mari El, Pavlodar, Uzbekistan evacuees); `russia-records-access.md` (RF civil-registry/ЗАГС, certificates with additional particulars, rehabilitation/repression, disenfranchisement, kulak/cemetery); `chechnya-deportation.md` (1944 deportation, special settlements in Kazakhstan/Kyrgyzstan); `germany-forced-labour.md` (Ostarbeiter, Arolsen, German registries); `orphans-guardianship-adoption.md` (institutions, homelessness, former names, FZO, guardianship, adoption).
- **Interviews, requests & delivery:** `relatives-interview.md` (family interviews); `correspondence.md` (archive/institution requests); `government-portals.md` (state portals); `reporting.md` (`report.html`, `kinship_charts.py`, `report.pdf`); `gedcom.md` (`.ged` export, `check_gedcom.py`).
