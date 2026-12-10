# St Petersburg, Petrograd and Leningrad: a twentieth-century urban biography

A guide for families who lived in St Petersburg and Leningrad between the 1900s and the 1960s. Routes were checked by an agent on 22 November 2026 from outside Russia, without a Russian network exit unless noted. Terms, prices and page addresses change: verify them on the site itself before paying or concluding that a record is absent. For access restrictions and CAPTCHA see `browser-and-captcha.md`; for evaluating sources see `evidence-protocol.md`.

## 1. Order of work for one resident

Choose steps by the question; there is no need to go through everything.

1. Address and occupation by year: city directories (§4), medal cards (§3), the «Блокада» memory book (§5).
2. Employment records: unclaimed work books and personnel files in ЦГАЛС, personnel files of district soviets and institutions in ЦГА (§2).
3. Household by address: house registers and their indexes, taxpayer lists of 1923–1929 (§2).
4. Death and burial: burial registers by cemetery (§2), the «Блокада» memory book.
5. Repression: «Возвращённые имена» and «Ленинградский мартиролог» (§5), then the file at its custodian under `russia-records-access.md`.

An address, medal or directory entry yields a candidate; it does not establish kinship. Assess relatives at a shared address under §6.

## 2. St Petersburg archives (spbarchives.ru)

The portal combines ЦГА, ЦГИА, ЦГАИПД, ЦГАЛИ, ЦГАНТД, ЦГАКФФД and ЦГАЛС. On 22 November 2026 the catalogue opened without a Russian network exit.

**Cross-archive search** by file title works without signing in:

`https://spbarchives.ru/infres/search?p_p_id=archiveStoreSearchPortlet&p_p_lifecycle=0&p_p_state=normal&p_p_mode=view&_archiveStoreSearchPortlet_query=<query>&_archiveStoreSearchPortlet_searchInFields=on&_archiveStoreSearchPortlet_cur=<page>&_archiveStoreSearchPortlet_delta=75`

- Each hit is a block with the classes `table-cell first`. Results are ranked by words, so filter them with a regular expression for the surname or address.
- File card: `https://spbarchives.ru/infres/-/archive/<archive>/<fond>/<opis>/<file>`, where `<archive>` is the archive code (e.g. `cga` for ЦГА) and the fond keeps its prefix (`R-…`). The card gives covering dates, the number of sheets, and digitization and access status.
- The default search is by title. The "по распознанным образам" option searches the OCR of digitized files; verify its hits against the image.
- Send requests one at a time with pauses, following `browser-and-captcha.md` §7.

**Viewing images.** The "Просмотреть образы" button requires signing in to the portal (ЕСИА only; the user signs in). After that, terms differ by file:

- some files open free of charge after sign-in (22 November 2026: ЦГА ф. Р-10372 burial registers for 1942, status "Свободный доступ");
- for others the portal shows "Просмотр оцифрованных документов является платной услугой" (22 November 2026: house registers, ф. Р-7965). The portal states the price after sign-in. Pay only with the user's explicit consent.

**Copy prices** (from the archive's price list as of 22 November 2026; verify before ordering): an archival copy or an electronic copy with an electronic signature costs 297 ₽ per sheet; own photography in the reading room costs 26 ₽ per sheet, up to 100 sheets a day; an information letter costs about 1,331 ₽ per person. For files of dozens of sheets, photography in the reading room by a hired researcher is usually several times cheaper than copies: `correspondence.md` §5.

**Fonds and series for an urban biography** (verify references on the card):

| What | Where | What it gives and caveats |
|---|---|---|
| Unclaimed work books | ЦГАЛС, fonds of liquidated enterprises (find the series of work books in the fond's inventory) | Covering dates in the title are often "year of birth – date of dismissal". A work book never handed to its owner may be held by the archive rather than the family. Test identity with a namesake by year of birth and workplace. |
| Staff personnel files | ЦГА: district soviets, the health department, institutions; ЦГАЛС: liquidated enterprises, shipping companies | Questionnaire, autobiography, place of birth, family. For the 75-year restriction see §7. |
| Party personnel files | ЦГАИПД, «Коллекция личных дел», ф. Р-1728 | The catalogue gives no year of birth; compare several files of namesakes at the archive. |
| House registers | ЦГА ф. Р-7965 («Коллекция домовых книг»), one series per district or section; take the series number from the fond card | Search for «Домовая книга прописки граждан по адресу: <street>, д. <number>». Do not confuse identical street names in different districts and in the suburban towns. A note «Неудовлетворительное физическое состояние» can close the file until conservation. |
| Indexes to house registers | ЦГА ф. Р-7965 (22 November 2026: one district only) | xls tables with full name, year and place of birth, and dates of arrival and departure. Other districts have no index yet; a missing index does not mean a missing register. |
| Taxpayer lists, 1923–1929 | ЦГА, financial inspection fonds (verify the series on the card) | One file covers several houses on a street; a house number may be written differently (5/7 and 7/5). |
| Burial registers | ЦГА ф. Р-10372 оп. 1, by cemetery, year and letter | Some years and cemeteries are digitized; others are often «Не оцифровано». Choose the file by the surname's initial letter and month of death; burial could fall in the following month. |

## 3. The medal "For the Defence of Leningrad" (medal.spbarchives.ru)

Civilian recipients of 1943–1945 (by the site's account, more than 525,000 of 600,000). Works without sign-in and without a Russian network exit (22 November 2026).

- Search: `https://medal.spbarchives.ru/search?fio=<surname>`; advanced: `&advancedSearch=true&yearRange=true&birthYearFrom=<year>&birthYearTo=<year>&page=<n>`. A result row gives full name, year of birth, workplace and `docId`.
- Person card: `/person?docId=<id>`: year of birth, workplace, certificate number, decision and date.
- **The home address appears only on the image of the personal card**, not in the page text. The first card image is `/image?imageId=<id>`; `&type=view` returns a thumbnail. The server sometimes returns a truncated file; if a retry gives the same size, mark the card as unread.
- To look for a relative by address, read the address from the cards of every namesake of suitable age and compare it with the known address (§6). The medal was awarded from 1943, so people who died in 1941–1942 are absent.
- Some persons' cards are hidden below the name on the site; this is not a negative result.

## 4. City directories «Весь Петербург» and «Весь Ленинград» (National Library of Russia)

General rules for reading directories are in `source-strategy.md`, "City directories «Весь …», address calendars and regional handbooks". This section gives the St Petersburg routes.

- Issue indexes: `https://nlr.ru/cont/v_p/<year>.php` (1894–1917) and `https://nlr.ru/cont/v_l/<year>.php` (1922–1935). On an issue page, links lead to sections and letters of the alphabetical list of residents in the Vivaldi viewer: `https://vivaldi.nlr.ru/<bx…>/view#page=<N>`. In pre-revolutionary issues letters recur in several sections; the residents' list is usually the third block of letters.
- **Combined residents' index for 1922–1935:** `https://nlr.ru/cont/v_l/oglav.php` gives, for each letter group (А, Ал, … Ни, …), links to the start of that group in every issue. The 1932 issue is missing from the index.
- A page image without the viewer interface: `https://vivaldi.nlr.ru/<bx…>/page/<N>/image/<scale>` (JPEG; the server accepted scales 100–400 on 10 December 2026; 150 is enough for OCR of small Soviet type). These issues have no text layer.
- Local OCR: tesseract with `rus` gives usable surnames if the page is cut into columns (2–3 for Soviet issues, 3–4 for pre-revolutionary ones) with `--psm 6`. Include endings and spelling variants in the regular expression (e.g. male and female forms, -ов/-овъ, е/ѣ) and typical misreadings of abbreviations («Аздр» for «Алдр» = Александр).
- **Verification:** crop each OCR hit by the word's coordinates (tesseract `tsv`) and read it by eye. Register the line as read, not the OCR. Until then it is only a lead.
- Coverage: the residents' list did not include everyone. Young people without their own housing, hostel residents and some workers could be missing, and the lists of 1933–1935 are shorter. A missing surname does not disprove residence. A corner house number could be printed differently (5, 7, 5–7).
- Load: download only the pages needed, with pauses; do not bulk-download issues.
- **Pre-revolutionary issues** use smaller type: scale 100 gives about 960×1510 and unreadable OCR; use 300–400. Running heads (e.g. «Абрамовъ … Агаповъ») are not present in every year (1903 has page numbers only); find the page for a surname by the first surnames at the top of the columns. A letter in the issue summary leads to the start of the group; the surname sought can be 10–15 pages further on.
- **Case.** On large images surnames are recognized in capitals («АГАФОНОВЪ»), in Soviet issues in lower case. Search case-insensitively and with variants for ъ/ь and ѣ.
- **Temporary files for tesseract** belong in the case or task folder. In some sandboxed environments tesseract cannot read files in `/tmp`, and empty output looks like "nothing found". Test recognition on a page with a known entry before a long run.

## 5. «Возвращённые имена» (visz.nlr.ru)

Without sign-in and without a Russian network exit (22 November 2026).

- **The «Блокада» memory book:** form `POST https://visz.nlr.ru/blockade` with the field `lname` (optionally `fname`). Results are ordered by given name; further pages are `GET /blockade/<offset>` (step 10) in the same session with its cookie. The full record is `/blockade/show/<id>`. The form does not search by address: to search by address, go through every page for the surname and filter by street.
- Records contain transcription errors (flat number, year of birth ±1). Two records of one person from different volumes are not independent.
- **Repression:** `POST https://visz.nlr.ru/person` with `lname` and `fname`; the full record is `/person/show/<id>`. Its source is a volume of «Ленинградский мартиролог» or a regional memory book, named in the record. The same data appears in the Open List (ru.openlist.wiki): a shared source, not independent confirmation.
- Keep a candidate from the martyrology who matches by occupation, age and nationality as a separate `person_id` and test it against the personnel file, house register and ЗАГС. The database includes only repressed people, so the only namesake found is not necessarily the person sought.

## 6. A relative at a shared address

Method: the person's address is known (medal card, directory, house register). A namesake of suitable age at the same address in another database is a candidate household member.

- A matching house and age give a hypothesis, not a link. Spouses can share a patronymic, and the same patronymic does not rule out a brother and sister.
- Flat numbers are confused in handwriting and transcription (3 and 5, 1 and 7). Note a differing number but do not treat it as disproof; resolve it from the house register or family testimony.
- Record a relative's confirmation in chat as a separate artifact (`evidence-protocol.md`; SKILL.md, step 2). Give it the informant's `FAMILY-ORAL-<informant>` group only if it rests on the relative's own knowledge; if the relative is reading or retelling a document already in the case (e.g. the same medal card), use that document's group, so one source is not counted twice.

## 7. The 75-year restriction in practice

For the rule see `russia-records-access.md` §2, item 7. In practice:

- the period runs from the creation date of each document, but archives usually decide on releasing a whole file by its **latest** date: a personnel file covering 1950–1962 stays restricted until 2037, although its first sheets are older than 75 years;
- the person concerned, people with their written permission and, after their death, heirs with documents proving kinship (a chain of birth certificates, a death certificate) get access earlier;
- a researcher hired by the family to photograph a file needs the written permission of the person concerned if they are alive, or after their death a notarized power of attorney from an heir and copies of those documents;
- files whose documents are all older than 75 years (e.g. from the 1920s–1940s) need no power of attorney on this ground, absent other restrictions.

## 8. Neighbouring regions

Novgorod Oblast: the State Archive of Novgorod Oblast (official site `gano53.ru`, see `seed-sources.md`) merged with the former party archive in 2008. On 22 November 2026 its electronic catalogue `gano.altsoft.spb.ru` (the old address `gano.novarchiv.org` redirects there) did not respond from outside Russia; an archive notice says the catalogue has been suspended since 27 February 2026. `gano53.ru` opened. The address `gosarhiv.novreg.ru` seen in search results did not respond. For enterprise managers check the enterprise fond (personnel orders) and the district party records.
