# Locality guide for the former USSR, the Soviet Union and the Russian Empire

Use for historical boundaries, multilingual names, changes of script, calendars and archival jurisdiction.

## 1. Jurisdiction at the event date

Present-day borders do not determine custody of an old record. For each event, record:

1. Date or known range.
2. Historical state.
3. Administrative hierarchy on that date.
4. Religious or civil registration authority.
5. Present-day territory and likely successor archive.

Check administrative levels such as губерния, область, край, уезд, округ, волость, район, сельсовет, приход (parish), благочиние (deanery), воеводство, повет and district or municipal ЗАГС. If a district is missing on a modern map, check a directory for the record date. It may have been renamed or abolished. Current absence cannot establish scribal error. Keep possible corruption of the name as a hypothesis.

If place, period or parish is ambiguous, pursue several justified catalog routes and neighboring localities. Refine the jurisdiction as records emerge without waiting for a complete hierarchy.

Disambiguate homonymous villages by neighboring places, parish, river, railway station, district and coordinates together. Neighboring settlements may share a second name marked «тож» (“also”). Compare available population counts, composition and settlement origins. Compare social estate as recorded in documents of the relevant period.

### Place and parish at the event date

If a family birthplace conflicts with documents, check when the settlement arose and its earlier names in historical settlement lists, administrative directories and local publications of known provenance. A late official foundation date might reflect renaming or a new status. Absence from one list cannot exclude a settlement. Distinguish birthplace from residence.

Track household continuity, settlement identity and parish affiliation as three separate claims. Children of the same mother recorded under two place names may reflect a move or a change of parish. Look for both settlements on one dated survey sheet or in distinct entries of the same directory. Check each participant's role and place at the event date. A later map showing both places challenges a simple renaming story but cannot establish earlier boundaries.

Select nearby parishes from historical maps and catalogs of the relevant denomination. Modern coordinates or a radius such as 20–30 km can suggest candidates. They cannot establish the historical parish or bound the search. Check adjacent districts and other archives. An empty index at one archive cannot exclude books elsewhere.

[GeoNames](https://www.geonames.org/about.html) provides coordinates and name variants, draws on multiple sources including NGA, and accepts community edits. Treat it as a class C geographic lead. Verify entry provenance and the place's existence in the target year from historical sources. For illegible places in military records, compare a relevant sample of records from the same recruitment office with a historical list. There is no need to download all conscripts.

### Checking places with Wikidata

Use [Wikidata](https://www.wikidata.org/wiki/Wikidata:Data_access) as another geographic lead where useful. Search plausible forms and compare object type, coordinates, neighbors and jurisdiction at the relevant date. Use ordinary search or `wbsearchentities` and `wbgetentities` in the [Wikibase API](https://www.mediawiki.org/wiki/Wikibase/API) for targeted lookups. For redirects, keep the final link and the old QID if needed for reproducibility.

Record the useful QID and link, original spelling and distinguishing features in the existing search log. Leave a material discrepancy unresolved and handle access failures under `search-result-validation.md`. Establish historical jurisdiction and parish from dated sources in the previous section. Trace the Wikidata claim's source before counting it as independent of the same map or directory.

### Distorted or unidentified place names

When a name is missing from directories, maps and inventories, sounding similar is insufficient to identify a village. Compare several records:

1. **Keep the string as written** and inspect the image. Distinguish an original phonetic spelling or scribal error (“так в оригинале”) from a later indexer's misreading or OCR error. These call for different searches.
2. **Compare relevant records from the same unit.** Select available cards, lists or parish records from the same governorate and district, and the same volost when known, e.g. namesakes or fellow service members. Log useful spellings with record links. There is no need to collect all results for the volost. For GWAR cards use `scripts/gwar.py places` (see `ww1-search.md`, comparing place spellings).
3. **Compare with a place list for the unit.** Use parish book inventories listing affiliated villages, governorate settlement lists, volost directories and historical maps. A candidate must have existed in that unit on the document date.
4. **Explain the discrepancy with specific scribal mechanisms.** Consider phonetic spelling (voicing, missing or added vowels, unstressed о written as а), visually similar handwriting (т/п/н, и/н, ш/щ, dotted abbreviations), Russification (a Romanian or Polish saint's name in a place name), changed suffixes (-овка/-евка/-ицы/-ены/-ешты/-ауцы), case or agreement endings (-ова/-ина after «деревни» or «дер.» for a listed -ово/-ино or -ов/-ин), dropped prefixes (Слобода-, Ново-, Старо-) or abbreviation. Show which changes support the candidate. Avoid invented substitutions to fit a similar name. For vowel and ending changes, filter the period place list by a short start of the stem and try both о and а, e.g. «деревни Барсукова» (illustrative) for a listed Борсуково.
5. **Look for convergent spellings.** Several independently recorded variants from one volost that differ in different ways but point to one listed place are strong evidence. One form that resembles several villages is weak. Keep all candidates.
6. **Assess independence under `evidence-protocol.md`.** Cards derived from one list may repeat one reading even for different people. Person or URL counts cannot establish independence.
7. **Verify the candidate in a record.** The place identification remains hypothetical until the person or family is found in the candidate's parish register, revision list or family list. Limit a negative result to that candidate.

Keep the documentary spelling (`as_written`) and the interpretation with rationale and status separately in the registers. Track variants and checked candidates in the search log. Illustrative example: a card reads «Новоберезицы», absent from directories. Other cards from the same volost give «Новобережка», «Новоберезка» and «Ново-Березовка», converging on «Новоберёзовка» in the district's parish inventory. Check its parish registers and retain the similar village in another volost as an alternative.

## 2. Geographic scope

“Ex-USSR” covers all former union republics and territories that at the relevant time could have belonged to the Russian Empire, USSR, neighboring states or occupation administrations:

- Russia;
- Ukraine;
- Belarus;
- Moldova;
- Estonia, Latvia and Lithuania;
- Georgia, Armenia and Azerbaijan;
- Kazakhstan, Kyrgyzstan, Tajikistan, Turkmenistan and Uzbekistan.

For border families, consider Poland, Finland, Romania, Germany/Prussia, Austria-Hungary, the Ottoman Empire and other historical jurisdictions when there is a factual connection. For Galicia and Bukovina see `references/habsburg-galicia-bukovina.md`. For Bessarabia, Moldova, the Moldavian ASSR and Transnistrian districts of Podolia and Kherson governorates see `references/bessarabia-moldova.md`. For Chechen families and the 1944 deportation, including renamed villages, names and special settlements, see `references/chechnya-deportation.md`.

## 3. Preserve original names and derive variants separately

For each name form keep:

- `as_written`, the exact source string;
- `normalized`, the research form;
- language and script;
- the rule or reason for the variant;
- confidence.

### Common sources of variants

- Pre-reform Russian spelling and final hard signs.
- Russian, Ukrainian, Belarusian and Polish forms of a Christian name. In western Belarus try locally plausible forms such as Józef / Язэп / Иосиф / Осип or Szymon / Сымон / Семён. Compare nearby entries before trying a surname with or without `-ук`. Check the column and full phrase before treating an ending like `-овна` as part of a surname. A patronymic and a surname variant have different meanings. Neither identifies a person alone.
- German, Yiddish/Hebrew, Armenian, Georgian, Romanian, Baltic or Turkic forms.
- Russification or restoring a local-language form.
- Full, abbreviated, colloquial or omitted patronymic.
- Gendered surname endings. Where justified try «-ских» / «-ский/-ская», reported by the author of [#92](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/92) on 30.10.2026. A shared stem cannot establish identity or migration direction.
- Double surnames, birth surnames, or surnames from a stepfather or husband. For a reported change, record who used each surname, when and on what evidence. A child's later surname can help locate a household without becoming an alias of either parent.
- Alternating surnames across acts without «он же» (also known as). If indicated, try surnames appropriate to the target event. A marriage and the children's records may use different forms. Keep each with its source. Select useful variants for each event rather than exhausting the set. A mother or wife's known surnames and her parents' details can help find a couple. Her birth surname may also vary. Resolve identity from multiple distinguishing features (`evidence-protocol.md`, identity resolution). A common village surname, shared household number or baptismal sponsors alone cannot establish one family. For Geneteka see `source-strategy.md`, Geneteka section.
- Household names, diminutives and pseudonyms.
- Scribal, OCR and later indexing errors.
- Changes between Arabic, Latin and Cyrillic scripts in certain republics.
- Without a stable surname, check if an index placed the father's name in the surname field or used «Имя Имя-отца» or «Имя-отца-оглу». This may help with Crimean Tatar records. Establish the form from the entry, without assuming ethnicity. Link a later surname or different renditions of a name only as hypotheses.
- If an apparent patronymic conflicts with the father's established name but other evidence links the record to the family, consider a hereditary byname derived from an ancestor's name or nickname. Compare the father, grandfather and other relatives' records. Preserve `as_written` and separate candidates. Agreement with the grandfather's name alone is a lead. Check distinguishing household and marriage details and other explanations under `evidence-protocol.md`, identity resolution.
- When comparing nineteenth-century revisions with the 1920 census for Bashkir settlements in Ufa and Orenburg governorates, a contributor used the stem of a later surname as a given-name search variant in earlier records. Compare household composition, dates and place. Keep the surname derivation hypothetical until verified. The same spelling may be a surname, patronymic or settlement. Use column and context to establish its role. [Contributor's observation in #162](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/162).
- Different Latin transliteration systems.

If a birth or baptism name conflicts with later records, preserve each form and its source. The author of [#304](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/304) reported such a discrepancy in one case. Check variants supported by documents or linguistic context, including a component of a compound name where it might have been used independently. A proposed name translation or patronymic selects a search hypothesis. Verify identity against dates, places, parents and other relatives. Keep namesakes, misreading, scribal error and name change as alternatives under `evidence-protocol.md`. A name alone cannot establish ethnicity or denomination.

When evidence suggests alternate forms of a parent's name, try the children's patronymics that might derive from each. Select combinations useful for this search and preserve original spellings. The link remains hypothetical pending documentary identity checks. For regional variants of Jewish names consult [JewishGen Given Names Data Bases](https://www.jewishgen.org/databases/givennames/). Its introduction and [coverage table](https://www.jewishgen.org/databases/givennames/status.htm), read on 23.11.2026, describe uneven regional development. The table dates to 2003. It cannot establish current completeness. A dictionary equivalence alone cannot establish a relationship.

### Case, transliteration and mixed scripts

Keep original spelling for local comparisons. Build search keys separately for the tool's actual capabilities.

- **Case.** Standard SQLite's built-in `lower()` handles only ASCII, and `LIKE` is case-sensitive outside ASCII by default. For Cyrillic, use Unicode-aware comparison such as Python `str.casefold()` on both strings. Keep the original record spelling alongside the key. [SQLite `lower()`](https://sqlite.org/lang_corefunc.html#lower), [SQLite `LIKE`](https://sqlite.org/lang_expr.html#like), [Python `casefold()`](https://docs.python.org/3/library/stdtypes.html#str.casefold).
- **Transliteration and word order.** Use known spellings and search behavior to choose forms, e.g. Evgeniy/Evgeny or Dmitriy/Dmitry. Try `First Last` and `Last First` when word order affects the field. See section 4.
- **Mixed scripts.** When parsing names or pseudonyms, use a pattern supporting the relevant letters, diacritics, spaces, hyphens and apostrophes. ASCII mode restricts Unicode matching. Check lookalike Cyrillic and Latin characters against the original and retain distinct variants. [Python Unicode matching rules](https://docs.python.org/3/library/re.html#regular-expression-syntax).

### Given-name dictionaries

For Russian given names consider N. A. Petrovsky's «Словарь русских личных имён» ([publisher's description and indexes](https://slovari.ru/default.aspx?p=312&s=0)). Check the individual entry and labels for each form. Cite the edition or link. Use it to find search variants and verify against records. Historically related names can function as independent given names. Preserve source names and patronymics, and avoid merging people on dictionary relationships alone. Use dictionaries appropriate to other languages and traditions.

## 4. Practical query matrix

For a key person choose useful combinations based on known details and how the search works:

1. Full surname, given name and patronymic.
2. Surname and initials.
3. Given name without patronymic.
4. Birth or previous surname.
5. Masculine or feminine surname ending, if applicable.
6. Pre-reform and modern spelling.
7. Cyrillic and justified Latin transliterations.
8. Local-language form.
9. Year range reflecting estimated age, rounding and collection coverage.
10. Name plus spouse, parent or child.
11. Name plus old and new place names.
12. Name plus occupation, social estate, military unit, conscription or evacuation place.

Log variants actually used, including unsuccessful searches, in `search-log.csv`. The matrix need not be exhausted in each database.

Comparing significant variants' result counts with identical filters can suggest a further check. Counts depend on collection coverage, duplicates, OCR and search mode as well as surname frequency. Prioritize a form or regional cluster using the family's place, time and other evidence. Counts cannot establish an original surname, origin or kinship. If the comparison influenced the plan, log the database, filters and date in `search-log.csv`.

### Databases with exact field matching

Choose name forms under section 3, `SKILL.md` step 4 and `field-lessons.md` section 2 on name traps. For exact-match searches (ОБД «Мемориал», GWAR, books of memory):

1. **Try useful combinations.** Changing one field at a time may miss records with several variant fields when all filled fields must match. Select combinations by language, period and known documents, extending them where useful. For example, Георгиевич, Егорович and Юрьевич can be hypotheses about the father's name. They do not prove identity or interchangeable legal names. An exhaustive cross-product is unnecessary.
2. **Track commonly confused names as separate hypotheses.** Mark these in the log and verify that each hit identifies the same person.
3. **If a surname may be unrecognizable**, search given name and patronymic without surname in the relevant year or place. Filter results locally by year, place and surname similarity.

## 5. Dates and calendars

- Preserve the date as written and a separate normalized field.
- Identify the calendar as `Julian`, `Gregorian`, `unknown` or another specified calendar.
- Explain conversions and any use of a modern-calendar birthday.
- During transitions, institutions and territories could use different calendars. For Galicia and Bukovina, Austrian jurisdiction alone cannot identify a register's calendar. Check denomination, period and the specific book's practice. Treat a 12–13-day difference as a hypothesis (`habsburg-galicia-bukovina.md`, section 3).
- In Julian dates, the Gregorian offset is 11 days from 29 February 1700 through 28 February 1800, 12 days from 29 February 1800 through 28 February 1900, and 13 days from 29 February 1900 through 28 February 2100 ([USNO calendar rules](https://aa.usno.navy.mil/faq/calendars)). Under the [decree introducing the Western European calendar](https://projects.rusarchives.ru/statehood/08-34-dekret-kalendar-1918.shtml), 14 February followed 31 January 1918 in Russian civil use. If a later record, register or inscription differs from a parish entry by precisely the period's offset, check calendar conversion. The offset alone does not establish identity. Keep both dates with calendars.
- For transitional Russia, check book headings, calendar labels and independently dated events. Church and civil registers may have continued in parallel. A name matching the saints' calendar is a weak clue. Verify the record's calendar separately.
- **Weekday check for an uncertain year or month.** When a filename, catalogue label or missing heading leaves the year or month of a register section in doubt, compute the weekday of its baptism dates for each candidate. Convert Julian dates to Gregorian first. Where the parish usually baptized on Sundays, a Sunday cluster may favor one candidate. Check feast days and local practice before relying on the pattern. Use baptism dates, not birth dates, and enough entries to see a pattern. Some years share the same calendar, so weekdays alone cannot choose between them. Without a cluster the check is inconclusive. Confirm against a heading, dated certification or adjoining section.
- If one day of discrepancy remains after conversion, verify the period's offset and whether both records concern the same event. Keep birth, baptism and later celebration dates separate.
- Compare a later birth date against baptism and registration dates in the parish book. If the source calendars are established, compare converted dates and nearby birth entries, including preceding days. This may yield a candidate. Keep all original dates and field names, then test identity by family, place and other distinguishing details.
- A family date may be a name day. If consistent with the name, parish calendar and family practice, check the saint's feast and nearby birth entries, including the preceding days. Distinguish the celebration's year and calendar from the register's calendar. Verify this explanation against parents, baptismal sponsors and other records.
- Census, military card or death ages may be rounded. Record a derived birth date as a range.

## 6. Record types by period

### Russian Empire and neighboring jurisdictions

- Parish registers and civil acts.
- Premarital inquiries and marriage-act attachments. Use series names in `field-lessons.md`, section 1 on marriage investigations and premarital inquiries.
- Confession lists.
- Revision lists (ревизские сказки), supplements and corrections.
- Emancipation charters (уставные грамоты), redemption files and related land records.
- Family and household lists.
- Censuses.
- Recruitment and military records.
- Austro-Hungarian conscription lists and service records (Musterungslisten, Grundbuchblätter) for people born in Galicia or Bukovina.
- Land cadastres (Josephine 1785–1789, Franciscan 1819–1820, and later cadastral series separately).
- Nobility, merchant, townspeople and other estate files.
- Address calendars, provincial reference books (памятные книжки) and staff lists.
- Education, court, notarial and inheritance files.
- Resettlement and emigration records.
- Periodicals, obituaries and notices.

### USSR

- ЗАГС civil acts and duplicate certificates.
- House registers and rural household books.
- Passport issuance and population registration.
- Personnel questionnaires and files.
- Military registration, awards, casualties, captivity and demobilization.
- Maternal awards from 1944 and related questionnaires as leads to children. See `field-lessons.md`, section 9, for conditions and limits.
- Evacuation, special settlement, deportation and filtration.
- Repression and rehabilitation files.
- Communist Party and Komsomol records.
- Censuses and voter lists.
- Membership lists and registration files of religious communities.
- Cemetery registers and books of memory.
- Address directories and local newspapers, including notices opening divorce proceedings. Article 24 of the [8 July 1944 decree](https://sun.tsu.ru/mminfo/2020/000462771/1944/1944_037.pdf) provided for local newspaper publication. Paragraph 3 of the [10 December 1965 decree No. 4238-VI](https://meganorm.ru/mega_doc/dop1/75/ukaz_prezidiuma_vs_sssr_ot_08_07_1944_red_ot_07_05_1986_ob/0/ukaz_prezidiuma_vs_sssr_ot_10_12_1965_N_4238-VI_o_nekotorom.html) removed this requirement. Check individual issues for notices. See `source-strategy.md`, civil registration after 1918.

### Post-Soviet period

Access to civil acts and archive files depends on country and elapsed time. Check current official requirements during research and record any proof of kinship that may be needed.

## 7. Denomination and community

Before civil registration, the relevant registrar might be Orthodox, Catholic, Lutheran, Reformed, Jewish, Muslim, Armenian Apostolic or another parish/community. Use denomination as a sourced archival clue. An old entry does not establish a person's present religious or ethnic identity.

Check inventory coverage and custody by denomination:

- **Old Believers and Edinovertsy.** Under the Russian Empire's 1874 rules, police kept Old Believers' marriage, birth and death registers ([collection of laws, §§ 21–25](https://azbyka.ru/otechnik/sekty/sbornik-zakonov/)). Look in police and provincial government fonds, e.g. [Tula Governorate district police inventories](https://guides.rusarchives.ru/funds/128/uezdnye-policeyskie-upravleniya). Also check [parish register collections](https://guides.rusarchives.ru/node/77489) for Edinoverie parishes.
- **Muslims of the Orenburg Mohammedan Spiritual Assembly.** The [National Archive of the Republic of Bashkortostan guide](https://guides.rusarchives.ru/funds/94/orenburgskoe-magometanskoe-duhovnoe-sobranie-1788-1917-gg) describes assembly documents, fond И-295. Search relevant inventories by mosque, settlement and period. Identify language and script before reading.
- **Kingdom of Poland civil acts** from 1826. Witnesses to the act (`świadkowie`) and baptismal sponsors (`rodzice chrzestni`) have distinct roles, although the same person could serve in both ([State Archive in Kalisz](https://www.kalisz.ap.gov.pl/wystawy-on-line/nadaje-ci-imie)). Designate witnesses as sponsors only where the text says so.
- **Western governorates.** Changes in ecclesiastical jurisdiction guide inventory choice. The [Orthodox Encyclopedia](https://www.pravenc.ru/text/2581048.html) describes the 1839 Council of Polotsk and uneven implementation, with a specific qualification for the Chełm diocese in the Kingdom of Poland. The [17 April 1905 Old Style provisions](https://docs.historyrussia.org/ru/nodes/529556-vysochayshe-utverzhdennye-17-aprelya-1905-g-polozheniya-komiteta-ministrov-ob-ukreplenii-nachal-veroterpimosti-2) guide searches for later changes of affiliation. Compare different authorities' books for a specific village using dates, inventories and parish maps. The 1839 and 1905 events are leads. Verify an individual's denomination separately. For reception into a church see `field-lessons.md`, section 2.

## 8. Migration scenarios

Trace the sequence of places for:

- moves within the empire;
- Stolypin-era and earlier resettlement;
- First World War refugees;
- revolution and civil war;
- collectivization, dekulakization and special settlement;
- deportation of peoples;
- evacuations in 1941–1945;
- military captivity and forced labor;
- postwar repatriation;
- labor migration and assigned employment;
- late Soviet and post-Soviet emigration.

Check departure and arrival points, adding transit stops when a document or a specific hypothesis supports them.

For a material move, keep each dated place and its role: origin, departure, transit, arrival, residence or registered affiliation. Distinguish event location, period jurisdiction/parish and current custodian. A later act in church B naming residence L and parish A does not assign either parish to an earlier birth there or identify a different family. Use period evidence and keep uncertain people/places separate.

Select plausible departure, arrival, family, land or registration records by the question and actual holdings. Follow a useful reference to its description and accessible contents. A petition or surname-only index cannot establish completed travel or identity; a decision number is not automatically an archival file number. Compare distinguishing details and provenance across stops under `evidence-protocol.md`. Keep actual checks, access limits and the next discriminating source in the existing plan; a separate map or exhaustive stop-by-stop search is unnecessary.

## 9. Archival citation

Where possible, record:

`Archive, fond, inventory, file, folio/verso or frame, file title, inclusive dates, act number, catalog URL, access date.`

These details make a screenshot or retelling independently traceable.
