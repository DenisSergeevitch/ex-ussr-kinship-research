---
name: ex-ussr-kinship-research
description: Research family history and test kinship claims in the former USSR, USSR and Russian Empire. Use personal records, parish registers, civil, military, migration, deportation and repression records, and unindexed scans to distinguish namesakes, build evidence chains and report findings. Read existing trees as leads and export source-cited GEDCOM on request. Reply in the user's language. Excludes tracking living people, finding current contacts or addresses, accessing closed records, bypassing protections and asserting biological kinship without independent confirmation.
compatibility: Works with Codex and Claude Code. An in-app browser or web search, PDF/DOCX/image reading and file creation are useful. Use available search, catalogues/APIs and local materials. If one tool is unavailable, continue other checks.
metadata:
  version: "1.71.0"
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

# Family trees and GEDCOM

When asked to build or export a tree, produce a local `.ged` using `references/gedcom.md`. Default to UTF-8 GEDCOM 5.5.1 for compatibility, or use the requested version or one supported by the user's chosen software, e.g. GEDCOM 7. Preserve source citations and evidence strength. Keep the registers, log and unresolved alternatives in the case. Preserve an existing tree as supplied and assess it as input under section 7 of `references/source-strategy.md`.

The user chooses the tree application and destination. Installing applications, configuring MCP and automatically synchronizing external trees are outside scope. An available connection neither selects an application nor authorizes writes.

# FamilySearch via MCP

When FamilySearch MCP tools are available, use them for applicable, in-scope operations under `references/familysearch-mcp.md`. First verify the account, environment and actual capabilities. Structured reading, authorized tree changes and browsing unindexed scans are distinct routes. The connection does not extend access or establish evidence quality. Without MCP, continue with the browser and local materials.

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
- `search-log.csv` — queries, filters, failures, CAPTCHA and next steps.
- Existing working plan, e.g. `research-state.md` — outstanding checks and blockers. An optional template is in `assets/`.
- `final-report.md` — working research text from the optional template.
- `report.html` — standalone final report, created as results take shape (step 12).
- `photos/` — photographs and their descriptions in `README.md` (step 6a).
- `report.pdf` — optional export only on explicit request (step 12).

Append register rows with the helper. It assigns the next free ID and, before writing, checks references to persons, artifacts and claims and that declared independence groups belong to the cited artifacts. It does not assess statuses; run the audit (step 10) after writing.

```bash
python3 "/path/to/installed-skill/scripts/register_add.py" --case-dir "/path/to/case" --register artifact|claim|person|relationship|search --json "<file.json|->"
```

Record a statement by the user or a relative in chat that matters for a conclusion (identity, address, kinship) as its own `user statement` artifact with its own independence group (`FAMILY-ORAL-<informant>`), without unnecessary personal data. A family confirmation does not become a document (`references/evidence-protocol.md`).

Hash a local artifact with:

```bash
python3 "/path/to/installed-skill/scripts/hash_artifact.py" "/path/to/file"
```

## Step 3. Examine supplied materials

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

Consult `references/ex-ussr-locale-guide.md` when boundaries, language or script changes, or ambiguous or distorted place-names arise. Resolve an unidentified place against several entries in the same archival unit (section 1), beyond phonetic resemblance. Choose the relevant regional guide:

- Galicia or Bukovina — `references/habsburg-galicia-bukovina.md`.
- Bessarabia, Moldova or the Moldavian ASSR — `references/bessarabia-moldova.md`.
- Roman Catholic parishes of historical Vilna, Grodno, Minsk or Mogilev governorates — `references/lithuania-belarus.md`.
- Lutheran and Reformed German colonies of the Black Sea area — `references/black-sea-germans.md`.
- Armenian families or South Caucasus searches — `references/armenia-south-caucasus.md`.
- Orenburg Cossack Host or Chelyabinsk and Verkhneuralsk districts of Orenburg Governorate — `references/orenburg-chelyabinsk-verkhneuralsk.md`.
- Chechen families, the 1944 deportation and special settlements in Kazakhstan or Kyrgyzstan — `references/chechnya-deportation.md`.
- Forced laborers, Ostarbeiter and Soviet citizens who died or were registered in Germany in 1941–1945 — `references/germany-forced-labour.md`.
- Residents of St Petersburg, Petrograd and Leningrad in the twentieth century (spbarchives, the medal "For the Defence of Leningrad", the "Блокада" memory book, the «Весь Петербург»/«Весь Ленинград» directories, house registers) — `references/saint-petersburg-leningrad.md`.

## Step 5. Plan the search

1. Work backward from the most recent reliably established event, one link at a time. Test origin against records. Burial place alone cannot establish it. For 20th-century urban lives, a known employer or residence can point to the next source.
2. For each gap select a record type, e.g. civil or parish register, confession list, revision list, household or house register, census, military, evacuation, repression or migration record, address directory, obituary or cemetery record.
3. Select sources by question, coverage and access. Follow index or family-page leads to the cited original and assess the evidence there.
4. Record material hypotheses and the checks that could distinguish them as they arise.
5. Construct queries using name variants, places, year ranges, relatives, occupation, military unit and archival reference.
6. Plan by question, place and period using section 12 of `references/source-strategy.md` and relevant catalogue entries. Log searches actually performed and their limits. Keep outstanding useful checks in the plan.
7. For biographical and family research, check family publications and photos where useful. Scope narrow questions accordingly.
8. For a female line obscured by surname changes, follow the gravestone → candidate relative → military record route (section 4 of `references/field-lessons.md`). For Soviet civilian lives, check employment, awards and evacuation records at the event location (section 9). Regional examples can apply elsewhere in the former USSR. If a child's surname or patronymic conflicts with the father named in family accounts, keep alternatives separate and test under section 10.

Use `references/source-strategy.md` for tactics and source priorities. Locate relevant headings and rows in `references/seed-sources.md` with targeted searches for the region, historical province, archive, place or topic. Include relevant sections near the end and read matching rows in full. Verify currency and provenance of selected sources.

For an unknown parent or an unverified connection to a candidate family, use the parent-link and bridging routes in `references/source-strategy.md` §2: reuse relevant supplied records and local indexes, then pursue a document that can distinguish the particular link. Search results and named participants are leads until assessed against their source and the person's identity.

Use `references/field-lessons.md` for unindexed FamilySearch or archive scans, repression and deportation documents, military databases, vanished hamlets, occupied territories and exhausted public routes. See `references/russia-records-access.md` for Russian civil-registry certificates with additional particulars, access to repression and rehabilitation files, dispossession, disenfranchisement and cemetery records.

For childhood in an institution, homelessness, guardianship, orphanhood or possible adoption, consult `references/orphans-guardianship-adoption.md` for institutional and guardianship records by place and period, former names and biological, legal and household ties. Follow labor-reserve records there when the case points to them.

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

For user-supplied CSV/XLSX or flat-record JSON indexes, choose the local helper in `references/table-indexes.md` or other available tools to suit the question and format. Searches for explicit variants and preliminary row groups do not establish identity or kinship.

Consult `references/search-result-validation.md` to assess index meaning and coverage, reuse searches, follow bibliographic discoveries, evaluate encyclopedias, Wikipedia or obituaries, resolve catalogue conflicts, check archival citations including proposed corrections or file transfers, and compare coverage across files.

### 6a. Photographs

Look for relevant photos during the document search without waiting for a separate request.

1. Use `references/photo-search.md` for sources, identification, dating and storage. Never use facial recognition. Keep uncertain captions qualified.
2. Save accessible, in-scope historical images within source restrictions without asking about each file. Register them as artifacts and describe them in `photos/README.md`.
3. Record coverage. `not-found` means the checked sources yielded no photo.

For login, CAPTCHA and access errors use `references/browser-and-captcha.md`. Record the unavailable route and continue elsewhere. To locate the failure stage for several sources at once, at the start of work or after the user's network changes, use the probe script rather than manual requests one by one:

```bash
python3 "/path/to/installed-skill/scripts/probe_access.py" <domains or URLs> --case-dir "/path/to/case" --markdown "/path/to/case/access-status.md"
```

It keeps certificate verification on, does not pass CAPTCHA and does not disguise itself as a browser. Its verdicts (`dns`, `timeout`, `untrusted_ca`, `bot_check`, `geo_block`, `login` and others) are hypotheses for choosing the next step under `references/browser-and-captcha.md` §6; a timeout alone does not establish geoblocking.

### 6b. Request information from an institution

When an answer requires an unpublished record or a custodian's help, draft a request to an archive, library, university, museum or other appropriate institution. Send it when authorized.

1. Identify the custodian and verify its official contact channel. Use `references/correspondence.md` for recipients, letter contents and sending. For civil registration or government services check entry points and delivery methods in `references/government-portals.md`.
2. Use an available mail integration. Otherwise offer the environment's normal mail connection or give the user a ready-to-send letter. A connected mailbox alone does not authorize sending.
3. Carry out an authorized send within its recipient, attachment and payment limits without asking again. If permission is missing, draft the specific letter, ask for consent to send it, and continue other checks.
4. Verify the outcome, save the letter or request number and process the response as a source. After an ambiguous error, check whether it went through before retrying.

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
6. **Relative at a shared address.** A namesake of suitable age at a known address (medal cards, directories, memory books, house registers) is a candidate household member, not an established relative. The same patronymic for a presumed couple also allows a brother and sister. Note a flat number that differs between handwritten and transcribed sources and resolve it from the house register or family testimony (`references/saint-petersburg-leningrad.md` §6).

## Step 9. Test the kinship chain

1. Break complex relationships into edges. A grandparent–grandchild link needs two separately verified parent–child links.
2. Distinguish biological, legal, adoptive/foster, guardianship, step and household relationships.
3. List supporting and contrary `artifact_id`/`claim_id` values for each edge.
4. A shared surname, DNA match without context, user tree or forum post cannot establish kinship by itself.
5. Describe sensitive findings such as adoption, possible paternity discrepancies, repression, ethnicity or religion neutrally, only as needed and with an explicit source.
6. Assess record identity and each relationship separately. An identified person does not strengthen an unproven edge. A patronymic alone cannot establish paternity (identity resolution in `references/evidence-protocol.md`).

## Step 10. Audit evidence

```bash
python3 "/path/to/installed-skill/scripts/audit_evidence.py" --case-dir "/path/to/case"
```

Check links between registers and report, independence and grounds for statuses. The script checks registers, ID references in existing `final-report.md` and `report.html`, and explicit Markdown status fields. It warns about possible discrepancies for common status/confidence wording near IDs in prose and HTML tables. Read warnings in context, since historical or quoted statuses may differ from current ones. Spot checks do not certify the whole report or impose a format. Manually reconcile dates, conclusions, differently formatted statuses and obsolete “still unchecked” notes. No Markdown copy is needed for audit. Fix broken references. Investigate warnings against the sources and preserve open questions. Never promote a status to pass. `single-source`, `hypothesis` and `unresolved` are valid results. Check GEDCOM separately against registers under `references/gedcom.md`.

Before delivery, verify that material conclusions cite sources, contradictions are visible, coverage is accurate and unnecessary living-person data are excluded. State incomplete coverage while reporting established findings and continuing research.

## Step 11. Write up findings

Adapt `assets/final-report.template.md` to the question. A short answer gives the conclusion, sources, uncertainty and next useful step. For detailed research add chronology, kinship tests, contradictions and search coverage. Omit inapplicable sections and leave unknowns unknown.

Cite factual conclusions with artifact references such as `[A-0001; A-0007]`. Update the report as findings arrive. For a substantive progress report, describe new checks and outcomes. When only a title or description was accessible, say so and give the established archival reference if known. Separately identify entries or pages actually read, what you checked there and what remains open. On resumption use the log as the coverage baseline and explain material repeats under `references/research-coordination.md`.

For a substantive update or handoff, include a compact ordered list of next checks when it helps the reader choose a route or resume. Adapt length and detail to the task. Continue available checks independently and maintain the case plan.

For important next steps explain the question or edge tested, source and actual access, who can act and dependencies. Order by expected value, effort and dependencies. Include known costs and timing, flag unverified access and unknown costs, and omit inapplicable fields. Ask relatives about documents and record recollections with their own provenance and evidentiary weight under `references/evidence-protocol.md`. For agreed parallel work, follow the assignments and handoff guidance in `references/research-coordination.md`.

## Step 12. Deliver HTML by default and PDF on explicit request

Deliver a standalone, readable HTML report, e.g. `<case>/report.html`. Use the editorial layout in `assets/report.template.html` by default, with a family tree in the header and links from displayed relationships to their evidence. Adapt the tree and sections to known facts using the template comments. For a reader's connected-family-only tree follow `references/evidence-protocol.md`. Fill the document language, text direction and all visible and accessible text in the output language, including navigation, legends, alternative text and chart descriptions. Preserve names in their original scripts and choose suitable system fonts. Other available tools may generate the HTML. Text or Markdown suffices for a short answer. Honor an explicitly requested format.

Generate PDF **only when explicitly requested**. A request to share with family does not imply PDF. Do not initiate conversion or present it as mandatory.

- Explain reliability in plain language throughout, including summaries. Distinguish corroboration, hypotheses, missing evidence and contradictions. Separate historical context from family-specific evidence. Retain archival references and links.
- Include photos, military service, repression and other topics as the case warrants. Missing photos or an incomplete answer need not delay the report.
- Retain original images. Crop or downsize working copies only when useful, preserving legibility.
- A detailed family report may separate the narrative from the work plan. Select a timeline, tree locating the reader, map, record images, glossary or ready-to-send letters according to the task and evidence. Plan next checks under step 11.
- For a conventional chart, optionally use `scripts/kinship_charts.py --case-dir <case> --root <person_id>`. It writes local landscape/portrait ancestor charts, fans, hourglasses and descendant lists in SVG. Pass `--lang en` or `--lang ru` for those languages. For any other output language, localize the generated SVG titles, labels and evidence notes before delivery. Parent branches are neutral. Do not infer sex, father/mother roles or biology from names or assign Ahnentafel numbers. Show relationship types and statuses from the register, including limits and omissions. Save SVGs outside the skill folder. Names remain visible and dates are hidden for living people and people of unknown living status. These private working files supplement the HTML evidence. Apply normal privacy rules before sharing.
- Before sharing with family, read the finished text from the perspective of someone unfamiliar with the case. Check contradictions, confusing names, unexplained terms and consistency with registers. When editing biographies, preserve sources and relationship evidence under `references/research-coordination.md`. The same agent can do this. An optional independent reader may help within existing privacy and coordination rules.

Check HTML readability, links and images and give the user a link to the file. HTML delivery requires no PDF, Chromium or page-by-page proof. If HTML generation is unavailable, deliver useful results in an available format, explain the limitation and continue research.

For an explicitly requested PDF, reuse the finished HTML:

```bash
python3 "/path/to/installed-skill/scripts/build_pdf.py" --html "/path/to/case/report.html" --out "/path/to/case/report.pdf"
```

Check PDF legibility and pagination. If the exporter is unavailable, try another available tool or deliver the HTML and state that PDF is pending while research continues.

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
