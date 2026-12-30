# World War I: finding records by person and locality

Use for «Память героев Великой войны 1914–1918» (GWAR). `scripts/gwar.py` searches reports, hospital and award records. Follow cards to the documents and distinguish candidates by the recorded locality, unit and event. Use the case's existing evidence protocol and registers.

## Choose a query

For enlisted casualties, the СВРТ surname index in `seed-sources.md` displays recent searches publicly. Use only terms safe to publish and follow the printed list and page. The contributor to [#547](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/547) found alphabetic sections for classes I and II on the СВРТ St George Cross page. Check other classes in award rolls and orders. For a known unit try the РГВИА inventory by formation and date. Compare the underlying records with GWAR before treating hits as independent.

Start with distinguishing personal features. If the surname is distorted or the family circle needs checking, search a bounded historical locality within source rules. Volosts can share names and scribes made mistakes. Server-side filters cannot establish that every result belongs to the intended place.

```bash
python3 "/path/to/installed-skill/scripts/gwar.py" search --surname "Иванов" --given "Пётр" --gubernia "Название губернии" --out "/path/to/case/sources/gwar-person.json"
python3 "/path/to/installed-skill/scripts/gwar.py" search --birth-place "Название села" --gubernia "Название губернии" --out "/path/to/case/sources/gwar-village.json"
python3 "/path/to/installed-skill/scripts/gwar.py" volost --volost "Название волости" --gubernia "Название губернии" --max-records 5000 --out "/path/to/case/sources/gwar-volost.json"
python3 "/path/to/installed-skill/scripts/gwar.py" documents --query "Реляция о бое 2-й Гренадерской дивизии под Тарнавкой" --fond "2325" --opis "2" --delo "334" --out "/path/to/case/sources/gwar-docs.json"
```

Run from the skill folder or use the script's absolute path. Store the case outside the skill. Python 3 and the standard library suffice. No account is required, but check actual access in the response. Inaccessibility cannot establish a person's absence.

`search` also accepts `--patronymic`, `--event-place` (where the event occurred) and `--regiment`. `--birth-place` maps to `birth_place` (settlement), `--gubernia` to `birth_place_gubernia`, and `volost --volost` to the separate `birth_place_volost`. On the public `/heroes/` form checked on 26.10.2026 these three fields were grouped under “Место жительства / место призыва на военную службу” (residence / place of enlistment). Establish birthplace from the document itself.

All four card types are searched by default. Choose one or more with `--kind reports hospitals awards pows`. The POW index is `pows` (`chelovek_plen`, camp and place of capture). The `volost` mode selects volost and governorate in the form group above, distinct from settlement and place of service. Results are not a census of soldiers, residents or families. One person may have multiple cards and many people have none.

To resume a search saved before POW support, specify its original `--kind reports hospitals awards`. Use a new checkpoint file to expand the selection. Changing card types changes the query and preserves the old file.

If surname searches poorly distinguish candidates, or a father's name may have entered the surname field, try a bounded search by historical volost and governorate and select plausible given and paternal names (section 3 of `ex-ussr-locale-guide.md`). Check useful volost spellings against found records, retaining actual coverage and card IDs. For a changed or distorted administrative name, a known plot or settlement may be more useful: try `--birth-place` when appropriate and read the complete `birth_place` field and underlying card. A similar place name alone cannot identify the person. Exhaustive downloads and variant sweeps are unnecessary.

`documents` searches WWI archival document catalogue entries (`indices: ["gwar_document"]`, `entities: ["document"]`) by title (`--query` / `--text` → `document_name`) and archive call numbers (`--fond` → `fund`, `--opis` → `opis`, `--delo` → `box`). On the public `/documents/` form checked on 08.12.2026, the example above returned one `_type: "document"` entry (`51538784`, РГВИА f. 2325, op. 2, d. 334, `document_date: "1914-08-27"`), while the call-number query alone returned nine entries and the title query alone returned two. Registration builds `https://gwar.mil.ru/documents/view/?id=<_id>` from numeric `_id`. Like card searches, it uses `--out` as a resumable checkpoint and returns catalogue leads that still require checking the underlying document.

### Download selected document or file scans

For OCR or handwriting review of a specific document, use `download` when you need the full sequence. Prefer the smaller document over a whole archival file when it covers the question. Use `page` for an individual scan link. Keep downloads and metadata private.

When saving is permitted, copy the full GWAR viewer link. A document (`/documents/view/?id=123`) and an archival file (`/documents/view/123/`) can share a number without sharing content. The helper checks both the viewer type and ID. It does not accept a person card or a bare number.

```sh
python3 scripts/gwar.py download "https://gwar.mil.ru/documents/view/?id=51538784" --out "/path/to/case/sources/gwar-scans"
python3 scripts/gwar.py download -f "/path/to/case/links.txt" --original --out "/path/to/case/sources/gwar-scans"
```

Pass selected links directly or in a UTF-8 text file. Duplicates are combined. `--original` requests the site’s “Оригинал” version instead of the default viewer images and saves it separately. Neither label establishes archival originality. The helper checks page ownership and counts in `DocumentView`, then downloads sequentially. For a record over `--max-pages` (default 1000), it reports the count before downloading images. Increase the limit only when the full record is relevant and permitted. Respect access restrictions and rate limits. A CDN 503 leaves availability unresolved.

Each type/ID/variant folder contains `info.json` with the source URL, extracted metadata and page list. Numbered JPEGs follow numeric document or file positions when available, otherwise response order. These numbers are not archival folios. Repeat the command to resume. SHA-256 sidecars allow unchanged local images to be skipped. Use a new output folder if the source list changes. A nonzero exit can leave partial results. Confirm each needed image opens and check its content and foliation before citing it. JPEG markers and checksums alone do not establish readability.

## Civilian refugees and Vilnius passports

**Trace each stage of displacement.** Use GWAR’s `documents` search alongside military name indexes. Surnames may appear only inside a list. Search separately for the prewar district, place of refuge and destination. Include postwar years. For example, [#616](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/616) reports a Grodno governorate refugee document dated 21 August 1920. See the catalogue row in `seed-sources.md` for both GWAR references.

```sh
python3 scripts/gwar.py documents --query "беженцы Гродненской губернии" --out "/path/to/case/sources/gwar-grodno-refugees.json"
python3 scripts/gwar.py documents --query "списки беженцев" --out "/path/to/case/sources/gwar-refugee-lists.json"
```

Try `возвращение беженцев` for the return journey. Check the heading and date of each list, including return trains. Distinguish registration for assistance, planned departure, dispatch and confirmed arrival. Record the train number, household head, named companions and unnamed dependants separately. Check continuation sheets and cancellations. A planned route does not establish arrival.

The [Onlíner guide](https://people.onliner.by/2026/06/01/poisk-predkov-onlajn) notes that people from what is now Belarus may appear under Polish or Lithuanian labels. Search historical place spellings and relevant relief organizations without inferring ethnicity from a heading. For refugees from the Kingdom of Poland, check [AAN 2/51/0, series 1.6](https://www.szukajwarchiwach.gov.pl/seria?_Seria_cur=1&_Seria_delta=45&_Seria_id_serii=485666&_Seria_nameofjsp=jednostki&_Seria_resetCur=false&p_p_id=Seria&p_p_lifecycle=0&p_p_mode=view&p_p_state=normal), including unit 285, «Katalog terytorialny wychodźców z Królestwa Polskiego». Keep the address in exile separate from the home village.

**Return to Poland through Baranavichy, 1921–1924.** For a civilian who came back from Soviet Russia to interwar Poland, consider the State Archive of Brest Oblast, fond 723, inventory 1, files 1–281. E. Rosowska's survey in [Archeion 116 (2015)](https://www.archiwa.gov.pl/wp-content/themes/archiva/images/docs/Archeion_116_lekki.pdf), pp. 614–615, describes name lists of repatriated civilians from January 1921 to February 1924, with roughly 20,000–40,000 people by the author's estimate. Group lists in Russian include people evacuated in 1915–1916. Individual and family lists are mostly in Polish. Some lists also name former Austrian and German army prisoners, with notes of deaths before departure. A note on the reverse may give the transport date and number. Page 376 names cities of departure, including Moscow, Samara, Kazan, Krasnoyarsk, Tomsk and Tashkent. For a returning Polish prisoner of war, pp. 613–614 describe more than 11,600 personal questionnaires from 1921 in fond 67, inventory 1, within files 669–753. The survey was read on 30 December 2026. The files and their individual titles were not inspected. Ask the archive how the lists are arranged, whether a name search is possible and whether fragile files can be copied. Other crossing points existed, so absence here does not show that a person stayed in Russia.

**Test a Vilna connection.** For a person in Vilnius or its suburbs in 1916–1918, search [EAIS](https://eais.archyvai.lt/repo-ext/search?archive=102&fond=641&series=2) under LVIA, fond 641 (`Lietuvos karinės valdybos viršininkas`), inventory 2. If the filters do not persist, select the archive and enter the numbers manually. Check file descriptions and browse available images where names are not indexed. Record file and folio, including the reverse, separately from the viewer frame.

The [archive description](https://lvia.archyvai.lrv.lt/lt/naujienos/lvia-dokumentai-parodoje-baltupiai-nuo-cedrono-iki-betono-zEZ/) distinguishes police certificates, registration cards, surrendered Russian imperial passports and uncollected Ober Ost passports. Identify the document type before inferring issuance or collection. Compare the portrait, age, birthplace and address where present with independent family records. Registration in Vilnius alone proves neither refugee status nor birthplace.

## Coverage and resumption

For card and document catalogue searches, `--out` is required and doubles as a checkpoint. It stores raw `hits`, query, record types, the source's exact count, next-page position and `coverage`. The default limit is 1000 cards. Choose the scope by question. When the total exceeds the limit, results are partial. Exit codes:

- `0` — complete results.
- `3` — partial results saved and usable: limit reached, later page failed, or incomplete input to `places`/`surnames`. Resume when useful.
- `1` — error without usable results, e.g. network or TLS failure before the first card. See stderr for the cause.
- `2` — invalid arguments.

Resume with the same command and file and increase `--max-records` if appropriate. Use a different checkpoint for a different query or set of card types. Results are saved after each page and on error. Two processes cannot write the same file.

Sequential pages contain at most 1000 records and are separated by pauses. A repeated or empty page before the total is reached leaves coverage incomplete. If the count or card contents change, recheck using a different file. On `401`, `403`, `429`, CAPTCHA or a block, save state and stop requests. On `500`, `502`, `503` or `504`, the script makes at most three attempts. It honors `Retry-After` up to 30 seconds once and stops for a longer wait. Certificate verification failures are not retried. Respect protections and do not transfer this method to WWII portals.

## Compare place spellings

For an unidentified village, compare spellings in saved searches by surname, volost or neighboring villages. This command reads only local files:

```bash
python3 "/path/to/installed-skill/scripts/gwar.py" places --input "/path/to/case/sources/gwar-person.json" "/path/to/case/sources/gwar-volost.json" --target "Название как в карточке" --out "/path/to/case/sources/gwar-places.json"
```

Cards are grouped by governorate, uezd and volost. Each spelling gives a count, IDs and full keys (`_index|_type|_id`) to distinguish duplicate IDs across record types. Compare conflicting card versions in their input files. Keep the original results. `--target` ranks spellings by letter and consonant-skeleton similarity for review. It cannot establish place identity. Fields are split on commas and settlement types (“с.”, “д.”, “селение”) ignored in comparison. If a field uses another format, inspect the original card. Incomplete input returns exit 3 and `coverage.complete: false`. Use section 1 of `ex-ussr-locale-guide.md` on distorted or unidentified places to test candidates.

## Compare surname spellings

Group saved local `search` and `volost` results by locality when a surname reading is disputed.

```bash
python3 "/path/to/installed-skill/scripts/gwar.py" surnames --input "/path/to/case/sources/gwar-volost.json" "/path/to/case/sources/gwar-village.json" --target "Фамилия как в документах семьи" --out "/path/to/case/sources/gwar-surnames.json"
```

Each spelling has a card count. Given name, patronymic and locality fields remain with their original card's full key. Interpret `birth_place*` fields from the record as above. Empty surnames get their own group. `--target` orders variants by letter and consonant similarity. Test identity and kinship against the source under `evidence-protocol.md`. Count repeated cards with identical source fields once. Compare saved versions when fields change. Incomplete inputs still yield usable results with exit 3 and `coverage.complete: false`. Keep this working list in the case.

## Find the image

Locate `documents_pages.pages_id` on the card, then run:

```bash
python3 "/path/to/installed-skill/scripts/gwar.py" page --pages 10063712 10063713 --out "/path/to/case/sources/gwar-pages.json"
```

The response gives `image_url`, `zones` coordinates on the source scan, and the original `obraz_s_oblastyami`. A URL alone does not establish download or reading. When saving is permitted use normal browser navigation, record the archival reference, and check the row, surrounding rows and reverse. If page context is required, open the page normally.

Verify that `image_url` actually returned an image rather than HTML (section 7 of `field-lessons.md`, checking the retrieved copy). On 27.10.2026 the [#50 contributor](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/50) reported HTTP 503 with a protection page on a direct request, while the same image opened in the site viewer at `https://gwar.mil.ru/heroes/document/<documents_id>/?page_id=<pages_id>`. They reported `https://gwar.mil.ru/heroes/<_type><_id>/` for report and hospital cards (e.g. `/heroes/chelovek_donesenie<ID>/`). `register_search.py` records this locator. They observed empty results for `/heroes/?ids=<_id>`. The maintenance web check timed out on 27.10.2026, so these routes were not independently confirmed. A saved locator proves neither access nor reading.

On 21.11.2026 the [#306 contributor](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/306) reported a 404 for the tested viewer `/heroes/document/<documents_id>/?page_id=<pages_id>`, while the card `/heroes/<_type><_id>/` displayed the image with the row highlighted. Their browser warned about the certificate while `scripts/gwar.py` completed `search`, `volost` and `page`. Treat these as individual observations. If the viewer fails, check the corresponding card through an available permitted route and verify the image and row. Record access separately by route and client. Never bypass a certificate warning. Handle TLS failures and continue other checks under sections 7–8 of `browser-and-captcha.md`. See Technical details below for GWAR's HTTPS trust scope.

## Prisoners of war

GWAR has a separate РГВИА “Картотека военнопленных” at `/heroes/chelovek_plen…/`. Search with `scripts/gwar.py search --kind pows`, `volost --kind pows`, or the site form when better suited. Registration constructs the locator from `_type` and numeric `_id`. The [#64 contributor](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/64) reported HTTP 200 on that route on 28.10.2026. Other documents' availability and search completeness remain open. Establish the card's provenance and relationship to its source list from the record.

- **Distortions.** Transcription and transfer between languages can distort surnames and places. Preserve the card's text. Select transliterations and readings by context and `ex-ussr-locale-guide.md`, avoiding automatic letter substitutions.
- **Fields.** Preserve unit, origin, capture place/date, camp and list numbers leading to the source entry. Check abbreviations such as “род.”, date meaning and calendar against the actual form. Keep unknowns and discrepancies explicit.
- **Two cards, one name.** Similar names, place/date of capture or nearby camps help select candidates. Discrepant units or absent patronymic or governorate require assessment under `evidence-protocol.md`. Keep candidates distinct until resolved and save links suggested by the site as leads.
- **Danish Red Cross.** Lists of Russian prisoners in Germany passed through its POW department in Copenhagen. The ICRC archive holds little on Russian prisoners in Germany ([ICRC guide](https://grandeguerre.icrc.org/Content/help/FAQ_en.pdf) and the ICRC entry in the military section of `seed-sources.md`). Rigsarkivet holds the Danish department's archive. See that catalogue section for direct series links, dates and limits of surviving selections. Absence from incomplete materials cannot exclude captivity. Danish records may clarify a place or name. Verify information and dependence on other records document by document. Where useful order a search under section 1 of `correspondence.md`. Within the authorized request include known surname variants, unit, date/place of capture, camp and card numbers. Leave unknown fields open.

## Register findings

```bash
python3 "/path/to/installed-skill/scripts/register_search.py" --case-dir "/path/to/case" --input "/path/to/case/sources/gwar-person.json" --research-goal "Check the candidate's service and recorded locality"
python3 "/path/to/installed-skill/scripts/audit_evidence.py" --case-dir "/path/to/case"
```

Registration imports cards as `index` / `lead-only` with original fields, IDs, SHA-256 local snapshots and logged search coverage. Card counts are not person counts, and matching full names are not merged. Establish identities, relationships, informant and independence after reading the records (steps 7–10). Until assessed, leave `independence_group` empty and retain the audit warning as a pending check. For repeat imports see the case-import section of `familysearch-indexes.md`.

Query-dependent `_score` and sort order do not create a new record version. A card with identical original fields in surname and locality searches reuses the artifact while logging both searches. Changed source fields get a separate snapshot. Rereading a complete local cache does not change the acquisition date.

## Technical details

The public session starts at `GET /heroes/` (or `GET /documents/` for document catalogue search). Card search uses `POST /gt_data/?builder=Heroes` with the site's advanced-search fields, document catalogue search uses `POST /gt_data/?builder=Documents` against index `gwar_document` and entity `document`, and page scans use `builder=HeroesStranitsa` with `linkedPages`. These POST operations are read-only. Validate response structure and avoid guessing when the internal API changes.

Only the GWAR HTTPS client adds these Ministry of Digital Development and Communications certificates to its default trust store. The root provides a trust anchor where absent. The intermediate can complete a chain omitted by a server. `gwar.py` requires both local files at client creation even if the server supplies the intermediate. Both extend this client’s trust. They do not pin a particular server certificate or change system trust.

| File in `scripts/ca/` | Ministry distribution file | Validity (UTC) | SHA-256 of DER |
| --- | --- | --- | --- |
| `russian_trusted_root_ca.pem` | `rootca_ssl_rsa2022.crt` | 2022-03-01 21:04:15 to 2032-02-27 21:04:15 | `d26d2d0231b7c39f92cc738512ba54103519e4405d68b5bd703e9788ca8ecf31` |
| `russian_trusted_sub_ca.pem` | `subca_ssl_rsa2024.crt` | 2024-07-15 12:50:41 to 2029-07-19 12:50:41 | `2155785036c900dbb5f1bb2a1569c80c55595bd6bf94867a29bbddbc7d88a3f2` |

Both matched the named files at `http://nuc-cdp.digital.gov.ru/cdp/` on 2026-12-26. HTTP alone cannot authenticate a replacement. Verify provenance and fingerprints independently before changing trust. The offline test checks the bundled files. The client never downloads replacements and keeps TLS and hostname checks enabled. For connection failures see §6 of `browser-and-captcha.md`.

Search was adapted from `russian-archives/scripts/gwar.mjs` and ported to Python.
