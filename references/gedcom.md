# GEDCOM for portable family trees

Read for a supplied tree or a request to build or export one. [GEDCOM](https://gedcom.io/specs/) exchanges genealogical data. The user chooses their software and destination. This workflow does not select or install an application, set up MCP or synchronize an external tree. An available connection alone never initiates a write.

## 1. Format and inputs

- For a new portable `.ged` without other requirements use GEDCOM 5.5.1 and UTF-8. Honor a different supported version, e.g. GEDCOM 7, requested by the user or required by their application. Changing the header number does not convert 5.5.1 to 7. Follow the [selected version’s official syntax](https://gedcom.io/specs/).
- For a supplied file see [source-strategy.md §7](source-strategy.md#7-family-trees-and-user-databases) for preserving the original, provenance, ID mapping, hypotheses and limits of incomplete imports. GEDCOM encoding does not change a tree’s evidential weight.

## 2. Exporting results

On request, create a separate local `.ged` in the user’s chosen folder or case directory. Keep registers, queue, log and report in the case. A useful export can precede completion of all searches.

- For research results, export established people, events and kinship edges evaluated under `evidence-protocol.md`. Events and edges need at least `single-source`. Keep hypotheses and unresolved alternatives in the registers without exporting them as factual relationships.
- For format-only conversion, preserve the supplied tree’s assertions and relationships, including unverified ones, with provenance and status. Conversion neither confirms them nor subjects them to the threshold for new findings. Document actual transfer limits.
- Preserve existing source citations (`SOUR`) and cite the registers’ sources for new assertions. Use a readable `NOTE` for status and known claim or relationship ID. If a converted tree lacks a primary source, say so. Use `PAGE` for a known folio or entry. For interviews or unpaginated sources use the available locator in a citation or note. Never invent particulars. `QUAY` assesses the quality of cited data. Never automatically convert its number to `corroborated` or another research status.
- Assess each parent edge separately. If only the father is established, do not export his wife as the child’s mother without evidence. Represent the known edge, e.g. with a single-parent family.
- Preserve original spelling, date uncertainty, calendar and historical jurisdiction under `ex-ussr-locale-guide.md`. Never supply missing days/months or silently convert calendars. Keep details unsupported by the version in a note and case file and explain the limitation.
- Keep competing versions and their provenance in the case and mark the dispute in a note. Never present a disputed previously exported edge as confirmed or overwrite the user’s file with a new conclusion.
- Preserve the original when converting unknown tags or attachments. List omissions and preserve meaning in standard notes where possible. Avoid promising universal lossless compatibility. Handle file transfer, living people and sharing copies under the [privacy rules](privacy-and-safety.md). Local export does not publish the tree.

## 3. Checking and delivery

`audit_evidence.py` checks registers and report. Check GEDCOM version compliance, resolution of person/family/source pointers, and agreement of exported relationships, citations and notes with the registers using available tools. Report path, version and material transfer limits. Claim success in a third-party application only after checking the import. Missing applications or connectors do not block research or local delivery.

On 15 November 2026 the author of [#284](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/284) reported that MyHeritage imported GEDCOM 5.5.1 without an error but left event dates marked `@#DJULIAN@` empty. FamilySearch Genealogies displayed dates from the same file. Current importer support is independently unverified.

Keep the portable file with its calendar marker. If the chosen importer drops such dates and the user needs populated event fields, prepare a separate local copy. An unmarked 5.5.1 date is Gregorian. Use only a verified Gregorian equivalent in `DATE` and preserve original precision. Keep the original date, calendar, conversion basis and source in the event `NOTE`. If no reliable equivalent exists, retain the original date in the note and explain that the date field will be empty. See the [calendar guide](ex-ussr-locale-guide.md#5-dates-and-calendars). After an authorized import verify these event fields and notes under §4.

**Upload to the selected service.** As read on 30 November 2026, MyHeritage’s [tree transfer help](https://www.myheritage.com/help/en/articles/12851241-can-i-move-my-family-tree-from-one-family-site-to-another) described GEDCOM import as creating a new tree without merging with the existing site tree. Its [Basic plan page](https://www.myheritage.com/help/en/articles/12852458-what-is-the-myheritage-basic-subscription) described a 250-person total across all trees on one family site and distinguished viewing above the limit from restrictions on adding people. Neither establishes a specific account’s state or import result. Check the user-selected service’s current terms.

The author of [#373](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/373) reported on 23 November 2026 that GEDmatch rejected parentheses and commas in a tree title with “GEDCOM name is invalid” and accepted letters and spaces. This unreplicated observation suggests checking the title field for that error. It establishes no standard rule and does not warrant changing personal names, sources or notes. For an authorized replacement, back up using the saved original or an available export of the prior version. Verify authorized imports under §4. Delete only within explicit authorization. A plan limit does not authorize deletion or payment for an upgrade.

Optionally use local `scripts/check_gedcom.py` for selected rules on UTF-8 exports with a 5.5.1 or 7 header. It checks parsed lines and levels, basic header/trailer rules, unique XREFs, pointer resolution and known target types, reciprocal ordinary INDI/FAM links, selected NOTE/SNOTE and CONC differences, plus line lengths and literal `@` in 5.5.1. It checks date forms for selected events, `HEAD.DATE` and `CHAN.DATE`. For an exact 5.5.1 date with a year outside the event convention of 3–4 digits (optional `/NN`), a warning invites checking for a typo without failing the export on that basis. [GEDCOM 5.5.1](https://gedcom.io/specifications/ged551-with-inline-errata.html) separately specifies `YEAR` length 3–4, `YEAR_GREG` 3–7 and `DATE_EXACT` 10–11 characters. The helper does not fully validate these constraints or the total exact-date length. Other `DATE` contexts receive a consolidated manual-review warning. Schema, calendar validity, nonstandard extensions and other encodings are outside its full coverage. Exit zero means no errors found in scope. Warnings and unchecked areas remain. The helper is optional for delivery.

For 5.5.1 `CHAR UTF-8`, a character split between linked `CONC` lines can be reassembled in memory. The helper continues and reports affected lines as a warning. The source still has invalid UTF-8. Splits before `CONT` and other unrecoverable bytes produce an error position.

With `--case-dir`, the helper maps INDI to `person-register.csv` using `REFN` equal to `person_id`, then compares participants and statuses of `parent-of`, `spouse-of` and `spouse` with `relationship-register.csv`. It flags ambiguous IDs and malformed CSV. Missing ordinary parent rows or only statuses below `single-source` cause errors. An established row alongside a `contradicted` row for the same edge triggers a warning listing IDs and statuses. When a pair has no spouse row, a warning lists rows of other types. Only unestablished spouse rows produce an error. Established parent edges outside the exported person set do not require adding people for validation. For `PEDI birth` or `BIRTH`, participants and statuses get normal checks. Other `PEDI` values, disputed `FAMC.STAT` and adoption in that family produce a warning that parental comparisons for the affected child were skipped. Determine `biological_legal_household` relationship character from case evidence.

Warnings about possibly living people or selected dated/located events without `SOUR` flag review without blocking authorized local export or requiring renewed consent. The helper does not compare citations, notes, sources or evidence sufficiency. Omit `--case-dir` for format-only conversions preserving unverified relationships under §2. Passing does not establish compatibility or successful import into a particular application.

```bash
python scripts/check_gedcom.py <case>/tree.ged --case-dir <case>
```

## 4. When a selected importer rejects a file

For the user’s selected application or online service, distinguish standards compliance from importer support. The author of [#154](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/154) reported that Familio rejected a file accepted by a local parser. The cause and version-specific parser behavior were not independently reproduced. Treat this as a diagnostic lead.

Inspect the failing area against the header’s [5.5.1 specification](https://gedcom.io/specifications/ged551.pdf) or [GEDCOM 7](https://gedcom.io/specifications/FamilySearchGEDCOMv7.html):

- Preserve date precision, e.g. `ABT 1850` or `BET 1890 AND 1895`. Put event place in `PLAC`. 5.5.1 permits parenthesized date phrases, and 7 provides a `PHRASE` substructure. If unsupported, preserve meaning and provenance in a supported note and the case. Russian text in a date is not automatically a standards error.
- Check XREF uniqueness and link resolution. A Latin initial is not universally required: 5.5.1 allows an initial digit. If the application requires another compatible identifier, change declarations and references consistently in a separate copy with a mapping to original IDs.
- Escape literal `@` by doubling it in 5.5.1. In 7 double it only at the start of a string value. Preserve pointer delimiters. Check levels, stray blank lines and a line ending after `0 TRLR`. Use the format’s mechanisms for blank space within notes.

An existing export from the application can illustrate structure without guaranteeing round-trip import. Keep `SOUR` and actual producer information. Preserve places, sources, notes and `CONC` contents rather than imitating a sample’s appearance. For values and version limits see §2. A particular parser, second tool or new export from the user is optional for diagnosis or local delivery.

If needed isolate the issue in a small separate synthetic file without family data. [Familio help](https://services.familio.org/gedcom) says repeat import may replace information and delete previously imported people absent from the new file. Never upload a reduced test over an existing tree automatically. Check import mode and backup, and use a separate test tree within existing authorization. Preserve an agreed full result, including branches beyond the direct ancestral line.

Upload and contact support only at the user’s selected destination and within authorization under `privacy-and-safety.md` §§4 and 9. Connection alone grants no extra rights. After an authorized import compare material relationships, dates, sources and notes against the prepared file. Parser success, file acceptance and similarity to a sample cannot establish preservation in the target tree.
