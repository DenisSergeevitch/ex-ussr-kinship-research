# Evidence protocol

Read when evaluating sources, distinguishing namesakes, corroborating claims or preparing conclusions.

## Terms

- **Artifact**: a saved research object, such as a document, page, scan, database entry, photograph, letter, interview, extract or search result.
- **Claim**: one testable proposition drawn from one or more artifacts.
- **Evidence chain**: the path from an originating source to a claim. Copies and indexes of one original share a chain.
- **Independence**: no common originating document, shared informant or evident copying.
- **Identity candidate**: a distinct `person_id` that cannot yet be reliably merged with another.
- **Relationship edge**: a specific typed link between two `person_id` values, with evidence.

## Basic principle

Evaluate a particular record for a particular claim. The same source can strongly establish a document’s issue date yet weakly support a birth date reported decades later.

## Assessing an artifact

### 1. Provenance

Record what is available. Mark unknowns and refine them during research:

- Institution or owner of the original.
- Fonds, inventory, file, folio/frame and act number.
- Stable record identifier.
- Transmission from original to accessible copy.
- Access date and checksum for a saved local copy.

When numbering differs, distinguish archival folio and verso, printed page, PDF page, viewer frame and filename. Verify mappings: `2515.jpg` alone does not establish folio 2515. For part of an opening specify side or region. A new book beginning on the right does not change the attribution of the left.

Several frames may photograph one folio. Preserve each file’s provenance without counting rephotographed acts twice. Different hashes indicate different bytes. Identify the record by contents and locator. Leave suspected duplicates unresolved when uncertain.

Unknown provenance sharply limits evidential value, even for a convincing image.

### 2. Originality

Use these categories:

- `original`: physical original.
- `image-of-original`: scan or photograph of the original.
- `official-extract`: official extract.
- `index`: index or card.
- `transcription`: transcribed text.
- `derivative`: retelling, tree, article or forum.
- `unknown`: provenance unestablished.

An index locates an original. Inspect the image when available.

**Family pages.** Assess each item separately. A page’s narrative and dates are family testimony, with the relative who authored the page as informant. A document scan on the same page is an `image-of-original` with provenance such as “family archive, published on <site>”. Assess the document itself. If the page merely retells a document you have, assign the same `independence_group`.

### 3. Contemporaneity and informant

Record when the entry was made and who supplied the information. A death entry can be primary for death date but secondary for birthplace. An autobiography may directly attest self-identification yet reflect motive and error.

On a reissued certificate, preserve a dash in an official field separately from any pencil addition. Record the note’s position, hand and unknown authorship as appropriate. Cite the same scan for both observations. An unattributed note is a lead and cannot fill the official field or independently confirm the relationship.

**Counts and birth order in family testimony.** Preserve exact words. Separate total children, birth order and completeness of recall. “Five in all” does not mean “the fifth child”; “I remember three” establishes neither total births nor survivors. Failure to remember someone alone cannot establish that they died earlier. Keep clarifications with the earlier account and revisit dependent conclusions without guessing away conflicts.

### 4. Directness

- `direct`: explicitly names the tested relationship or event.
- `indirect`: inferred from combined features.
- `negative`: an expected record is absent under demonstrated complete coverage.
- `lead-only`: suggests a search direction only.

Read `claim_text` on its own when shortening an account. Check each role against the source. “The grandson described a postcard from his grandmother” leaves the addressee open. A caveat in `rationale` cannot repair a claim naming him as the recipient.

### 5. Legibility

Use `clear`, `partial`, `poor` or `unreadable`. Preserve the fragment, page and alternative transcriptions. Never turn a doubtful reading into an exact name.

For a crop in a conclusion/report verify it depicts the required entry with significant context, e.g. column heading or adjacent row. Mark a working copy without obscuring strokes. Preserve original and mapping under `field-lessons.md` §1 on file size/viewing conditions and targeted human reading. Search snippets may combine rows across entries. Verify material readings against the accessible page, or record the unavailable original as a limitation. Crop and original share one chain.

### 6. Independence

When using several records to corroborate a claim, check their contents and provenance: who reported the detail, where it came from and whether it was copied. The same parish, archive or scribe alone does not establish dependence. Different institutions or forms do not guarantee independence. If provenance is unclear, record uncertainty and continue. Failure to detect copying does not establish another independent chain. Investigate origins further where they could affect a material conclusion, without requiring a provenance audit of every document.

A marriage record may copy a birth date from an attached parish extract while independently documenting the marriage. The copied date adds no independent support for the birth. Assess the marriage separately without treating the entire document as independent or worthless. Check which event each field records before equating birth and baptism dates.

**One chain that looks like two.** Suppose a family note places someone with a merchant in village N. A shop record naming a merchant there may support the merchant’s identity. Place and occupation in that record do not independently confirm the person’s residence. Check namesakes and seek a source linking the person to the household. Set status for each claim separately.

**Military order referring to a list.** If the order cites “список вх. № …”, check the number against the list’s “Приложение к № …” heading or receipt stamp. Compare originating authority and date where given, person’s row and relevant column. Row numbers can change in copying. Keep both locators and context for the number beyond a row crop. Numbers can repeat in separate series. Even a verified citation does not prove that the family detail came from the list. If the order demonstrably copied that field, it shares one chain regardless of archival codes or custodians. The order can still be primary for its own directive. If number or list is unreadable or inaccessible, assert neither copying nor independent support. Seek a separately compiled record with the relationship field.

Existing CSVs give each artifact one `independence_group`. Split a compilation spanning several original lines into artifacts citing each entry. Copies of one entry share a group. `audit_evidence.py` counts distinct labels of linked artifacts without verifying each detail’s origin. For mixed cases explain dependence in `rationale` and keep a conservative status where another chain is unjustified. Multiple groups may support different parts of a compound claim without providing two complete independent chains. Split independently testable facts before grading, especially when they have different support. For a retained compound row, name the exact proposition covered by the status in `rationale` and state which parts remain open. A confirmed birth alone cannot corroborate a service record or a parent link. For `single-source` with multiple groups, the script warns on an empty or whitespace-only `rationale`. Nonempty text suppresses that warning without validating the reasoning. The researcher judges status and independence. Never inflate status or invent artifacts/groups to pass. Audit success does not prove historical independence.

Assign `independence_group` by originating chain, for example:

- `RGIA-F1343-D56-L12`: original file and all its copies.
- `FAMILY-ORAL-P0003`: accounts tracing back to one informant.
- `OBD-CARD-12345`: card and mirrors.
- `PARISH-BOOK-1902-ACT17`: parish entry, its index and a family tree copying the index.

Two URLs do not establish two independent chains.

Human, model and OCR readings of the same image remain one documentary chain. A reading check can improve transcription without creating a new `independence_group` or itself raising status to `corroborated`. For a disputed reading record prompts and extra context used. Repetition in the same chat is not independent verification. See `field-lessons.md` §1 on checking visual readings.

Compare `independence_group` ignoring case and outer spaces. Empty values form no chain. Preserve original spelling.

`scripts/register_search.py` imports indexes/cards as `directness: lead-only`, `originality: index`. Before the original is read and provenance checked it leaves `independence_group` empty. An audit warning means assessment is pending. Before using the material in a claim assign the underlying document’s group. Index, scan, mirror and repeat export share it. The internal `source_key` prevents duplicate snapshot import. It is not an independence group. A person ID inside an index is distinct from a case `person_id`. The same script’s optional `manual` mode saves researcher-described leads from other sources in the private case without contacting the site or verifying observations. Type and originality default to `unknown`, status to `lead-only` pending assessment. Ordinary agent tools can also maintain the registers.

For `manual`, provide JSON with resource/publication name (`source_or_domain`), search description (`query`) and observed findings (`items`). An `id` may be a local row label. Omit unknown reference codes, dates and fields. Example `manual.json`:

```json
{
  "source": "manual",
  "source_or_domain": "Example address directory",
  "query": "Reviewed page 12 for the research question",
  "items": [{"id": "page-12-row-3", "source_title": "Example address directory, p. 12", "snapshot": {"line": "Example source row"}}]
}
```

A `manual` item accepts separate `source_url` and `local_path`, or legacy `source_url_or_path`. The script uses existing register columns. Local paths in the shared column remain local. Relative copy paths resolve from case root. Supply another root explicitly as an absolute path, without searching parent directories for namesakes. For a registered local copy, `sha256` hashes its bytes by streaming. If unavailable, the hash remains empty with a qualification, and the note snapshot is saved separately. For a URL without a local-copy column the hash still covers the saved snapshot. `access_notes` identifies the hashed object. Optional `independence_group`, `source_type`, `legibility` and `person_ids` preserve researcher assessment without establishing provenance or identity. No people or claims are created. `originality` remains `unknown`, status and `directness` remain `lead-only`.

Register it with `python3 "/path/to/installed-skill/scripts/register_search.py" --case-dir "/path/to/case" --input manual.json --research-goal "<question>"`. Missing coverage yields `partial`. Describe known scope in `coverage` with `complete: true` or `false` and its boundaries. This does not claim coverage of the entire resource. Empty `items` with unknown coverage cannot establish a missing record.

Optionally recheck saved files with `python3 "/path/to/installed-skill/scripts/audit_evidence.py" --case-dir "/path/to/case" --verify-local-files`. It compares bytes against the recorded checksum. Mismatch is an error, unavailable copy a warning. JSON totals are in `summary.local_files`. Rows with only external links and no snapshot path, or with no hash, are skipped. For `register_search.py` output the check distinguishes copy hashes from JSON snapshot hashes. Relative paths resolve from case root. Another available copy cannot stand in for an explicitly recorded hash target. If `source_url_or_path` lists several locators separated by `;`, a single local entry is the hash target. Put whitespace after a separator following a URL so semicolons within the URL remain part of it. An existing literal file path takes precedence over list interpretation. With several local files, `matched` means one listed file has the recorded digest; it does not verify every listed copy or establish which object was originally hashed. If none of the available files matches, the warning asks you to identify the hash target (`unattributed`). Results concern tested bytes only. They do not establish completeness or provenance.

### Search outcomes

Use `result_status` in `search-log.csv` for the attempt’s actual outcome.

- `found` links a find to `artifact_ids`. It does not settle a claim.
- `not-found` means no match within the recorded scope. Older `no_results` rows have the same meaning.
- `partial` means only part of the planned coverage was checked. Preserve any finds and name the gap.
- `blocked` means an access barrier prevented the check. Describe the barrier in `blocker`. A recorded blocker takes precedence in coverage and follow-up summaries.

Note relevance, offline availability or a repeat reading in the existing details. The audit warns about unfamiliar nonempty values without changing the row.

## Claim statuses

### `hypothesis`

A research conjecture with no usable evidence yet.

### `single-source`

One evidence chain. It may be strong and direct, but lacks independent corroboration.

### `corroborated`

Requires:

1. At least two independent chains.
2. Both genuinely concern the same person/event.
3. No unresolved material contradiction.
4. `rationale` explains their independence.

### `strongly-corroborated`

Also requires:

- At least one direct record of established provenance.
- Coverage of key identifiers beyond repetition of a name.
- Alternative candidates checked and reasonably excluded.

### `contradicted`

Strong evidence conflicts with the claim. Preserve supporting material and explain why contrary evidence outweighs it or why the issue remains disputed.

### `unresolved`

Insufficient data, dependent sources or an unresolved conflict.

Status describes the result of verification. Keep useful `single-source` or `unresolved` findings and interim conclusions while seeking distinguishing evidence and exploring other branches.

When revising several claim statuses, an authorized second reader can check the relevant originals and claims before seeing the proposed conclusions. Share only permitted material. The rereading may expose overstatements but adds no independent evidence chain.

## Claim history

When replacing a nonempty `rationale`, `register_edit.py` saves the previous text in the private case’s optional `claims-history.csv` by default. Use `--no-history` when removing sensitive details or when the case should not retain earlier text. Existing copies remain unchanged. The log records the claim ID, the next sequence number for that claim, the old text’s date if supplied with `--previous-date`, the change date and the previous text.

## The `confidence` field

Use qualitative `low`, `moderate` or `high` and always explain in `rationale`. Confidence is neither status nor a probability. Avoid percentages and increases based on dependent copies. Audit warns on nonempty values outside that scale.

## Identity resolution

Never merge records on one feature. Compare:

| Feature | What to compare |
|---|---|
| Name and variants | Original and normalized forms |
| Date/age | Exact, approximate or calculated |
| Place | Settlement and historical jurisdiction |
| Parents | Names, patronymics, statuses |
| Spouse/children | Names and event sequence |
| Occupation/estate | Continuity or change |
| Address/household | House, street, homestead, neighbors |
| Military service | Unit, rank, induction place |
| Witnesses/godparents | Recurring social cluster |
| Signature/handwriting | Supplementary only |

If two people remain plausible, keep both `person_id` values and test candidates in parallel using distinguishing records. Continue other searches meanwhile.

If early death could distinguish namesakes, start with available death entries in the birth year and following year. Account for separate books, sections and actual coverage. Match the entry by parents, age, place and other distinctions. Verified death before an established later event excludes that candidate and leaves others to be checked. Look for reuse of a child’s name in subsequent births. Assess a family date alongside other evidence, calendar and possible name days (`ex-ussr-locale-guide.md` §5). Age and approximate birth year guide the search range. If exclusion rests solely on family memory, preserve that basis and uncertainty in the case.

Attributing a record to a person and proving a relationship edge are separate conclusions with their own sources. Established identity does not make all edges `corroborated`. A document explicitly naming kinship does not resolve namesakes. A patronymic suggests a candidate father without proving paternity. Keep `single-source` or `unresolved` until the edge meets the appropriate evidence criteria.

### Check life dates and parentage

To screen the existing registers for date conflicts, you can run `python3 scripts/audit_evidence.py --case-dir PATH --check-chronology`. Use `--json` for the same coded messages in `errors` and `warnings`. An error returns exit code 1. A warning alone does so only with `--strict`. The check leaves the records and their evidence grades unchanged.

| Code | Interpretation |
|---|---|
| CHR001 | Every supported death date precedes every supported birth date. |
| CHR002 | Even the earliest possible biological parent birth year is the same as or later than the child's latest possible birth year. Check identities, dates and link direction. |
| CHR003, CHR004 | All possible ages at the child's birth fall below or above the review limits (default 14–70 completed years). |
| CHR005 | Even the shortest possible lifespan exceeds 110 completed years. Check for merged namesakes. |
| CHR006 | The earliest possible birth is more than 366 days after the parent's latest possible death. Allow for posthumous births. |
| CHR007 | The year ranges admit conflicting orderings. Resolve date precision before drawing conclusions. |

Only CHR001 and CHR002 are errors. The other codes prompt review. Set nonnegative integer thresholds with `--min-parent-age`, `--max-parent-age`, `--max-lifespan` and `--max-posthumous-days` alongside `--check-chronology`. These defaults flag cases for review. They do not establish historical or biological limits.

- Use `birth_estimate` and `death_estimate` for the actual events. Distinguish baptism, burial and registration dates. Accepted forms include `1895-04-17`, `17.04.1895`, `1895-04`, `1895`, inclusive `1890–1895` (also hyphen or em dash), `before 1895` / `до 1895` and `after 1895` / `после 1895` (exclusive). A missing day or month spans its full calendar interval.
- Compare unmarked dates only on a common calendar basis. The helper uses Gregorian calendar arithmetic and performs no calendar conversion. Reconcile Old and New Style against the originals. Explicit calendar labels, dual dates, invalid values, free text and estimates such as `около 1895` or `about 1895` have no inferred bounds. Review these manually. The summary counts skipped nonempty estimates separately from blanks and lists their ten most common forms with digits replaced by 9 (`unparsed_date_forms`). Values that hold any text besides date words are counted together and never shown.
- Parent checks require `relationship_type=parent-of` (A parent, B child) and explicit `biological_legal_household=biological`. Contradicted links are excluded from both counts. `biological_links` counts eligible links even when dates are missing. `unchecked_parent_links` counts parent links skipped for a missing or different role, including `biological-or-legal-as-recorded`. Preserve the recorded role. An unflagged link may lack usable dates and does not establish kinship.

### Comparing proposed parents

Compare competing parent–child links in the existing case notes using identifying details, dates, places, source provenance and the roles each record actually states. Distinguish a conflicting reading from a conflict between identified people. A later marriage or a spouse named in a different record may explain an apparent conflict with parentage. Choose an available record likely to name the child with the relevant parent or to distinguish the families, and record what the result would resolve.

## Testing relationship types

### Parent and child

A birth, baptism, adoption or civil entry naming both is strong evidence. For corroboration seek an independent marriage, house register, census, military questionnaire, probate file, death or other family record.

When a claim changes, reconcile it with the relevant `parent-of` row and both people’s report entries. Check the named parent, child and role against competing candidates. Link a verified match via `claim_ids` and review supporting and conflicting evidence before reassessing status. The audit follows these links without requiring duplicate artifact IDs and flags a declared group left without backing. It cannot infer an omitted link from a patronymic, a shared child ID or free text.

### Spouses

A marriage entry is strong evidence. Supplement with children’s births, household lists, addresses and death entries. Cohabitation alone does not prove marriage.

### Siblings

Establish shared parentage for each person. A common surname, household or patronymic is insufficient.

Two independent baptism entries name the same parents, one for child A and one for B. Verify the parents’ identities beyond matching names and assess each parent–child link separately. Keep both `independence_group` values. If neither entry names the other child, explain in `rationale` why they form one complete chain for A and B sharing both recorded parents (`single-source`, possibly high confidence). A third baptism naming only child C adds no second chain for A and B.

Look for a family list explicitly naming A and B as children of that couple, or separate records that together establish the same links again. Check the origin of the relationship details before counting a second independent chain. A list naming only their shared mother can support the maternal links alone.

### Grandparent and grandchild

Establish and show each of the two parent–child edges separately.

In a longer line, well-supported edges above one that is still `hypothesis` or `unresolved` connect those people to each other, not to the subject. Along that path keep them as candidate ancestors, count documented generations only up to the open edge, and say so when an edge is only `single-source`.

Judge each path separately. In a pedigree with cousin marriages the same ancestor may be reached by several paths. An open or refuted edge on one path does not lower an ancestor who is also reached by another path whose every edge is supported. Name the path that carries the conclusion, and do not count two paths as independent evidence when they rest on the same record.

Prioritize the check that would settle the most. If an edge is refuted, withdraw only people with no other path to the subject, and keep their records.

### Adoptive, guardianship, step and household relationships

Preserve the source’s exact category. Never recast legal or household relationships as biological.

### DNA

Use only data supplied and authorized by the user. DNA matching is a distinct class of evidence but usually cannot alone establish an exact kinship path. External database uploads require separate consent.

**Independence groups.** Apply “Independence” to each claim. Repeat exports of one test or the same match on another platform do not corroborate independently. Conversely, do not place all results of one tested person in a single group. Assess matches and segments by origin and inheritance path. Matches to a relative and descendants may derive from one inherited segment. Multiple matches alone confirm neither a shared segment nor a particular ancestor. Check whether a match’s tree repeats an existing document or another tree before treating it as independent. A label such as `DNA-P0001-M0001` groups copies of a particular observation. Explain related segments and grouping limits in `rationale` under the mixed-artifact rule.

**Observation and inference.** Save available test/match IDs, service, date, known analysis version and reported metrics: total shared cM, longest segment, segment count and coordinates. Leave unknowns open. “The service reports this match and cM amount” can be `single-source` without establishing an exact kinship path. A path proposed from another’s tree remains hypothetical until substantiated. Apply “Claim statuses” to each claim and edge. DNA and document must support the specific tested relationship after examining independence and conflicts. A matching name or two source classes alone do not reach `corroborated`.

**Shared matches.** In a private log use internal IDs and record whose list was checked, the visible range and any thresholds. Distinguish an observed match, an explicit negative for a particular comparison and an unchecked pair. If the same four people appear in two shared-match lists, all six pairs among those four may still be unchecked. Record pair comparisons and segment evidence separately. The overlap alone cannot identify a common ancestor.

**Narrowing the common ancestor.** Compare relevant branches, places and periods of the match, recording tree gaps and provenance. Shared locality/surname are leads without establishing a line or the user’s place of origin. Tests of parents and established relatives can identify the inheritance side. Shared matches, geography or surname alone cannot assign a distant match to a parent’s side. Compare verified lines, parents’ tests and available segments ([FamilyTreeDNA explanation](https://blog.familytreedna.com/interpreting-family-finder-matches/)). A full sibling’s nonmatch alone neither establishes a side nor excludes distant kinship. Siblings inherit different segments ([Ancestry explanation](https://help.ancestry.com/hc/en-us/articles/53933347951507-Should-Other-Family-Members-Test-with-AncestryDNA)). Absence of a shared X segment alone also does not assign a side. An unsupported association between a match’s surname and a particular line remains `hypothesis`. Shared matches help select candidates. Compare segments and verify genealogies. Overlapping coordinates alone do not prove one inheritance path ([FamilyTreeDNA explanation](https://blog.familytreedna.com/family-finder-matrix-update/)). Y-DNA and mtDNA concern only direct paternal and maternal lines respectively. A shared haplogroup alone cannot identify a recent common ancestor.

**Ethnicity estimates** depend on reference populations and method version and cannot establish a particular ancestor ([FamilyTreeDNA method](https://blog.familytreedna.com/recent-and-ancient-origin-results/)). Many short matches may reflect distant ancestry, endogamy or chance. Their number alone proves no cause and does not exclude close kinship. Consider shared cM, segment lengths, data quality and multiple inheritance paths together. Avoid universal thresholds or automatic status upgrades ([FamilyTreeDNA matching methodology](https://blog.familytreedna.com/wp-content/uploads/2021/08/Family_Finder_Matching_WhitePaper.pdf), Relationship Estimation and Summary and Limitations).

**Working in DNA-service accounts.** Work within task and connection permissions without changing other people’s records. Make routine edits in the user-selected own tree or notes within existing authorization. For living matches keep only data needed for verification in the private case, preferably under internal IDs. Avoid copying unrelated profiles. Apply `privacy-and-safety.md` §§2, 4–6. Purchases and account settings require corresponding authorization. Asking someone for access to a closed tree or membership is external correspondence under `correspondence.md`. Account access alone does not authorize contact.

**DNA account access terms.** For automation respect service terms and existing permission for the specific method. For example, [GEDmatch terms](https://www.gedmatch.com/terms-of-service-november-22-2024/), read 13 November 2026, prohibit crawling pages to collect data and permit access termination for violations. The author of [#258](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/258) reported account deactivation after automated reading. If prohibited or terms are unclear, leave that method unavailable and continue with authorized material. If needed the user can supply relevant information obtained normally. Never switch accounts after refusal. Log restriction and resumption point under `browser-and-captcha.md` §8. For support contact see `correspondence.md`.

**Acceptance of raw test data.** Before suggesting a transfer to a specific service check current guidance for the feature and compatibility with the testing laboratory and format. [MyHeritage help](https://www.myheritage.com/help/en/articles/12852724-why-can-t-i-upload-my-dna-data-file), read 30 November 2026, stated that new uploads from other testing companies were unsupported. Its [matches help](https://www.myheritage.com/help/en/articles/12851902-how-do-i-get-dna-matches) mentions both its own tests and earlier uploads. A ban on new uploads does not erase existing matches. This check did not establish any account’s state. Record an unsupported transfer as a route limitation. Continue analyzing authorized material without making a new test mandatory. Transfer only within explicit consent for these data and the selected service, reusing existing consent under `privacy-and-safety.md` §§4 and 6. Third-party registration and setup belong to the user.

**Match list filters.** On 11 November 2026 the author of [#235](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/235) reported that combined Genotek tags narrowed the list and the “Общие родственники” filter updated after a delay. Before concluding zero results verify active tags and selected match in the filter heading. Mark an updating list or unclear filter unverified. On 20 November 2026 the author of [#301](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/301) reported that pressing Enter applied input as a tag that could match a place. Distinguish matches on surname from matches on place. The contributor also saw tree people load on scroll and internal search input fail to narrow the list. Verify filters and coverage under `search-result-validation.md` and account actions under “Working in DNA-service accounts”.

**“Possible common ancestor” fields.** On 30 October 2026 the author of [#128](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/128) observed Genotek cards repeating surnames and places from the match’s tree, with extensive lists for large trees. This observation does not establish the algorithm. Check each field’s provenance. Classify tree-derived restatements as `user-tree`, `derivative`, or preserve uncertainty if origins are unknown. Neither field label nor matching surname/place proves a common ancestor or that all matches belong to one branch. Use as leads under “Narrowing the common ancestor”. For access/actions see “Working in DNA-service accounts” and `browser-and-captcha.md`.

**Describing artifacts.** `source_type` can include `dna-match-list` (list of matches), `dna-analysis` (test analysis), `dna-admixture` (composition estimate) or `user-tree` (another user’s tree). Assign originality by actual provenance. Analytical retellings and user trees are `derivative`. Preserve the original observation separately. `directness` is claim-specific. A displayed measurement may be direct for the measurement and indirect for a relationship path. Assess scans inside trees under “Family pages”.

## Handling conflicts

1. Record the conflict as a separate claim.
2. Check whether the entries may concern different people.
3. Compare creation date, informant, provenance and directness.
4. Check calendar, rounded age, indexing errors and place-name changes.
5. Seek an independent record with a feature that distinguishes hypotheses.
6. Never average dates or choose the more appealing version.

When correcting a reading preserve the old and new readings, row/frame locator and basis. Separately reassess dependent identities, relationships, events and prepared exports. Prevent a corrected name from returning from an old report as another person. For targeted repeat searches see `search-result-validation.md`; for image checks see `field-lessons.md` §1.

Distinguish reading the entry, identifying a person, establishing an edge and establishing a biographical event. A later son with the same name does not establish that an earlier infant survived. These could be different children given a reused name.

## Negative findings

A negative search becomes evidence only with a clear expectation and complete coverage: known fonds, period, territory, survival and search method. Otherwise state “not found within the scope examined” and specify coverage and limits.

If a conclusion depends on selecting among namesakes, retain material candidates or links in existing case files. For an assessed candidate give the record and observed distinguishing feature such as father, household or age. Leave missing features unknown. Bound a sole-candidate argument to series and years actually checked. Revisit when distinguishing information or another plausible candidate emerges.

Track actual coverage, unread sections and gaps, and distinguish downloads, overviews and close reading under “Extended scan reading” in `research-coordination.md` and `search-result-validation.md`. Narrow or retract a negative conclusion based on the wrong range or parish.

Distinguish image defects from derivative-text defects. Zero OCR, HTR or draft transcription hits with poor legibility leave visual checking open. If material, record the limit in the existing log and choose a targeted check under `metric-books-scans.md`. When a significant field remains illegible on the image, limit conclusions to discernible marks.

## Connected tree for the reader

When the user requests only connected family, separate research candidates from the tree linked to the starting people. Documented internal links of another family do not establish its bridge to the user’s family. Never invent intervening generations for connectivity. In a research report present hypotheses separately with qualifications. A shared surname, settlement or witness role alone cannot connect families. Keep independent branches separate, even in the same village. Cite the evidence for any link across branches.

The task determines inclusion, which may permit documentary links or explicitly attributed family testimony. Preserve a family account’s provenance and evidential weight. Absence of a document alone neither removes an accepted link nor makes it documentary. For GEDCOM apply the separate export rules in `gedcom.md`.

Calculate each relationship from the selected reader’s perspective using both parent–child paths to the common ancestor and the count of steps on each. Age and chart position do not determine kinship. For people in the same generation, four steps from each to the common ancestor give Russian “четвероюродные брат или сестра” and English `third cousins`. For example, the grandson of the reader’s grandmother’s first cousin and the reader are each four steps from the common ancestor. For different generations prefer a clear path such as “grandmother’s first cousin” when a colloquial label is ambiguous. If a calculation is wrong, check affected labels while keeping each underlying edge’s evidential status separate. [FamilySearch cousin chart](https://www.familysearch.org/en/blog/cousin-chart).

After checking duplicates give a new relative satisfying inclusion rules a card and an evidence-linked relationship. A comment on another person alone is insufficient. Every displayed link should have a target card. If the user selected a findings feed, add the saved change by stable IDs and distinguish correction from new confirmation. Rebuilding does not make an old finding new.

## Minimum conclusion matrix

For each material conclusion include:

- Claim text.
- Status.
- Supporting `artifact_id` values.
- Independent groups.
- Contrary artifacts.
- Identification reasoning.
- Alternatives.
- Next step capable of changing the conclusion.
