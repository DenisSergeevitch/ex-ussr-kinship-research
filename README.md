# ex-USSR Kinship Research

[![Explore the family tree, sources, timeline and map in a sample report (MP4)](docs/report-demo.gif)](docs/report-demo.mp4?raw=true)

Languages: [English](README.md) / [Русский](README.ru.md) / [Беларуская](README.be.md) / [Қазақша](README.kk.md) / [Українська](README.uk.md) / [Polski](README.pl.md) / [Deutsch](README.de.md) / [Română](README.ro.md) / [Eesti](README.et.md) / [Latviešu](README.lv.md) / [Lietuvių](README.lt.md) / [ქართული](README.ka.md) / [Հայերեն](README.hy.md) / [Azərbaycanca](README.az.md) / [Кыргызча](README.ky.md) / [Тоҷикӣ](README.tg.md) / [Türkmençe](README.tk.md) / [O‘zbekcha](README.uz.md) / [日本語](README.ja.md) / [Türkçe](README.tr.md)

**An evidence-first genealogy skill for AI agents (Codex, Claude Code and other Agent Skills runtimes).** It turns an agent into a careful family-history researcher for the former USSR, the Soviet Union and the Russian Empire. The agent reads church books and civil records, military, deportation and repression files, and unindexed archive scans. It keeps every find traceable, separates records from interpretation and says plainly what is proven and what is not.

Coverage includes all 15 former Soviet republics: Russia, Ukraine, Belarus, Moldova, Estonia, Latvia, Lithuania, Georgia, Armenia, Azerbaijan, Kazakhstan, Kyrgyzstan, Tajikistan, Turkmenistan and Uzbekistan. Archives are chosen by the event's historical jurisdiction and current record custodian; a regional example does not replace local research.

The skill uses English instructions to save tokens. **The agent replies and writes reports in your language**, including English, Ukrainian, Russian, Polish and German. It quotes sources in their original spelling with a translation, and builds search queries in the languages of the records.

---

## What it does

- **Case intake and scope.** One research question, known facts, who may be alive, what is off-limits.
- **Reproducible registers.** Persons, artifacts, claims, relationships and a full search log (CSV), plus a final report template.
- **Historical jurisdiction model.** It resolves every event to the state, province, district, parish or civil registry *as of the event date*, not today's map.
- **Name-variant matrices.** Pre-reform Russian, Ukrainian, Polish, Romanian, German and Yiddish forms, patronymics, maiden names and transliterations.
- **Source strategy.** Originals first, then official catalogs, indexes, published document collections, and only then trees and forums as leads.
- **Evidence protocol.** Claims get explainable statuses, not percentages: `hypothesis`, `single-source`, `corroborated`, `strongly-corroborated`, `contradicted`, `unresolved`. Copies and mirrors of one record share an `independence_group`, so they never count as independent proof.
- **Identity resolution.** Namesakes stay separate `person_id`s until distinguishing evidence appears: house number, parents, godparents, exact birth date or military unit.
- **Optional SQLite snapshot.** Query a person's claims, trace supporting and contradicting records, or find unresolved links across several case folders. Edit the CSV registers and rebuild the private snapshot when needed. [Schema and SQL examples](references/register-sqlite.md).
- **Audit script.** It checks referential integrity and flags weak corroboration before you write conclusions. An independence group counts only when a cited artifact belongs to it, so corroboration cannot be declared into existence. It also checks IDs and statuses in the working Markdown report, if present; the agent checks the delivered HTML against the registers. A summary shows what is still uncorroborated or marked illegible.
- **Institutional requests.** Draft and, when authorized, send focused requests to archives, libraries, universities and museums using available email or official web tools. If needed, offer a supported mail integration or a ready-to-send letter. Record the outcome, avoid duplicate sends and treat replies as evidence. See [correspondence guidance](references/correspondence.md).
- **Archive request form.** An anonymized [CANO vital-record request template](assets/cano-vital-record-request.template.docx) preserves the supplied form's layout for an editable case copy. Verify the archive's current form and submission requirements before use.
- **Government services.** Choose an official civil-registration or archive request route, checking eligibility and how the result is delivered ([government portals](references/government-portals.md)).
- **Final report.** A complete HTML report is the default deliverable, with each relationship laid out edge by edge, contradictions, failed searches and concrete next steps. PDF is an optional export only when you explicitly request it.
- **Targeted indexed-record research.** Find relevant FamilySearch books by place or DGS through an existing lawful browser session, view specific records, and retain only evidence fragments permitted by the source. Local helpers search relatives, witnesses and name variants in saved fragments, preserving their context and file checksums. [Workflow and coverage limits](references/familysearch-indexes.md).
- **Local table indexes.** Search user-supplied CSV and XLSX tables using explicit name variants, and group rows by selected fields for review. Results retain file hash and row locations and do not establish identities or relationships. XLSX support requires optional `openpyxl` and `defusedxml`. [Instructions and limitations](references/table-indexes.md).
- **Connected FamilySearch MCP.** Use a connected server for structured searches, profiles, relatives and sources, and authorized tree changes with explicit scope and read-back. Keep indexed search separate from unindexed scan reading, and check the connector's actual browser, privacy and write capabilities. [Workflow and access limits](references/familysearch-mcp.md).
- **WWI source search.** Search GWAR reports, hospital, award and prisoner-of-war records by person or locality, compare settlement spellings across saved cards to decode a distorted place name, then locate the source image. [Workflow](references/ww1-search.md). Both helpers feed the existing artifact register and search log; they do not establish identities or kinship automatically.

Release history: [changelog](references/changelog.md).

## Install

With Node.js installed, you can use the optional [Skills CLI](https://github.com/vercel-labs/skills):

```bash
npx skills add https://github.com/DenisSergeevitch/ex-ussr-kinship-research
```

The CLI lets you choose your agent and installs into the current project by default; add `-g` for a personal installation across projects. See its documentation for current Node.js requirements.

Alternatively, clone the repository directly into your agent's skills folder:

```bash
# Codex
git clone https://github.com/DenisSergeevitch/ex-ussr-kinship-research ~/.codex/skills/ex-ussr-kinship-research

# Claude Code (personal skills)
git clone https://github.com/DenisSergeevitch/ex-ussr-kinship-research ~/.claude/skills/ex-ussr-kinship-research
```

For a single project, put the folder in `.claude/skills/` inside the repository. Most scripts need only Python 3 and the standard library. The optional `scan_montage.py` helper needs Pillow; `build_pdf.py` needs a Chromium-based browser.

### Pin or review a Git installation

For a fresh install at a [release](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/releases) or full commit ID, choose a new destination. Replace the example tag with the revision you want.

```bash
dest="$HOME/.codex/skills/ex-ussr-kinship-research"
git clone --no-checkout https://github.com/DenisSergeevitch/ex-ussr-kinship-research "$dest" &&
  git -C "$dest" switch --detach v1.86.0 &&
  git -C "$dest" rev-parse HEAD &&
  grep '^  version:' "$dest/SKILL.md"
```

Compare the full ID with the intended commit. The version in `SKILL.md` identifies the release, but several commits may share it. For an existing Git install, run these commands inside its directory, replacing the example tag with your candidate.

```bash
git status --short
git fetch origin --tags
git diff HEAD v1.86.0 --
```

Fetching leaves installed files in place. Review instruction and script changes and preserve local edits. To accept the reviewed revision, run `git switch --detach` with its full commit ID and check the ID and version again. Keep using the installed copy if you decline. Review new scripts before choosing to run them.

## Use

Describe the family question. The agent works from available information and continues while questions or access requests await a reply. For example:

- *"My great-grandfather was exiled to Kazakhstan in the 1930s. Help me find his parents in church records."*
- *"Here are scans of a marriage certificate and a soldier card. Check whether they are the same person and build the evidence chain."*
- *"Find the parish and the right FamilySearch film for a village in Podolia in the 1890s and read the births for the surname X."*

Keep private case data outside the skill's Git checkout. From the skill folder:

```bash
python3 scripts/init_case.py --case-dir ~/kinship-cases/my-case --research-question "Who were Maria's parents?" --subject-label "Maria"
python3 scripts/hash_artifact.py ~/kinship-cases/my-case/scans/marriage-1902.jpg   # SHA-256 for every saved artifact
python3 scripts/audit_evidence.py --case-dir ~/kinship-cases/my-case             # check registers before the final report
```

`init_case.py` refuses to create a case inside the skill folder, including with
`--force`. Git ignores common legacy case-folder names as an additional safeguard;
check staged files before contributing, especially if moving an existing case.

The agent prepares a complete HTML report, for example `my-case/report.html`, using `assets/report.template.html` or its existing tools. The default report opens with an interactive family overview. Switch to a generation tree, filter a branch, or search for a person and follow their links to the evidence. When the data allows, explore a timeline and play through dated events on an offline map. The full written report follows the charts and remains readable without JavaScript and in print. The tree follows the available evidence; missing relatives do not delay the report. Open it directly in a browser or share the HTML with its local images. Short answers may remain text or Markdown; an explicitly requested format takes precedence. A family-facing report does not imply PDF.

In **Places**, select a settlement to see its local and wider maps. Nearby villages have separate entries. The agent prepares maps from verified event locations, using local data first. In public research it can download missing [Protomaps](https://docs.protomaps.com/basemaps/downloads) areas during generation. The provider can infer the general area. Private cases stay local. The report makes no map requests when opened. Without detailed coverage it shows a schematic. [Map preparation and privacy](references/reporting.md#places)

Only when you explicitly request PDF, the agent can export the same HTML:

```bash
python3 scripts/build_pdf.py --html ~/kinship-cases/my-case/report.html --out ~/kinship-cases/my-case/report.pdf
```

This optional export needs Chrome, Chromium or Edge installed (or `CHROME_PATH`). With `--png-dir` it also renders pages to PNG for review if `pypdfium2` is available. HTML delivery needs no PDF renderer.

For PDF export, use local or embedded images. The exporter removes the unchanged viewer from the bundled template before validating the static report. It rejects other active HTML and network image sources; source links remain clickable. A failed render preserves any existing output PDF.

`build_pdf.py` prints its messages in English. With a Russian locale (`LANG=ru_RU.UTF-8`, or the Windows display language) they are in Russian; `KINSHIP_LANG=en` or `KINSHIP_LANG=ru` overrides the locale. Translations are in `scripts/locales/<language>.json`, keyed by the English message.

### Kinship charts

`kinship_charts.py` draws optional SVG charts from the case registers. Run it from the installed skill directory or use the script’s absolute path.

```bash
python3 scripts/kinship_charts.py --case-dir ~/kinship-cases/my-case --root P-0001 --lang en
```

| Option | Default | Effect |
|---|---|---|
| `--charts` | `all` | Comma-separated: `pedigree-landscape`, `pedigree-portrait`, `fan`, `hourglass`, `descendancy` |
| `--generations` | `7` | Generations to draw, from 2 to 12 |
| `--focus` | `--root` | Person at the centre of the hourglass |
| `--descendancy-root` | `--root` | Ancestor whose descendants are listed |
| `--href-template` | none | Link from each person box, e.g. `'#{person_id}'` or `people/{person_id}.html`; only `{person_id}`, relative paths, anchors and http(s) |
| `--lang` | `ru` | Labels and notes in `en` or `ru`; it does not follow the locale |
| `--out` | `<case>/charts` | Output folder, outside the skill folder; files are named `<chart>.svg` |
| `--overwrite` | off | Replace existing SVGs. Without it a repeated run stops before writing if any target file exists |

The charts are private working files and supplement the HTML report.

## Family trees in GEDCOM

[GEDCOM](https://gedcom.io/specs/) is a standard format for exchanging genealogical data between programs. When you ask the agent to build or export a tree, it prepares a local `.ged` file with source citations and evidence notes. The default is GEDCOM 5.5.1 in UTF-8 for compatibility; use another supported version, such as GEDCOM 7, when you or your chosen program require it.

An existing tree is research input and a set of leads, not proof of its relationships. The agent preserves the original file and keeps unresolved claims, unsupported details, evidence registers and the search log in the case folder. Exports follow the evaluated evidence and do not overwrite your files.

You choose the software. Installing tree applications, configuring MCP connections and automatically synchronizing external trees are outside the skill's scope. See [the GEDCOM workflow](references/gedcom.md).

## Repository layout

```
SKILL.md                         main instructions (workflow, hard rules, language policy)
references/
  source-strategy.md             source hierarchy, query patterns, catalogs, archive requests
  correspondence.md              recipients, mail integration, authorized sending and replies
  government-portals.md          civil-registration services and request delivery routes
  evidence-protocol.md           artifact assessment, statuses, identity resolution, conflicts
  ex-ussr-locale-guide.md        jurisdictions, name variants, calendars, record types by period
  browser-and-captcha.md         browsing, sign-in, one CAPTCHA attempt and hand-off, rate limits
  privacy-and-safety.md          living people, minors, DNA, sensitive findings
  seed-sources.md                curated starting resources with reliability classes
  censuses-by-year-and-place.md  censuses and substitutes by period and region: who is named, where to look
  field-lessons.md               practical lessons from a real case
  changelog.md                   release history
  research-coordination.md       resuming cases, coordinating parallel work, research overhead
  timeline-gaps.md               expected records by person, gap statuses and next checks
  search-result-validation.md    saved searches, catalog-vs-book discrepancies, archival reference errors
  metric-books-scans.md          reading parish register scans: transcription, register search, coverage
  table-indexes.md               searching and grouping rows in local CSV/XLSX/JSON record tables
  relatives-interview.md         preparing and recording interviews with relatives
  photo-search.md                finding, identifying, dating and storing photos
  russia-records-access.md       Russian ЗАГС certificates, repression and rehabilitation files, burials
  saint-petersburg-leningrad.md  St Petersburg, Petrograd and Leningrad: 20th-century urban routes
  moscow.md                      Moscow, its governorate and oblast: parish, revision and early civil records
  orenburg-chelyabinsk-verkhneuralsk.md  Chelyabinsk and Verkhneuralsk districts of Orenburg Governorate
  kuban-black-sea-cossacks.md    Black Sea Cossack Host and the Kuban: lists, parishes and settlers from Ukraine
  regional-source-routes.md      historical Belarus and Ukraine, by jurisdiction and record type
  regional-routes-mari-pavlodar-uzbekistan.md  regional routes for Mari El, Pavlodar and Uzbekistan
  armenia-south-caucasus.md      Armenia and the South Caucasus: names, communities and archives
  latvia.md                      Latvia: finding church books, revision lists and other records in Raduraksti
  uaroots.md                     UaRoots: from catalog or index to record
  habsburg-galicia-bukovina.md   Galicia and Bukovina under the Habsburgs and after
  chechnya-deportation.md        Chechen families: 1944 deportation, special settlement, names and renamed villages
  germany-forced-labour.md       Forced labourers in Germany 1941-1945: Arolsen Archives and German civil registers
  orphans-guardianship-adoption.md  Orphans, guardianship, children's homes, FZO schools and adoption: records by period
  bessarabia-moldova.md          Bessarabia, Moldova, MASSR and the Dniester borderland
  lithuania-belarus.md           Roman Catholic parish and consistory routes in historical Lithuanian–Belarusian lands
  estonia.md                     Estonia: parish books, surname index, revision lists, family registers, memorial books, cemeteries
  black-sea-germans.md           Black Sea German colonies: parish books, consistory copies and indexes
  mennonites-russian-germans.md  Russian Mennonites and Russian Germans: colonies, 1943-45 resettlement, Aussiedler, diaspora
  familysearch-indexes.md        targeted browser research, permitted local snapshots and coverage
  familysearch-mcp.md            connected tools, structured reads, scoped writes and verification
  ww1-search.md                  GWAR WWI person/locality search and source-image locators
  gedcom.md                      portable family-tree exports with sources and evidence notes
  reporting.md                   standalone HTML layout, SVG kinship charts and optional PDF export
assets/                          case intake, CSV registers, final report template,
                                 photos README template, research-state template, HTML report template (report.template.html),
                                 example ЦАНО vital-record request (cano-vital-record-request.template.docx)
scripts/                         init_case.py, hash_artifact.py, audit_evidence.py, build_pdf.py
                                 report_maps.py (offline Places maps and optional local GeoNames lookup)
                                 register_add.py (append register rows with next free ID and reference checks)
                                 build_register_db.py (optional private SQLite snapshot of case registers)
                                 familysearch.py, gwar.py, register_search.py, scan_montage.py (needs Pillow)
                                 htr_search.py (fuzzy name search in recognized page text)
                                 table_index.py (search and group rows in local CSV/XLSX/JSON indexes)
                                 kinship_charts.py (optional SVG charts from the registers)
                                 coverage_checklist.py (select coverage topics with shared guidance)
                                 find_sources.py (search the local catalogue by region or text)
                                 coverage_view.py (review prior searches in private CSV logs)
                                 gedcom_sources.py (list source leads in a supplied tree)
                                 check_gedcom.py (optional GEDCOM lint), and shared local analysis modules
scripts/locales/                 message translations (ru.json)
scripts/ca/                      root and intermediate certificates used only by gwar.py
evals/*.yaml                     trigger cases and reasoning/logic scenarios (discovery-and-logic.yaml and thematic files)
evals/behavior/                  offline research exercises and reviewer rubrics
tests/                           unit tests (python3 -m unittest discover -s tests)
```

## Responsible use

- **Family history, not surveillance.** The skill refuses to look up current addresses, phones or accounts of living people, and it minimizes their data in reports.
- **Access checks.** The agent may try an actual CAPTCHA once through normal controls in its internal browser when supported and allowed. If user action is needed, it opens the relevant tab when possible and provides the URL and required action; sign-ins are done by the user. No external solvers, protection bypass, paywall, geo-block or rate-limit evasion, or leaked databases. See [browser guidance](references/browser-and-captcha.md).
- **No uploads of your documents or DNA data** to third-party services without your explicit consent.
- **Sensitive findings** (deportation, repression, adoption, DNA surprises) are reported neutrally and only as far as the question requires.
- **Authorized correspondence.** The skill can send institutional requests through available tools when the user has authorized them; it does not ask again for an already authorized send. Connecting a mailbox alone does not authorize sending, attachments or paid services. Verify the current official contact and procedure, and keep credentials and private case correspondence outside the skill repository.

## Contributing

New sources are welcome in `references/seed-sources.md`. Record verified owner, jurisdiction, collection, provenance, IDs, access, restrictions and check date where known; mark gaps instead of guessing. Keep personal data out of examples.

The default search log is optional. If an existing or explicitly selected log cannot be read, the audit returns an error. When all selected logs parse cleanly, the summary lists artifact IDs without a search-log reference. Use the list to check unlinked finds. User-supplied material may appear there without any action needed. A second list, `finds_not_used_in_claims`, names finds logged as `found` that mention people of the case but support or contradict no claim or relationship. Read it before a report. It does not have to be empty.

Source-search helpers use Python's standard library and the existing case registers. Run `python3 -m unittest discover -s tests` to check local parsing, GWAR checkpoints, access failures, unresolved coverage and evidence registration against synthetic data. FamilySearch discovery and targeted viewing use the existing lawful browser session; its Python helpers analyze saved fragments. Keep private research files outside this checkout.

## License

[MIT](LICENSE) © 2026 Denis Shiryaev.

---

Maintained by Denis Shiryaev ([@DenisSergeevitch](https://github.com/DenisSergeevitch)).

Special thanks to [Viktor](https://tiulp.in/) for the conversations about using Claude for family-history research that helped inspire this skill.

Thanks to [Roman Sytnyk](https://github.com/RomanSytnyk) for his contributions to genealogical research workflows, GEDCOM analysis, regional archive discovery, historical source verification, handwritten record search and automated testing.
