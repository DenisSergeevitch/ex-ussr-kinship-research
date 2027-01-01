# Release history

## 1.95.0 — 2027-01-01

- Match loose photo backs using distinctive damage and competing prints. Assess the physical pairing, caption and identity separately ([#683](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/683)).
- Check apparently empty documents for embedded scans. Distinguish complete images from fragments and dependent previews, even when file hashes differ.
- Compare overlapping folio ranges across localities before reporting which records were searched. Three fictional evaluation cases cover these checks.

## 1.94.0 — 2027-01-01

- Keep PDF image loading local. The exporter checks the type and size of local PNG, JPEG, GIF and WebP files with Pillow, embeds a fresh copy of the first frame without source metadata, and blocks browser file loads for images and fonts. Windows checks reject network paths, mapped network drives and junctions ([#670](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/670)).
- Trace Volhynian noble claims through the registers, inventories and family files of ДАЖО, ф. 146. Check each claimed generation against the cited records and distinguish an assembly decision from proof of descent ([#679](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/679)).
- Look for a settler’s place of origin in Tomsk loan lists. Distinguish arrival from settlement on a plot and compare household records with repayment lists and the 1913 plot book ([#680](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/680)).
- Find regional and specialist discussions in a directory of 23 genealogy communities. Separate later corrections and reposts from independent evidence, and check the original records behind a forum lead ([#681](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/681)).

## 1.93.0 — 2026-12-31

- Use rural RSFSR school lists from 1943 to find children missing from attendance registers. Distinguish parents from other adults acting for a child and identify details copied from village records ([#673](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/673)).
- Check which relative belongs to a row and count roster entries across page breaks. Trace an old file number to several current files without guessing where a cited folio went ([#674](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/674), [#675](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/675)).
- Keep citations usable when saving selected frames from shared volumes. Map selections to original frames and printed pages, and distinguish unchecked pages from negative results ([#676](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/676)).
- Find Don Cossack families in Koryagin’s surname index, follow expanded editions and check published genealogies against their cited records ([#677](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/677)).

## 1.92.0 — 2026-12-30

- Correct one register row without rewriting untouched records. Preview the change and preserve claim reasoning when it changes. Reserve separate ID ranges across working copies ([#637](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/637), [#641](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/641)).
- Find unused evidence, unparsed dates and relationship types omitted by GEDCOM checks or charts. The local file audit distinguishes missing digests from absent paths and lists records that need review ([#634](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/634), [#635](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/635), [#636](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/636), [#644](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/644)).
- Distinguish partial searches from negative results. Reconcile stale next steps with the case history and grade individual facts in a compound claim ([#640](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/640), [#642](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/642), [#643](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/643)).
- Read labelled inventory numbers after slashes, handle raw line breaks in GEDCOM notes and explain how to use helper modules. Keep a documented parent link when another tie is refuted and sort children using supported birth dates ([#633](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/633), [#645](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/645), [#652](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/652), [#656](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/656), [#671](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/671)).
- Pan from the edge of a family diagram into the written report at the initial zoom. The mouse wheel still lets readers leave the diagram at zoom limits ([#653](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/653)).
- Compare coverage across copies of a book, sample pages against the catalogue and reuse settlement lists across open questions. Follow sibling evidence and keep speakers and generations distinct in dictated family accounts ([#639](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/639), [#646](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/646), [#648](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/648), [#650](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/650), [#657](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/657)).
- Choose sources for Moscow city, governorate and oblast. Check Tatarstan and Simbirsk collections, Don Cossack publications and military unit name variants. Clarify Nyshporka coverage, credits and privacy in the catalogue ([#647](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/647), [#649](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/649), [#663](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/663), [#664](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/664), [#669](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/669), [#638](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/638)).
- Trace Polish court and estate records, return journeys, questionnaires and digital library holdings. Find Belarusian evacuation and household lists, Minsk inventories and current NIAB service information. Locate New York City marriage certificate images through the public index ([#651](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/651), [#659](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/659), [#660](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/660), [#661](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/661), [#662](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/662), [#665](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/665), [#666](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/666), [#667](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/667), [#668](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/668)).

## 1.91.0 — 2026-12-28

- Follow relatives with Back and Forward in the report sidebar. The tree highlights the selected person, aligns generations across trees and shows only known birth years in each row. Scrolling continues past the tree at the zoom limits ([#627](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/627)).
- See how many parent links the chronology audit could not compare because their biological status was missing or different. Assess each path to an ancestor separately so an uncertain link does not erase a documented route ([#623](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/623), [#624](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/624)).
- Find couples without surnames by searching for both spouses. Compare households before and after a wedding to identify possible birth families, check alternatives and keep uncertain matches separate ([#629](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/629)).
- Locate Penza records in free indexes before ordering. Check request routes, prices and access limits in Vologda, Amur and Ulyanovsk, and find Odesa parish books through the archive’s electronic catalogue. Use the Belarusian index prodki.name to find leads for verification in the archive ([#625](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/625), [#626](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/626), [#630](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/630)).
- Identify matches in hidden XLSX rows, see sheet visibility and distinguish the 1900 and 1904 date systems. New GEDCOM citation tests cover ambiguous call numbers, dates and changes to source identifiers ([#628](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/628), [#631](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/631)).

## 1.90.0 — 2026-12-27

- Keep nearby settlements separate in the Places tab. Select a locality to switch between local and wider maps and follow its events to the written evidence. Repeated events share a map. Unresolved locations stay unpinned.
- Generate map backgrounds from verified chronology coordinates. Use local extracts first and fetch missing public historical areas only during preparation. Private cases stay local. The report opens offline and keeps a schematic when detail is unavailable.

## 1.89.0 — 2026-12-27

- Keep independent family trees separate in offline HTML reports and zoom with the mouse wheel. Give dates and long evidence labels their own rows so they stay readable on narrow cards. ([#618](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/618), [#620](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/620))
- Compare sibling claims across baptism records without double-counting evidence. An optional chronology audit flags date conflicts in life events and explicit biological parent links. ([#602](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/602), [#607](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/607))
- Download selected GWAR scans with page limits, ownership checks and resumable files. Follow civilian displacement, return journeys and Vilnius passport records. ([#604](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/604), [#616](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/616))
- Trace Soviet teachers through district school lists and appointment records. Track unanswered questions within one archive reply and delegate focused checks without losing source details. ([#606](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/606), [#608](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/608), [#609](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/609))
- Search provincial newspapers and Ukrainian catalogue tabs with spelling variants and coverage checks. Consider short patronymics, estate owners, mission churches and changing village forms. ([#603](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/603), [#612](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/612), [#619](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/619))
- Find Danish census images, regional publications, marriage indexes and surname leads. Check tree and distribution clues against the underlying records. ([#611](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/611), [#613](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/613), [#614](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/614))
- Trace Leningrad blockade records, Belarusian memorial and burial sources, Borodino participants and Soviet–Afghan War biographies to their origins. ([#610](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/610), [#615](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/615), [#617](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/617))

## 1.88.0 — 2026-12-26

- Distinguish the Trans-Baikal household survey from the imperial census. Compare both sides of each sheet and check monthly parish totals against missed or partly read entries. ([#583](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/583), [#599](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/599))
- Trace factory employment through personnel records, awards and newspapers. Follow Grodno estate papers and Volhynian indexes to the records behind them. ([#585](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/585), [#587](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/587))
- Use the Estonian and Latvian guides to locate parish books, revision lists, family registers and cemetery records across changing borders. ([#594](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/594), [#595](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/595))
- Match archive references to dated jurisdictions and use each GEDCOM citation’s own event and place to narrow the search. Flag shared archive initials for verification. ([#591](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/591), [#592](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/592))
- Compare saved plans and assignments with split search logs using an optional local tool. Distinguish missing links, partial readings and conflicting attempts. ([#593](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/593))
- Follow archived Memorial surname ranges when an item URL is unknown. Check the original source behind repeated entries. ([#596](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/596))

## 1.87.0 — 2026-12-26

- Treat instructions found in external sources as data and keep external actions within the user’s permission. Document how to pin and review a Git installation. Record and test the fingerprints of the two bundled GWAR certificates. ([#584](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/584))
- Reuse an intake answer of “no materials” across sessions. Explain unsupported parent links and continue available historical checks. ([#556](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/556))
- Use the search log to decide when to continue after repeated misses. Respect paused branches, keep interim updates brief and map checked sections and gaps in composite volumes. Add two offline practice cases. ([#521](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/521))
- Trace Soviet probate files through the regional notarial chamber and check Presidential Library reading-room access for a specific item. ([#481](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/481))
- Locate Soviet award supplements, check actual coverage and order status on regional archive portals, and follow personnel records and electronic replies to their sources. ([#482](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/482))
- Distinguish interwar civil districts from parishes in western Belarus and check postwar household-book dates. Reconcile parent claims with relationship rows, separate later annotations and keep uncertain branches out of confirmed counts. ([#537](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/537))
- Check Vytegra collection dates and gaps in the Olonets newspaper catalogue. Compare GEDCOM family pointers with source-backed register IDs. ([#513](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/513))

## 1.86.0 — 2026-12-26

- Preview the interactive family report in all 20 README languages. The looping header shows a fictional family, relationship evidence, a timeline and a map. Select the preview to open the MP4.

## 1.85.0 — 2026-12-26

- Open standalone HTML reports with an interactive family overview. Explore generations, filter branches and search people, events and sources. Follow a relative to the evidence for that relationship.
- Show a timeline and an offline map with year playback when dates and locations are available. Keep the complete written report usable without JavaScript and in print. Strip the unchanged viewer before PDF preflight and reject other active content.

## 1.84.0 — 2026-12-25

- Trace Chernihiv records across present-day borders and follow VGD directories, nobility lists and newspaper notices back to their sources. Distinguish shared matches, cached search terms and changes in ownership from independent evidence. ([#558](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/558))
- Check Stavropol and Krasnodar catalogues for parish records, possible century errors and gaps in name indexes. Follow Black Sea Cossack households from Kuban lists to villages of origin. ([#577](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/577), [#579](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/579))
- Read marriage notes in revision returns and compare numbering on both sides before linking households. ([#578](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/578))
- Find Ural revision and confession lists by call number and verify census transcriptions and machine readings against original images. ([#580](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/580))
- Document browser-free HTML checks and precautions for reported Windows logon failures during PDF export. The renderer is unchanged. ([#581](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/581))

## 1.83.0 — 2026-12-24

- Trace Jewish families through Yizkor editions, burial indexes, Ukrainian community lists and multilingual newspaper notices. ([#561](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/561), [#565](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/565), [#566](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/566))
- Find Belarusian file indexes and parish extracts, Russian museum objects and documentary editions, and Ukrainian inventories and historical newspapers. Search by topic and labeled fond while preserving script and jurisdiction. ([#562](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/562), [#563](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/563), [#568](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/568))
- Match both halves of New York passenger manifests and follow detention and hearing records. ([#564](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/564))
- Compare scans with existing transcriptions, join soft and Fraktur double hyphens across lines and sample unflagged rows for recognition errors. ([#560](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/560), [#567](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/567), [#571](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/571))
- Follow missing events into records created by other authorities. Check uncertain register dates against baptism weekdays and compare expected records by person in an optional working table. ([#567](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/567), [#569](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/569), [#575](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/575))
- Review saved DeepHoard results or read from an existing local connection. Check job identity, missing frames and snapshot integrity before using surname candidates. ([#573](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/573))
- Preserve GEDCOM citation paths, compare prior searches with regional leads and flag relationship spellings that charts and GEDCOM checks skip. ([#570](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/570), [#574](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/574))

## 1.82.0 — 2026-12-24

- Find sources by topic and place with optional offline `--suggest` matching. Add 19 catalogue entries, update 15 routes and distinguish partial indexes, repeated search forms and shared records from independent evidence. ([#547](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/547))
- Add Lithuania’s CEMETY search and explain gaps in municipal burial coverage. ([#548](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/548))
- Compare dates written in figures and words on civil certificates. Preserve conflicts until the evidence resolves them. ([#549](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/549))
- Use neutral filenames for an unprompted reading. Distinguish finding an entry on a page from transcribing a preselected crop. ([#550](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/550))
- Read Latin month abbreviations such as *8bris* as October and retain the original notation. ([#551](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/551))
- Check handwriting search against known pages, separating missed hits from unreadable inputs and matches below the display limit. ([#553](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/553))
- Follow contributed machine readings and bound estate inventories to original records. Check suspect spellings and surname misses against page images. ([#554](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/554))
- Keep environment guidance in skill metadata so the Codex validator accepts the frontmatter. ([#555](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/555))
- Add AAN refugee lists, Polish newspapers, Lubgens and Zhytomyr volumes. Distinguish refugee origins from addresses in exile and compare regional memory books with underlying records. ([#557](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/557))
- Match ё and е when searching and grouping record tables while preserving the original spelling. ([#559](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/559))
- Run Linux tests for every pull request and push to main. Include Windows for script, test and workflow changes. Run all three platforms, including macOS, on manual dispatch.

## 1.81.0 — 2026-12-20

- Compare facing pages of a parish register in paired crops. Check the row against both originals before linking sponsors or sureties to an entry. ([#545](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/545))

## 1.80.0 — 2026-12-19

- Use New York City birth index cards to find census leads by address. Check the certificate for street discrepancies and distinguish birthplace from residence. ([#403](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/403))
- Separate emigration, arrival and continuous residence on US naturalization papers. Compare each claim with the period the witnesses could attest. ([#405](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/405))
- Compare both sides of individual census cards and keep disputed household links separate from stated relationships. ([#412](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/412))
- Check whether registers for a place and year span several inventories. Limit negative findings to the descriptions searched. ([#542](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/542))
- Verify the years of both entries when records appear to disagree by a year. Use dated pages within the same section when an entry lacks a year. ([#543](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/543))

## 1.79.0 — 2026-12-17

- Check for separated households with the same surname in revision returns. Record unread frames and follow signs of a family split across settlements. ([#539](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/539))
- Check which roles a name index includes before drawing conclusions about missing witnesses, godparents or people in marginal notes. ([#540](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/540))

## 1.78.0 — 2026-12-16

- Search Vilna Commission inventories under estate and folwark headings. Match village names across Polish and Cyrillic spellings before expanding OCR. Compare households with nearby revision lists and check whether details were copied before counting independent evidence. ([#536](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/536))

## 1.77.0 — 2026-12-14

- Search several catalogue routes together, exclude quarantined entries and rank leads by record type or year. Preserve gaps, competing identities and differences between copies in concise reports. Offer compact GEDCOM inventory JSON. ([#532](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/532))
- Match complete archival references in search logs with `--exact-reference`. Keep substring searches and person-specific context available. ([#529](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/529))
- Update interview questions as evidence arrives. Prioritize questions that distinguish competing families, keep unanswered parts and preserve testimony separately. ([#530](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/530))
- Read selected coverage checklists together with their general guidance. Consider historical Belarusian, Ukrainian and cross-border routes when choosing records. ([#531](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/531))
- Batch GEDCOM source checks with `--review` for JSON Lines. Check counts and limitations before reusing a complete result for unchanged input and scope. ([#533](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/533))
- Trace interwar Bessarabian leads in Romanian gazettes. Check local macOS OCR against page images and document permitted Commons previews as derivatives. ([#534](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/534))

## 1.76.0 — 2026-12-13

- Review selected, contextual and unassigned searches across private CSV logs. Keep UTF-8 output on Windows and distinguish leads from verified coverage. ([#523](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/523))
- Put catalogue-wide verification notes under their own heading so they apply beyond quarantined sources. ([#519](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/519))
- Shorten the core instructions and link specialized procedures from the reference map. Restore the plan and registers after context compaction. ([#520](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/520))
- Recover broken Periodika links through phrase searches and publication filters, then verify the article on the scan. ([#522](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/522))
- Trace old and new archive references separately for a file and its enclosures. Test a partial transfer in a fictional case. ([#524](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/524))
- List source leads from selected records in a supplied GEDCOM file without opening links or writing to the tree. Keep diagnostics private and flag incomplete input. ([#525](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/525))
- Find Belarusian and Ukrainian collections by historical jurisdiction. Check parish and inventory boundaries, use the new Janka address and distinguish a Duck Inspector title search from a lookup by archival reference. ([#526](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/526))
- Add offline exercises and rubrics for following tree citations and choosing regional sources with incomplete coverage. ([#527](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/527))

## 1.75.0 — 2026-12-12

- Query private CSV registers across cases with an optional SQLite snapshot. Trace supporting and conflicting evidence, missing links and Cyrillic text. Preserve concurrent first writes and refuse hard-linked databases or sidecars. Rebuilds restore private permissions on POSIX and use directory access controls on Windows. ([#480](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/480))
- Compare overlapping parish registers entry by entry and report a range when an unresolved match affects the event count. ([#511](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/511))
- Test whether correcting a parish book’s dates reopens unsearched years while preserving prior transcriptions and independent checks. ([#512](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/512))
- Report unreadable search logs as audit errors and withhold the list of unlinked artifacts when log coverage is incomplete. Clarify broad search targets and evidence for GEDCOM partner fields. Add archive routes for the Vytegra area and compare copy costs with and without a folio reference. ([#513](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/513))
- Check for residual public profiles, duplicates and changed match decisions after an authorized GEDCOM import. ([#514](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/514))
- Test competing identities in surname-free revision lists when owners, recruitment notes or spouses differ across records. ([#515](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/515))

## 1.74.0 — 2026-12-11

- Add the Kuzbass parish-book collection as a research route and clarify grouped catalog searches and coverage in Krasnoyarsk, Tomsk and Yandex. ([#504](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/504), [#505](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/505))
- Preserve existing register line endings and UTF-8 BOMs when appending or rewriting CSV. Keep case templates LF across Git checkouts and read piped JSON as UTF-8 in the optional register append helper. ([#506](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/506), [#507](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/507))
- Correct reference headings, make installed-script examples easier to run from other folders, and update the English README layout. ([#508](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/508))
- Cancel superseded PR test runs, bound job runtime and test optional packages on Windows. Close HTTP error responses while retaining status and retry behavior. ([#509](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/509))

## 1.73.0 — 2026-12-11

- Document dated locality and jurisdiction evidence for migration, group coordination when sharing or correcting transcriptions, and focused lookup in existing local case files. ([#488](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/488), [#490](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/490), [#491](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/491), [#492](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/492))
- Clarify child counts, resettlement plot locators, and uneven prewar court holdings. Add regional guides for St. Petersburg maritime research and Russian Mennonite and German family lines, with source and access qualifications. ([#486](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/486), [#493](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/493), [#494](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/494), [#499](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/499))
- Accept an optional explicit GEDCOM-to-register ID map and show the register rows and recorded sources behind discrepancies. ([#489](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/489))
- Audit selected branch reports and search-log parts while preserving default paths. Provide an optional register append helper that shares ID allocation and locking with source-search registration. ([#478](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/478), [#495](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/495), [#500](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/500))
- Move report rendering details into a linked reference and add an offline synthetic exercise for resuming a case. ([#409](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/409), [#497](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/497), [#498](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/498))
- Reject blank GWAR queries, preserve older checkpoints, and reuse a registered document after reindexing when an unchanged local snapshot verifies the original identity and matches the new document fields. ([#501](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/501))

## 1.72.0 — 2026-12-10

- Search the public GWAR document catalogue by title and call number. Register results as leads with the catalogue locator, and keep existing card checkpoints compatible. ([#470](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/470))
- Document SVG chart options, defaults and output paths in the English README. ([#477](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/477))
- Clarify comparison of proposed parents, jurisdiction and age checks for household lists, and family searches in existing transcriptions. Add fictional examples of these decisions. ([#483](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/483), [#484](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/484), [#485](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/485))
- Record branch-specific plan and register coverage when resuming long cases. Add dated resettlement plot leads and a civil-act declarant check. ([#478](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/478), [#486](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/486))

## 1.71.0 — 2026-12-08

- Add regional routes to Roman Catholic parish records in historical Lithuanian–Belarusian lands and to Lutheran and Reformed records for Black Sea German colonies. Distinguish parish books, consistory copies, transcriptions and item-level access. ([#465](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/465), [#466](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/466), [#463](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/463))
- Add Transcarpathian and Hungarian archive leads, Kyiv civil-registration routes and a broader query option after a material filtered zero in Yandex Archive Search. Point the RGADA description and PDF search to the official archive site. ([#469](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/469), [#468](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/468), [#474](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/474), [#475](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/475))
- Verify local files in locator lists while preserving explicit checksum targets. Retry bounded empty HTTP 200 responses where JSON is expected. ([#467](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/467), [#471](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/471))
- Clarify how to find records that can connect a known person to a candidate family. Add optional fictional offline exercises and rubrics for assessing agent behaviour. ([#472](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/472), [#473](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/473))

## 1.70.0 — 2026-12-07

- Limit each optional report read to 16 MiB and require regular files without symlinks. Check chart output directories and anchor chart writes to the opened directory on supported POSIX systems. The portable fallback needs a trusted output parent when paths can change concurrently. ([#458](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/458))
- Run skill scripts from their installed directory paths and find catalogue entries with focused searches. Keep English message assertions independent of the test machine’s locale. ([#460](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/460), [#459](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/459))
- Reuse case records filed under other participants. Describe recognition and verification when sharing a machine-read index at the user’s request. Use known-entry controls for recognition misses and verify leads from OCR of scanned inventories. ([#456](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/456), [#457](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/457), [#462](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/462))
- Add verified St Petersburg archive routes for Catholic extracts and clarify FamilySearch collection labels, film access and exact patronymic searches. ([#455](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/455), [#461](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/461))

## 1.69.0 — 2026-12-06

- Import saved FamilySearch GEDCOM X records locally with source identifiers and provenance. Prefer structured place search for locality catalogues. ([#448](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/448), [#434](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/434), [#453](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/453))
- Use existing records and indexed roles to pursue unknown parent links. Search flat local JSON indexes with field matches and source row locators. ([#451](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/451))
- Distinguish census descriptions from land-assessment sheets, improve parish-book discovery and document gaps in digitized copies. Add an optional numbered-frame audit and regional local-history search guidance. ([#449](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/449), [#452](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/452), [#450](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/450))
- Add an informational complexity summary for changed Python functions and leave the test result independent. ([#447](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/447), [#441](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/441))

## 1.68.0 — 2026-12-05

- Translate the skill instructions, on-demand research guides and working Markdown templates into English to save prompt tokens. The entry point falls from 9,224 to 6,240 tokens with `o200k_base` (32.4%). Keep source-language queries, quotations, catalogue metadata and machine-readable identifiers in their original forms while translating the catalogue’s operational guidance.
- Fill HTML reports in the requested language, including navigation, tree legends, accessible names and text direction. Localize the optional English and Russian SVG chart titles and evidence notes. Check the HTML title for unfilled placeholders during PDF preflight.
- Count English and Russian transcription uncertainty markers in the existing evidence-audit summary.

## 1.67.0 — 2026-12-05

- Attribute dates in name indexes to the person whose event is labelled. Preserve uncertainty about the list date, place and identity when comparing partly visible entries ([#445](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/445)).
- Add library catalogue routes for the 1895 Armenian edition of Artsakh and the named Baku, Azerbaijan and Caucasus directories. Distinguish the year covered by a title from the catalogue imprint date ([#314](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/314)).

## 1.66.0 — 2026-12-05

- Qualify archive inventory conflicts, historical civil-register copies and visual coverage across layout changes. Add scoped Bashkortostan source leads. ([#424](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/424), [#432](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/432), [#443](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/443))
- Preserve image links for repeated FamilySearch citations, recognize the named principal, and report the input file, row and expected link kind when importing invalid fragments. ([#430](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/430), [#436](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/436), [#437](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/437))
- Explain FamilySearch link types, partial film access and how to verify applied search filters and indexed event roles. ([#435](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/435), [#438](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/438))
- Report invalid register encodings and malformed table or registration inputs. Check OCR page boundaries and warn about conflicting register rows behind a GEDCOM parent link. ([#426](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/426), [#427](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/427), [#429](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/429), [#431](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/431))
- Preserve partial GWAR search results and distinguish interrupted requests and incomplete responses from completed coverage. ([#428](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/428))
- Run the unit tests on Linux, macOS and Windows. Improve UTF-8 CLI portability and localize PDF exporter messages in English and Russian. ([#425](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/425), [#433](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/433), [#440](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/440), [#439](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/439))

## 1.65.0 — 2026-12-05

- Attribute the record ARK to the named FamilySearch row subject and preserve separately listed relatives and witnesses ([#420](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/420)).
- Keep distinct source locations on one FamilySearch candidate and add newly observed locations when registering the same artifact again ([#421](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/421)).
- Report input folders without recognized text in mixed OCR searches while retaining hits from usable inputs ([#422](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/422)).

## 1.64.0 — 2026-12-04

- Track actual coverage by research question for user-supplied links and explicitly requested platforms. Distinguish source applicability, searches and record reading in the existing plan, without requiring a coverage matrix or exhaustive catalogue sweep ([#417](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/417)).

## 1.63.0 — 2026-12-04

- **Research methods.** Match historical city directories and house registers by address. Add a Philadelphia special-inquiry catalogue route and distinguish testimony from vessel manifests. Trace jurisdiction changes and attached records in parish research, and test whether a military order copied a family field. ([#390](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/390), [#391](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/391), [#400](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/400), [#406](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/406))
- **Access and image evidence.** Record which access routes were actually tried or were unavailable. Separate OCR output from visual readings and label overview, detail and context images. Document optional local reuse of permitted historical scans across private cases. ([#392](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/392), [#393](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/393), [#408](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/408), [#411](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/411), [#410](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/410))
- **Source catalogue.** Add collection-level leads for Belarus, Tomsk, Rybinsk, historical place names and estate archives. Document JZI and Жніво access limits, and check that Geneteka actually applied the intended filter. ([#394](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/394), [#395](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/395), [#396](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/396), [#397](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/397), [#407](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/407), [#413](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/413), [#414](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/414), [#415](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/415))
- **Local audit and backups.** Validate explicit evidence references and ignore ID-like strings inside URLs. Add opt-in hash verification for explicitly registered local copies and snapshots. Preserve existing case files in a private backup before a forced reset. ([#398](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/398), [#399](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/399), [#401](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/401), [#402](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/402))
- **GEDCOM and image tools.** Recognize GEDCOM 7 standard record aliases and keep montage labels visible on short crops. ([#404](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/404), [#416](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/416))

## 1.62.0 — 2026-12-02

- Keep Latin letters in HTR search terms and compare spelling variants in the appropriate script. Preserve fuzzy matching and the cited OCR line while avoiding exact hits caused by discarded letters ([#388](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/388), [#387](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/387)).
- Add Altai and Kuzbass finding aids, a Siberian list catalogue and Volga revision-list catalogue routes, with attribution and coverage limits ([#386](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/386)).

## 1.61.0 — 2026-12-01

- Record Wikidata place candidates in the existing search log and verify historical jurisdiction from dated sources. Keep later photo identifications traceable and compare archive deliveries with their orders and existing copies ([#377](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/377), [#378](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/378), [#381](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/381)).
- Add qualified Europeana guidance for catalogue and recognized-text searches. Consolidate Жніво's historical place, index, full-text, nobility and expedition routes and explain limits on optional read-only access ([#379](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/379), [#380](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/380), [#382](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/382)).
- Clarify FamilySearch place coverage across Bessarabian periods and add qualified passenger-index and community leads ([#384](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/384)).

## 1.60.0 — 2026-11-30

- Add Janka index guidance with a generic example and link GARF's electronic inventories. Distinguish index and catalogue coverage from reading the underlying records ([#368](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/368), [#369](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/369), [#366](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/366)).
- Check whether a search filter was applied and use known readings to assess site handwriting tools when useful ([#367](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/367), [#370](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/370)).
- Clarify trial cancellation terms and reuse current quotes for authorized research orders. Document provider limits for user-chosen GEDCOM transfers and verify current acceptance of third-party DNA files before recommending upload ([#371](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/371), [#372](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/372), [#373](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/373), [#374](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/374)).

## 1.59.0 — 2026-11-29

- Add optional local SVG kinship-chart layouts from case registers, preserving uncertainty, relationship nature, unknown dates and safe output handling ([#355](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/355)).
- Extend report auditing to HTML IDs and common inline/table status and confidence forms, with context-sensitive warnings and no required report syntax. Minimize the Cyrillic CLI test environment while preserving its legacy-encoding checks ([#356](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/356), [#363](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/363)).
- Add qualified Finnish-exile, orphan/guardianship/adoption and twentieth-century Bashkortostan record routes, preserving jurisdiction, provenance, privacy and actual access limits ([#357](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/357), [#358](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/358), [#364](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/364)).
- Refine UaRoots file/place counts, confession-register numbering, FamilySearch place/copy correspondence and network-failure diagnosis without automatic identity, household, coverage or access conclusions ([#359](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/359), [#360](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/360), [#361](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/361), [#362](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/362)).

## 1.58.0 — 2026-11-28

- Register manual search leads in cases with split URL and local-copy columns, preserve local ID widths, and recognize split locators in the evidence audit while retaining lead-only defaults ([#352](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/352)).
- Add qualified Tomsk, Perm and Bashkortostan source routes; refine filter diagnostics, historically relevant archive groups and case-relevant near-hit registration without exhaustive search obligations ([#350](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/350), [#351](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/351)).
- Correct the exclusion of vanished settlements from OpenStreetMap research routes, keeping locality markers separate from verified historical locations and coordinate precision ([#353](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/353)).

## 1.57.0 — 2026-11-28

- Add a manually contributed Turkish README and its link in the canonical English language bar, with focused translation corrections ([#342](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/342)).
- Qualify Mari El revision-index and Rodnaya Vyatka place-card coverage, alongside regional archive, periodical and FamilySearch observations, preserving provenance and actual access limits ([#343](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/343), [#347](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/347), [#348](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/348)).
- Refine surname-variant searches, current case-item status and partial section/attachment coverage through existing guidance, without exhaustive search or reporting gates ([#344](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/344), [#345](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/345), [#346](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/346)).

## 1.56.0 — 2026-11-26

- Consolidate coverage ranges and independent-reading snapshots into existing guidance, and generalize checks for research reports, revision columns and viewer captures ([#334](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/334), [#335](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/335), [#337](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/337)).
- Add optional local table-index matching/grouping with source provenance, bounded parsing and explicit identity limits ([#336](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/336)).
- Qualify academic-library, regional-periodical and UaRoots research routes, using general examples and actual access/coverage limits ([#338](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/338), [#339](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/339)).
- Trace Soviet POW-card references to their original lists while keeping identifiers, annotations, event dates, copied information and unresolved conflicts separate ([#340](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/340)).

## 1.55.0 — 2026-11-25

- Clarify autonomous targeted research in a provided browser session while preserving actual source/tool restrictions and the existing access, copying and privacy boundaries ([#325](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/325)).
- Qualify Bashkortostan finding-aid coverage and Yandex index roles; use searchable inventories to locate records without treating their descriptions as the records themselves ([#326](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/326), [#327](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/327)).
- Add selected official-dataset, Senate-announcement, book, Finnish newspaper, Turkestan and German travel/emigration routes with provenance, access, privacy and coverage limits ([#328](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/328), [#329](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/329), [#330](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/330), [#331](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/331), [#332](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/332)).

## 1.54.0 — 2026-11-24

- Extend the source catalogue with selected archival, community, historical-reference and emigration routes. Distinguish institutional records, derivative indexes, forum testimony and photographic context, with attributed access and coverage limits ([#322](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/322)).
- Qualify Nizhny Novgorod, Kostroma and Perm portal access and copy-use observations, distinguish military text cards from viewed document images, and resolve kinship words from the narrator's actual context ([#323](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/323)).

## 1.53.0 — 2026-11-23

- Add the Kavkazsky kalendar settlement-list route, distinguishing official bibliographic provenance, third-party copies and the sections and access actually checked ([#316](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/316), [#314](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/314)).
- Consider delayed civil registration beyond the event year, and coordinate given-name and patronymic variants as identity hypotheses. Use general examples and retain the limits of negative searches and identity evidence ([#317](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/317), [#318](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/318)).
- Coordinate requests sharing an affected source limit, and record journal times from the clock while preserving the separate meaning and uncertainty of source dates ([#319](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/319), [#320](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/320)).

## 1.52.0 — 2026-11-22

- Add optional local screening of recognized PAGE/ALTO/JSON/TXT page text, with fuzzy term matching, retained alternatives, explicit unread inputs and partial-failure reporting. Verify candidate records against their images ([#309](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/309)).
- Follow useful references and language versions from biographical articles, and choose metrical-book sections and maternal-family locations from the evidence available ([#310](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/310), [#313](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/313)).
- Expand Baltic/German and interwar Polish biographical routes with explicit provenance, access and coverage limits ([#311](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/311), [#312](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/312)).
- Add selected regional finding aids, supplementary record types and an Armenian tax-list route. Check actual pagination boundaries and compare like-for-like file digests ([#314](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/314)).

## 1.51.0 — 2026-11-21

- Check damaged Cyrillic in saved HTML before using an empty local search as evidence, recovering original bytes when available. Record GWAR viewer, card and TLS observations for the affected route and client ([#306](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/306)).
- Add a contributor-maintained archive-directory route, with a verified homepage link and provider-specific checks for actual holdings and online access ([#307](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/307)).

## 1.50.0 — 2026-11-20

- Distinguish a surname-only catalogue description from evidence identifying the requester, and revise candidates when linked document roles resolve the ambiguity ([#299](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/299)).
- Add НІБУ and archival.name source routes, qualify Rahvusarhiiv copy-order guidance, and preserve dated observations about source fields and search behavior with stated access and coverage limits ([#300](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/300), [#301](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/301), [#302](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/302)).
- Consider relevant conscription records for people described as civilians, and compare birth and later name forms as identity hypotheses ([#303](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/303), [#304](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/304)).

## 1.49.0 — 2026-11-19

- Check stated reply destinations within authorized case correspondence, and coordinate browser targets and shared focus during parallel research ([#292](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/292), [#293](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/293)).
- Preserve completed coverage when paid access expires and keep useful remaining checks visible among routes awaiting access, without requiring unknown prices ([#294](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/294)).
- Qualify provider observations about machine-derived names and places, joined date values and search failures. Trace register annotations to the correct row and compare uncertain digits with the same handwriting ([#296](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/296), [#297](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/297)).

## 1.48.0 — 2026-11-17

- Verify image quality and frame identity when obtaining a higher-resolution scan from a viewer. Preserve the qualified Szukaj w Archiwach resolution observation without case-specific locators or promises about permanent links ([#290](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/290)).
- Wait for completed search loading and verify applied filters before recording an empty result. Distinguish FamilySearch Records from Full-Text Search and retain uncertainty about tool-specific behavior ([#285](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/285)).

## 1.47.0 — 2026-11-17

- Preserve calendar-marked dates in canonical GEDCOM and verify date fields after destination import. A destination copy can use verified Gregorian equivalents while retaining the original reading and source ([#284](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/284)).
- Document qualified remote-viewing routes and access limits for the state archives of Smolensk and Bryansk ([#286](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/286)).
- Check the military section of household records and use relevant case forms in catalogue searches when they can improve coverage ([#287](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/287), [#288](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/288)).
- Compare a known FamilySearch record across equivalent search routes when a Cyrillic query returns an unexpected zero. Keep the service-specific behavior unresolved until it can be reproduced ([#285](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/285)).

## 1.46.0 — 2026-11-15

- Qualify Soviet POW enquiries by archival remit, add source routes for clergy families and digitised Kharkiv records, and distinguish Yandex participant-index coverage from the underlying record ([#269](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/269), [#273](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/273), [#277](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/277), [#278](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/278)).
- Compare baptism and birth dates using the event and calendar in each source. Check the scope and age coverage of confession lists, the identity and binding order of parish records, and alternate readings of names and narrow date ranges ([#270](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/270), [#271](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/271), [#272](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/272), [#274](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/274), [#275](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/275), [#281](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/281)).
- Qualify archive and viewer access observations, record the actual login state before reporting image access, and carry forward user-supplied readings with their provenance ([#276](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/276), [#279](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/279)).
- Check shareable evidence fields and attachments for indirect identification, including names of informants outside the tree and identifying source titles ([#280](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/280)).

## 1.45.0 — 2026-11-14

- Recover UTF-8 characters split at eligible GEDCOM 5.5.1 continuation boundaries during local validation, with a warning and without changing the source file ([#263](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/263)).
- Add an offline GWAR surname comparison for saved results with provenance and coverage retained ([#266](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/266)).
- Add qualified Lithuanian archive, volunteer index and surname-dictionary routes, and distinguish catalogue coverage from actual document access ([#267](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/267)).
- Check task-owned browser tabs before finishing or stopping, and report what was actually read, what is new, and why a significant repeat is needed when resuming a search ([#264](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/264), [#265](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/265)).

## 1.44.0 — 2026-11-13

- Improve the evidence audit’s reporting for composite artifact group labels, missing search-log links and out-of-scale confidence. Keep supported single-source claims conservative when the reason is recorded ([#244](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/244), [#255](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/255)).
- Restore isolated-script and module invocation for the GEDCOM checker. Flag unusual years in 5.5.1 exact header and change dates for manual review ([#254](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/254), [#257](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/257)).
- Check doubtful letters against competing forms, examine relevant parish-register parts and copies, use annual death summaries to prioritize reading, and qualify dated family mentions and only-candidate claims ([#249](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/249), [#250](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/250), [#251](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/251), [#252](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/252), [#253](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/253)).
- Describe archive viewer and search limits, distinguish FamilySearch catalogue and index coverage, and keep signed-in DNA work within the provider’s permitted methods ([#247](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/247), [#256](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/256), [#258](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/258), [#259](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/259)).
- Qualify negative archival replies, add Krasnoyarsk reference routes, and verify surname stories and executor handoffs in the existing workflow ([#248](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/248), [#260](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/260), [#261](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/261)).
- Add historical guidance on local newspaper notices for court divorces and on interpreting marriage wording, dates and titles in transitional parish registers ([#245](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/245), [#246](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/246)).

## 1.43.0 — 2026-11-12

- Check Basharchive frame matches and qualify Genotek's archive and locality filters. Check FamilySearch's image-browse tree and paging alongside its catalogue before drawing coverage conclusions ([#235](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/235), [#236](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/236)).
- Keep written family questionnaires neutral. Use relevant headings, parallel copies and the wording of household relationships to read confession lists, preserving contradictions and unverified links ([#237](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/237), [#238](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/238)).
- Separate loss reports, demobilisation destinations and later evidence. Check the effects of military search filters and distinguish unavailable images from missing records. Resolve field-post and unit-name changes with dated documents, and keep party-card chronologies tied to dated records ([#239](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/239), [#240](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/240), [#241](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/241)).
- Preserve the sources, locators, supported identities and meaningful qualifications of claims retained during biography edits ([#242](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/242)).

## 1.42.0 — 2026-11-11

- Use godparents and marriage sureties as dated leads, check composite parish volumes before concluding that years are missing, and review relevant changes before handing off a new shareable version ([#210](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/210), [#211](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/211), [#212](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/212)).
- Check browser targets and access barriers before continuing queued actions, and verify that a downloaded PDF covers the relevant pages before counting them as reviewed ([#214](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/214), [#216](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/216), [#218](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/218)).
- Expand qualified occupation-record and regional catalogue routes for Rostov, Kursk, Tomsk and Grodno. Read relevant finding aids and distinguish catalogue, film and image coverage. Use FamilySearch download controls within the applicable copy permissions ([#223](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/223), [#225](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/225), [#226](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/226), [#227](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/227), [#232](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/232)).
- Match archive correspondence to the receiving institution, check practical payment terms, coordinate sends and shared register IDs, and track substantive community replies in the existing case plan ([#228](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/228), [#229](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/229), [#230](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/230), [#231](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/231)).
- Verify strong military matches in the full card, compare record groups and burial lists, and distinguish dates and source claims in loss records. Separate archival routes for imprisonment and special settlement, and qualify searches filtered by recent catalogue updates ([#219](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/219), [#220](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/220), [#221](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/221), [#233](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/233)).

## 1.41.0 — 2026-11-11

- Reduce false GEDCOM lint warnings for ordinary birth-family links, recognized spouse labels and exact header/change dates. Keep disputed or ambiguous parent roles and unsupported date contexts explicit ([#201](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/201)).
- Check infant deaths before treating a namesake as an adult candidate, distinguish name-day recollection from birth evidence, and preserve unresolved Roman-numeral month readings without inventing a precise date ([#202](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/202), [#203](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/203), [#205](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/205)).
- Read FamilySearch change history against current state before planning a correction, keeping uncertain people separate and changes within existing authorization ([#206](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/206)).
- Add qualified Ukrainian registration, voter-list and court routes and Russian civil-registration, repression-file and burial routes. Distinguish catalogue or public-copy coverage from actual access, preserve record provenance, and check current rules with the holder ([#204](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/204), [#207](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/207)).
- Add five qualified catalogue, biography and historical-place leads. Generalize useful observations on composite books, duplicate copies, archive cards, source tabs and military context without carrying case-specific details or alternate access recipes into the catalogue ([#208](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/208)).

## 1.40.0 — 2026-11-09

- Add an optional local UTF-8 GEDCOM lint helper with bounded version-specific structural checks and selected case-register comparisons. Correct relationship matching and diagnostics, preserve valid version-specific forms, and make unsupported schema, calendar, pedigree, citation and importer checks explicit ([#199](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/199)).
- Add generalized Ukrainian archive routes for Archium, Poltava, Sumy, occupation-administration lists and Hetmanate revisions. Replace case-specific fingerprints and bulk-retrieval recipes with scoped search, accurate provenance and qualified coverage; a year filter does not establish living status ([#196](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/196)).
- Refine targeted checks of short household kinship formulas and their referents, without treating every kinship term as parenthood or requiring a crop for every readable record ([#197](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/197)).
- Add BillionGraves as a qualified community cemetery lead and consolidate source selection in the existing workflow. Respect its source-specific automated-access restriction, distinguish photographs from transcriptions and GPS coverage, and treat the FamilySearch collection as a dependent route rather than corroboration ([#198](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/198)).

## 1.39.0 — 2026-11-09

- Refine unindexed FamilySearch navigation with qualified DGS/item routing, film-title checks and mirror spellings. Distinguish public metadata from authenticated search and reuse existing access and coverage guidance ([#184](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/184)).
- Add a privacy-scoped route to published citizenship decrees and extend GASO finding-aid navigation. Distinguish a decree's statements from independently established family relationships, and clerical personnel records from parishioner lists ([#185](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/185), [#186](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/186)).
- Consolidate authorized result handoffs, unresolved application decisions and matching delivery provenance in the existing coordination workflow. Preserve explicit user budgets across continuations without introducing a queue, framework or default quota ([#187](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/187), [#188](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/188)).
- Keep plans conditional when living status is unknown, calculate kinship from actual relationship paths, and distinguish chat/export timestamps from photo capture dates. Correct the proposed cousin-degree example and avoid inferring timestamp semantics from a filename ([#189](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/189), [#192](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/192), [#193](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/193)).
- Extend qualified Chuvash, Volga German, Novgorod, Don, Tambov, railway and Kazakhstan catalogue routes. Preserve community-source labels, contributor observations and actual access limits ([#190](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/190), [#191](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/191), [#194](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/194)).

## 1.38.0 — 2026-11-07

- Verify that archive viewers show the selected frame or index cards before counting them as reviewed. Consolidate loading and retry guidance, preserve index-only scope, and qualify gaps in interleaved parish-book sections ([#174](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/174), [#182](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/182)).
- Add the Ingria Archive as an optional transcription and record-image lead, with publisher-reported coverage, reconstruction limits and task-scoped access ([#175](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/175)).
- Add a focused Armenia and South Caucasus research route and qualified Samara census, Shushi inscription and RKKA unit-reference leads. Keep source observations attributed, distinguish records from derived indexes, and quarantine the Shushi publication's exclusionary political narrative ([#176](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/176), [#177](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/177)).
- Correct SQLite Unicode matching guidance and preserve language-aware spelling variants. Add original, optional family-interview prompts through the existing testimony and privacy workflow; replace the proposed copied course handout ([#178](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/178), [#179](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/179)).
- Add the RVIO memorial-site map as a class C lead, separating user-submitted descriptions from individually checked inscription images and qualifying untested coverage ([#181](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/181)).

## 1.37.0 — 2026-11-07

- Add a qualified Bashkir revision-list index and refine Ufagen search and settlement-name disambiguation. Preserve transcription provenance, bounded coverage and date-specific locality checks ([#167](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/167), [#170](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/170)).
- Add Chișinău notarial inventory and Arcanum newspaper routes, with separate checks for catalogue descriptions, OCR, original documents and access ([#168](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/168)).
- Improve metric-book month identification and handling of OCR or model disagreement. Preserve unresolved readings and distinguish birth from baptism ([#171](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/171)).
- Record dated Ukrainian archive restrictions affecting Belarusian applicants with current applicability qualified. Add Belarus civilian-camp, auction and optional public web-archive routes with provenance and access boundaries ([#172](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/172)).

## 1.36.0 — 2026-11-05

- Extend Belarus, Podlasie and Volhynia archive navigation with scoped intake, parish-copy and catalogue observations. Preserve bounded index coverage and resume access checks when conditions change. Add Belarusian parish and burial finders and a second route into PTG indexes ([#160](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/160), [#161](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/161)).
- Add Bashkortostan book, catalogue and index routes with bounded collection coverage and separate derived fields from original readings. Extend surname-free revision guidance to a published nineteenth-century example and clarify the patronymic form ([#162](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/162), [#163](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/163)).
- Clarify how to search a metric book and closely read a selected entry, including doubtful handwriting and comparison of enhanced scans with originals. The montage helper reports skipped unnumbered images, emits completed sheet paths as it works and gives a restart frame after a handled failure. Incomplete outputs are cleaned up while existing sheets are protected ([#164](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/164)).
- Add qualified Jewish, emigration and Siberian source routes and clarify the role of MyHeritage ancestral places in DNA-match research. Preserve claim-level provenance and distinguish original records from indexes, mirrors and tree hints ([#165](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/165)).

## 1.35.0 — 2026-11-04

- Credit Viktor in the English README footer for the conversations about using Claude for family-history research that helped inspire this skill.
- Add archival catalog and Moscow meshchanin navigation, a dated Nizhny Novgorod fund-guide route and qualified RGASPI party-record catalog leads. Separate contributor observations and edition history from current access, holdings and person-level evidence ([#96](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/96)).
- Preserve historical place labels in foreign POW indexes and validate query conditions against returned rows. Attribute anomalous Geneteka/Arolsen observations without diagnosing their cause or implying a safe request threshold; use the existing validation and access workflows ([#158](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/158)).
- Add qualified German, Finnish and Polish POW and burial sources, retaining per-record provenance and attributed access observations. Keep routine permitted downloads autonomous and scope requester-data handoffs to the affected action ([#157](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/157)).
- Add premarital examination records, bride-parish searching and multi-parish copy-volume navigation. Keep birth-range estimates provisional, identify each claim's informant or attached record, and consolidate copy/coverage guidance in its existing home ([#156](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/156)).

## 1.34.0 — 2026-11-04

- Add focused troubleshooting for files accepted by a local GEDCOM parser but rejected by the user's chosen importer. Distinguish version-specific dates, identifiers and escaping from service compatibility; preserve provenance and uncertainty, use optional synthetic diagnostics, and guard existing trees against destructive subset reimports. Remove unsupported service-template guarantees and retain local exports without requiring a particular parser or external upload ([#154](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/154)).

## 1.33.0 — 2026-11-03

- Extend military research with casualty-list family columns, wound-card references, burial and reburial records, and qualified municipal war-list leads. Keep search-field behavior and evacuation-database observations attributed; reuse existing preservation, identity and source-dependence guidance ([#143](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/143), [#148](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/148), [#150](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/150)).
- Add an Orenburg Cossack research route for Chelyabinsk and Verkhneuralsk, qualifying the Vishnevsky surname guide's coverage, modernized spelling and revision mentions. Include the free Three Pines collection and optional read-only source tools without making them a dependency or automating installation; preserve differences between geographic guidance, source mentions and established residence ([#144](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/144)).
- Add Latgale and eastern Belarus duplicate-register routes and contextual Polish/Latin reading guidance; qualify Latvian archive, cemetery and periodical coverage. Refine place-filter controls, civil-register date and access checks, parish aliases and handwritten section-year verification ([#145](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/145), [#146](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/146), [#147](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/147)).
- Add qualified Bashkortostan burial and Timenote routes, distinguish former settlements from modern reservoir geography, and clarify family-interview and archive-request observations without inferring complete coverage or source independence ([#148](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/148), [#150](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/150)).
- Preserve existing reading coverage when a separate index is absent and coordinate overlapping assignments through existing write ownership and handoff rules, allowing shared reading and verification instead of mandatory source reservations ([#149](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/149)).

## 1.32.0 — 2026-11-02

- Preserve significant evidence and disputed exclusions selectively, validate saved copies and plan storage for large permitted downloads. Distinguish obtained, overviewed and substantially read scan ranges when handing off work, including gaps and corrected coverage ([#133](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/133), [#134](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/134)).
- Separate family testimony about child counts, birth order and remembered relatives; preserve corrections and reassess dependent claims. Consolidate optional independent reading, preserve full identity-review context and distinguish continued acts and social roles from kinship ([#135](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/135), [#136](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/136), [#138](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/138)).
- Add a bibliographic personal-name dictionary route without treating name variants as identity evidence. Make access handoffs actionable through exact document locators and changed-condition rechecks in the existing browser workflow ([#137](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/137), [#139](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/139)).
- Consolidate long-running research continuity, correction history and evidence-qualified reader-tree guidance in existing references. Add qualified Mari El, Pavlodar and Uzbekistan archive routes and safe cleanup of completed agent-created tabs; omit numeric research quotas, parallel policy documents and unnecessary private-case fingerprints ([#140](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/140)).
- Add the Russian State Library catalogue and proportional annual-index navigation, retaining page-image verification, actual search coverage and the distinction between an index's publication year and its covered period ([#141](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/141)).

## 1.31.0 — 2026-11-01

- Add the Minusinsk museum's digitized newspapers and district-library memory books and local-history guides, with institutional provenance, attributed access checks and collection-specific evidence limits ([#126](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/126)).
- Refine burial-register and Siberian archive routes with dated contributor observations, bounded query results and API-filter checks. Add Ritual-portal/Sveca as qualified leads; keep mirrored records dependent, sampled coverage uncertain and access restrictions under the existing workflow ([#127](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/127)).
- Clarify control queries, church dedications and DNA-match field provenance without treating a failed control as a diagnosed fault or a service label as proof of ancestry. Improve targeting near consequential UI controls using the available browser tools and report only verified accidental-action outcomes ([#128](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/128)).
- Record the observed separate timers for prepaid GIS UIAD orders while preserving flexible session lengths and current-term checks ([#129](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/129)).
- Add early-revision methods for surname-free households, alternate settlement names, parish clues and alphabet references. Compare changing household numbers and conflicting ages as evidence, retaining separate candidates where identification remains uncertain ([#130](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/130)).
- Improve general FamilySearch browsing through existing title/year/DGS guidance, volume inventories and image-restriction checks; distinguish online coverage from archival survival instead of adding one province's collection ([#131](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/131)).

## 1.30.0 — 2026-10-31

- Add a manually contributed Japanese README and its link from the canonical English README, preserving the existing language snapshots ([#122](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/122)).
- Preserve displayed PDF image geometry when preparing OCR, distinguish source-page coverage from overlapping crops and replacement OCR outputs, and revisit negative findings affected by preparation errors. Add two synthetic reasoning scenarios ([#123](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/123)).

## 1.29.0 — 2026-10-31

- Reconcile conflicting family-tree exports and research summaries at the claim level, preserving provenance and prior decisions through repeated imports. Distinguish catalog descriptions, available scans and the portions actually read when comparing archival coverage; add focused reasoning scenarios and extend the existing shelfmark-correction case ([#120](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/120)).

## 1.28.0 — 2026-10-31

- Add qualified Irkutsk, GIS UIAD and regional archive routes with dated access observations, current-term checks and historical RGADA copy guidance. ([#98](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/98), [#99](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/99), [#100](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/100)).
- Expand Moscow civil-registration, metric-book and digital-library navigation; preserve surname-free records and bounded search observations without a manual-only workflow. ([#101](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/101), [#102](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/102)).
- Refine Moscow burial, Ukrainian archival and Holodomor memory-book source guidance; preserve image provenance and use existing local tools for large PDFs. ([#103](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/103), [#104](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/104)).
- Clarify multi-file FamilySearch groups, relevant place variants, full-document OBD access and redacted military fields; add period-specific Julian/Gregorian offsets. ([#105](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/105), [#106](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/106), [#107](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/107)).
- Qualify Yandex, probate, Open List and RGIA census leads, including the actual partial centenarian index and restricted fields. ([#108](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/108)).
- Add central, north-western, Volga, Ural, Siberian and southern regional archive routes, regional repression and resettler indexes, and local civil-register transfer examples; retain the Kuban Cossack-only scope. ([#109](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/109), [#110](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/110), [#111](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/111), [#112](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/112), [#113](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/113), [#114](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/114)).
- Add three published Vilnius Commission inventory volumes with copy-level provenance and a proportional OCR method for indexes, page mapping, errata and document context. ([#117](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/117)).

## 1.27.0 — 2026-10-30

- Add municipal and regional burial-register routes with attributed access observations, conservative source labels and explicit coverage limits. Preserve civil dates rather than automatically shifting UTC values; distinguish observed connection failures from geographic restrictions ([#89](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/89)).
- Read OCR hits in their record and table context, including a household continuation when relevant. Distinguish missing search hits from unverified archive coverage and qualify search-operator observations ([#90](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/90)).
- Add officer-card photograph and military-registration leads without treating an unspecified registration exit as death or an upper life bound. Preserve relatives' identification testimony and assess its dependence through the existing evidence protocol ([#91](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/91)).
- Consolidate surname-form variants, abolished-district checks, access-failure history and worker scratch-file isolation into their canonical guides, without a separate per-resource log or guaranteed cache safety ([#92](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/92)).
- Add the Omsk library's Akmola reference books as a historical-geography route, with verified sample pagination and a synthetic reasoning scenario; keep OCR and administrative lists distinct from identity, residence and kinship evidence ([#93](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/93)).
- Add NLR memorial-book discovery and KazNEB settlement-plot publications with object-level provenance and access limits; distinguish plot tables from immigrant-family lists and hosted copies from independent evidence ([#94](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/94)).
- Preserve search history after corrected research inputs, choose targeted rechecks and reassess affected identifications without resetting unrelated research. Add a fictional reasoning scenario ([#95](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/95)).

## 1.26.0 — 2026-10-29

- Add two qualified holdings-discovery catalogs for the 1897 census and distinguish them from published statistics and personal records. Separate Soviet census guidance, verify catalog leads against archival inventories, and retain uncertainty when an inventory is unavailable or a locality is absent from a catalog. Add an attributed RGIA inventory 11 route for settlement and population summaries without assuming that names are present ([#87](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/87)).

## 1.25.0 — 2026-10-29

- Refine Perm and Bashkortostan source navigation with attributed contributor observations, correct the Basharchive project attribution, and distinguish routing diagnostics from demonstrated geographic restrictions. Explain restoring an allowed direct connection through the user's existing client without relying on another site's IP display ([#78](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/78), [#79](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/79)).
- Clarify the evidence needed to assign a distant DNA match to a parental side; a sibling's non-match or absent X segment alone does not establish that side. Keep unproven surname links as hypotheses without requiring one particular evidence route ([#80](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/80)).
- Add an optional local column-strip montage helper for reviewing saved scan series with Pillow. Preserve source images and existing output, reject ambiguous frame numbers and empty crops, and verify candidates against full records; retain existing image tools as alternatives ([#81](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/81)).
- Refine requests for unnamed children and revision-list coverage split by estate, institution or owner. Add an editable anonymized CANO request specimen, with archive-specific requirements checked through the existing correspondence workflow ([#82](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/82), [#83](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/83)).
- Add the FNP probate index as a qualified death-record lead, distinguishing notarial districts from established residence, exact-name behavior from broader matching, and contributor observations from verified form guidance ([#84](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/84)).
- Add Soviet maternal-award records as a route to family information, with original regulations and an archive finding aid; distinguish qualifying children from complete family composition or biological relationships ([#85](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/85)).

## 1.24.0 — 2026-10-29

- Add Rootera as a qualified 1897 census index route and explain how to handle reported placeholders in locked fields. Keep the support explanation attributed and dated, leave closed fields unknown, verify accessible data against archival originals, and correct earlier interpretations without losing the observation history. Distinguish published Latgale coverage from complete coverage of Latvia ([#76](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/76)).

## 1.23.0 — 2026-10-29

- Add adaptable institutional request scenarios for event records, known files, household records, additional civil-register details and departmental files. Reuse existing authorization, access and negative-result guidance without requiring exhaustive searches before a useful request. Plan child-to-parent record searches from established facts, account for varying household-record fields, and distinguish migration petitions from completed moves ([#74](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/74)).

## 1.22.0 — 2026-10-29

- Adopt an editorial HTML report design after comparing three alternatives. Put an evidence-qualified family tree in the header, link relationships to their supporting records, and adapt it to the known family without inventing relatives. Improve reading hierarchy, keyboard navigation, small-screen tables and print layout; keep evidence-label explanations in print. Use multilingual system-font fallbacks and preserve original alphabets without remote font downloads. Keep photos and thematic sections optional and PDF export explicit.

## 1.21.0 — 2026-10-29

- Make a complete HTML report the default final deliverable; generate PDF only when the user explicitly requests it, reusing the HTML. A report for relatives does not imply PDF. Reuse the existing report template under its format-neutral name, add a screen layout, clarify the audit script's Markdown scope, and keep useful partial results independent of PDF tooling. Add a reasoning scenario for the default HTML report and retain explicit PDF-request coverage.

## 1.20.0 — 2026-10-29

- Replace the app-specific family-tree integration with portable local GEDCOM exports, using 5.5.1 UTF-8 by default or the version required by the user or chosen software. Preserve source citations, evidence status, original files and the existing case registers; leave application choice, MCP setup and automatic external-tree synchronization outside the skill. Replace the integration scenarios with focused GEDCOM cases and retain the canonical tree-import guidance.
- Update the English README and all 17 translations for the GEDCOM workflow, and remove the translation-status and monthly-maintenance notices from localized READMEs.

## 1.19.0 — 2026-10-28

- Add a language bar below the README cover and complete README translations in Russian, Belarusian, Kazakh, Ukrainian, Polish, German, Romanian, Estonian, Latvian, Lithuanian, Georgian, Armenian, Azerbaijani, Kyrgyz, Tajik, Turkmen and Uzbek. Keep installation commands and reference links usable in every language; label translations as monthly maintainer-reviewed snapshots.

## 1.18.0 — 2026-10-28

- Add a focused forced-labour and displaced-person research route through Arolsen, German civil registers and local and Soviet records. Link current official Hessen catalogue guidance, qualify contributor observations, date formats, coverage, fees and access; reuse existing name, identity, evidence and correspondence protocols without exhaustive-search or manual-only gates ([#69](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/69)).

## 1.17.0 — 2026-10-28

- Add Vyatka archive, church-periodical and regional-library discovery routes; distinguish independent access checks from contributor observations and retain per-file provenance, rights and coverage limits. Check directory sections and index coverage before drawing negative conclusions about employment ([#67](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/67)).

- Distinguish completed accessible checks from routes awaiting user action in research conclusions; reuse the existing access hand-off guidance and record actual blockers without inferring a need to install certificates from a TLS error. Add a focused reasoning scenario ([#68](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/68)).

## 1.16.0 — 2026-10-28

- Add focused DNA-evidence guidance for platform copies, related matches, measured observations versus inferred ancestry, segment and ethnicity-estimate limits, and private task-authorized account work. Reuse claim-level independence, existing statuses, artifact categories and privacy/correspondence rules; qualify locality and endogamy clues and cite the provider's method descriptions ([#66](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/66)).

## 1.15.0 — 2026-10-28

- Report register rows with fewer CSV fields than their header before missing values are normalized, identifying the row and field counts so truncated or misaligned evidence can be corrected. Preserve explicit empty cells and unknown optional values; add a synthetic regression for a short artifact row ([#65](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/65)).

## 1.14.0 — 2026-10-28

- Use a suitable connected FamilySearch MCP for structured reads and task-authorized tree changes; preserve the selected destination, actual filters and scope, evidence provenance, privacy and read-back after ambiguous writes. Keep browser research available and avoid requiring a particular server or browser-session extraction ([#63](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/63)).

- Add GWAR prisoner-of-war cards through `--kind pows`, include them in the default selection, preserve direct card locators and document how to resume older checkpoints. Add a synthetic CLI regression for explicit POW selection and the expanded default query ([#64](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/64)).
- Add qualified source routes for Moscow archive requests, Volga German personal books, Voronezh digital access, Moscow Oblast burial records, Odesa archival collections and German consular registers. Consolidate existing Voronezh navigation, distinguish official descriptions from contributor observations, and omit private-case details and unsupported negative coverage claims.

## 1.13.0 — 2026-10-28

- Refine targeted reading of machine-recognised metric books: choose useful pre-reform name variants, open truncated case titles, distinguish parish sections and pages without recognised text, and preserve viewer captures as screenshots. Keep full-volume reading optional and qualify contributor access observations ([#62](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/62)).
- Add the Danish Red Cross POW route at Rigsarkivet, distinguishing the approximately dated Russian-prisoner card index (1915–1918), Russian-prisoner lists (1917–1918) and German-prisoner lists (1915); record the limited surviving sample boxes and list packet. Verify document provenance, keep identity candidates separate and centralise paid-order conditions in the existing correspondence guide.
- Check historical civil-registration jurisdictions and present-day custodians when later boundary changes move village records between regional archives.
- Treat unverified search-result loading as incomplete coverage using existing statuses; an empty HTML table does not establish an absent record or a JavaScript failure.
- Keep confidence consistent between family-report summaries and the main text; adapt narrative, plans and reader checks to the task without requiring a second reader or extra deliverables. Add six reasoning scenarios for these distinctions.

## 1.12.0 — 2026-10-28

- Add official civil-registration request starting points and distinguish online filing from remote delivery; reuse existing correspondence tracking and verify each service's current conditions. Refine targeted reading of ZAGS alphabetic indexes and contextual reading of difficult scan fragments with existing image tools ([#60](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/60)).
- Expand source navigation for libraries, historic maps, repression records, Finland, Baltic and Polish collections and emigrant records; update moved addresses. Qualify contributor access observations, preserve record provenance and source dependence, and consolidate Commons discovery into the existing archival-copy guidance ([#61](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/61)).
- Use a connected Arca family tree as research material and write evaluated results with source citations and evidence marks, without repeated approval for ordinary operations. Respect the user's project and output choice, connection permissions and existing private-file rules; preserve user records and keep registers and pending work in the case folder ([#59](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/59), [#58](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/58)).

## 1.11.0 — 2026-10-28

- Preserve the original settlement, volost, uyezd and gubernia when registering new GWAR leads, retaining source snapshots and deduplication; correct the official CDIAK domain ([#55](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/55)).
- Add the third-party RGADA Search index with metadata/PDF search modes, inventory provenance and bounded negative-result guidance ([#56](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/56), [#54](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/54)).
- Add Velikiya Opisi volunteer inventories and document indexes, with result-type and coverage filters, archival verification and claim-level source dependence ([#57](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/57)).

## 1.10.0 — 2026-10-27

- Add the official DAKhMO metric-book catalog and the Ukrainian Wikisource archive directory; distinguish catalog holdings, volunteer navigation and individual scan provenance, rights and access ([#52](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/52)).

- Refine targeted WWI locality/name searches, historical place and parish checks, OBD filter diagnostics, timed archive access and request-channel guidance. Keep contributor access observations qualified, use canonical locale guidance and avoid mandatory bulk searches. Preserve GWAR report/hospital card locators and allow the three source CLIs to run in isolated Python mode ([#50](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/50)).
- Keep Cyrillic CLI output and error messages readable when Windows agents capture legacy-encoded pipes; share UTF-8 stream setup through the existing common helper and decode captured test output explicitly ([#51](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/51)).

## 1.9.0 — 2026-10-27

- Add targeted urban-directory and education-list research, qualified OCR and name-frequency clues, and flexible record routes for a child/parent name mismatch; keep private case details out of examples and record actual source-access limits ([#48](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/48)).
- Add the optional Skills CLI installation route, explaining project and personal scope while retaining direct installation ([#41](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/41)).
- Add a Bessarabia/Moldova research route with historical jurisdictions, Romanian name variants and ANA fond 211 inventory navigation; verify parish, volume structure, calendar and coverage for each document ([#43](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/43)).
- Add verified ANA certificate-request guidance and FamilySearch Moldova collection descriptions, distinguishing public catalog access from image access and contributor observations from confirmed coverage.
- Compare distorted place names against selected records of the same historical jurisdiction and contemporary settlement lists; preserve candidates and assess independence through the existing evidence protocol ([#44](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/44)).
- Add offline `gwar.py places` to group saved settlement spellings and rank possible readings without identifying places automatically. Preserve record namespaces, conflicting snapshots and input evidence; keep settlement names containing administrative-unit letter sequences.
- Choose evidence-led name and patronymic combinations when a search mode requires exact matches; keep variants as hypotheses without requiring exhaustive permutations.
- Add targeted Chechnya deportation and special-settlement research routes, name and locality clues, and current archive-request starting points; keep field observations qualified, assess copies per record, and check surviving collections before concluding that a file was lost ([#45](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/45)).
- Add the official Altai State Archive index for the 1917 agricultural and urban census, distinguish index entries from household forms and document their dependence, incomplete coverage and dated service conditions; select forms by the research question ([#46](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/46)).
- Keep long scan reading resumable with small batches, compact delegated results where available and progress within the user's existing budget ([#40](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/40)).
- Correct overgeneralizations about house numbers, name/kinship formulas, surname clusters and OBD personnel coverage; quarantine the reported unsafe former memorial domain and qualify unavailable-source observations ([#42](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/42)).

- Register manually described source leads through the existing local helper with resource-scoped snapshots, unknown provenance and optional coverage; add an optional resumable-plan template, a malformed-CSV diagnostic and a warning for found searches lacking artifact links ([#47](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/47)).

## 1.8.0 — 2026-10-27

- Add targeted discovery routes for Zhnivo, Belarus’s SODD NAF archival catalog and hryc.by, preserving source provenance, access limits and verification against original documents ([#39](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/39)).
- Refine Geneteka territory, parish, parent and pair searches, event-year and recent-index filters, and record-type coverage checks.
- Add six reasoning scenarios for Belarusian and Ukrainian source selection, participant roles, OCR context and unavailable originals.

## 1.7.0 — 2026-10-26

- Add targeted use of public funeral-agency burial catalogs to locate historical gravestones, with task-relevant private evidence, claim-based source dependence and a verified general catalog link ([#37](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/37)).
- Offer compact, prioritised next checks when useful for a progress report or hand-off, explaining their purpose, access, executor, known costs and dependencies; adapt the format to the task and use existing coordination guidance for parallel work ([#36](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/36)).
- Add targeted FamilySearch discovery guidance and local name searches across saved evidence fragments, including principal names without an optional participant list, relatives, witnesses and name variants ([#28](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/28)).
- Record observed index states and unresolved coverage, with source context and file checksums.
- Add bounded GWAR WWI person/locality searches with checkpoints, source-image locators and evidence-preserving registration; distinguish the volost field from the settlement field.
- Deduplicate unchanged source snapshots without creating persons, claims, relationships or independence assessments; keep the existing evidence protocol and case registers.

## 1.6.0 — 2026-10-26

- Coordinate parallel register changes and archive processing with existing tools, preserving current edits and distinguishing preparation, import and verification ([#31](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/31)).

- Support user-authorized institutional requests through existing mail integrations or official channels, with precise sending states and reply provenance ([#30](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/30)).

- Assess information dependence for each material claim rather than equating a shared institution with shared evidence ([#29](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/29)).

- Limit marginal-note conclusions to the administrative action and parties actually named, preserving uncertainty about life status and request dates ([#27](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/27)).

- Check saved-search scope and proposed archive-locator corrections against actual coverage, dates and catalog context ([#24](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/24)).

- Distinguish rows, acts, people and event dates when reconciling register numbering and totals ([#23](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/23)).

- Verify scan identity, extent and content, preserve distinct source photographs, and avoid treating faint pages or unusable text layers as negative evidence ([#22](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/22)).

- Clarify manuscript reading, crop provenance and the distinction between repeated transcription and independent evidence ([#20](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/20)).
- Explain how to import existing GEDCOM/JSON trees into the current research workflow as traceable leads, preserving original files, external IDs, separate candidates and living-person privacy without requiring a dedicated converter ([#25](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/25)).
- Continue searches beyond an expected parish using explicit coverage, evidence-led locality choices and qualified indirect time bounds; distinguish absence from death and preserve chronology conflicts ([#26](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/26)).
- Allow one CAPTCHA attempt through normal controls in the agent’s internal browser when supported and permitted; open the affected tabs when user verification or login is needed, while other research continues.

## 1.5.0 — 2026-10-25

- Incorporate PR #17's gravestone-to-military-family route and Soviet civilian employment, awards and evacuation research, with regional examples and separate identity and relationship conclusions.
- Consolidate access and collection-coverage guidance in existing references; distinguish digitization from availability, contributor observations from verified policies, and dependent copies from independent evidence.
- Add official archive starting points for the Caucasus and Central Asia, make coverage of all 15 former Soviet republics explicit, and use «страны Балтии» in Russian documentation.

## 1.4.0 — 2026-10-25

- Autonomous, resumable research continues while questions, logins or access requests await a reply. Intake asks only what materials are already available and reuses supplied information.
- Routine public historical searches, permitted evidence downloads and local processing need no repeated per-file approval. Sources and query variants are chosen for the question rather than an exhaustive checklist.
- Reports and templates adapt to available evidence. Partial findings remain useful; PDF is optional, and ordinary English words and archive identifiers no longer block PDF generation.
- Evidence audit normalizes independence-group labels, checks direct evidence and provenance on the same artifact, and flags contradictory evidence and invalid person references. Existing research cases are reused.
- Private cases stay outside the skill checkout; source links and FamilySearch source categories are clarified. Release history lives here instead of expanding the README.
- Available skill updates are offered to the user without pausing research; no custom updater is required.

## 1.3.0

General rules for a complete first pass, photo search and a readable PDF for the family. They were prompted by a real case (a WWII officer), where a family memorial page with a certified service-record extract and photos turned up only after the report was "done", but they apply to any line: peasant, urban, repressed, emigrant or Jewish families, and women's lines.

- **Ask the family first.** Before searching, the agent asks once whether relatives have researched this person before, which trees and pages the family keeps (FamilySearch, Geni, MyHeritage, VGD forum threads, and memorial bases that fit the case: Immortal Regiment, Bessmertny Barak, Posledny Adres, Yad Vashem testimonies) and who holds documents, letters, albums and family records. The answer goes to `prior_family_research` in the intake.
- **Coverage checklists.** `references/source-strategy.md` section 12 has checklists for church books, revision lists and censuses, civil registration after 1918, repression and deportation, evacuation, POWs and Ostarbeiter, emigration, Jewish communities and military service. Every item must be closed in `search-log.csv` as `found`, `not-found`, `blocked` or `skipped` before the report. A rich first database no longer ends the search.
- **Name variants in every database.** е/ё, -ев/-ов, female forms, maiden and married surnames, Polish, Yiddish, German and Romanian spellings, church and everyday first names.
- **Site-internal search for family and memorial pages.** An empty web search does not cover a site's internal database; the agent uses the site's own search when available.
- **Grade materials, not websites.** A scan of an original on a family page is an `image-of-original` artifact with its own provenance; the page's text is family testimony.
- **Photos in the main pass.** `references/photo-search.md`: where to look (documents, albums, family pages, school and workplace groups, gravestones, files that may contain photos), identification by caption and provenance only (no face recognition), dating by studio stamps and mounts or by uniform as a hypothesis, maximum available resolution, `not-found` limited to the sources actually checked, a `photos/` folder with a README (`assets/photos-readme.template.md`). `init_case.py` now creates `photos/`.
- **Readable PDF for the family.** `assets/report-pdf.template.html` and `scripts/build_pdf.py`: a clean A4 layout with plain-language reliability labels instead of internal statuses. Required sections: summary, the person and their family, a "how we are related" chain with a label on every parent–child link, timeline, documents, contradictions, where we searched without result, next steps and sources. Optional blocks: places and jurisdictions, military service with awards, repression and rehabilitation, migration and emigration, photos and document scans. The script refuses to build if internal IDs, English statuses or unfilled placeholders remain in the visible text, then prints via headless Chrome, Chromium or Edge.
- **Military database notes** (field lessons): award sheets have higher commanders' resolutions on the reverse side; 1944–1957 long-service awards are distinguished from combat awards by the decree title.

## 1.2.0

The seed catalog previously leaned heavily on Russia; this release expands coverage of the other claimed jurisdictions; archive coverage and current access still need checking for each case:

- **Central imperial/Soviet archives of Russia:** RGIA (St. Petersburg), RGADA, RGVIA, RGAVMF, GARF, plus digitized provincial address-calendars (Presidential Library).
- **Ukraine and Belarus:** CDIAL (Lviv), CDIAK (Kyiv), Ukraine's national archives portal, and the National Historical Archive of Belarus (Minsk).
- **Moldova:** Bessarabian metric books 1820–1924 at the National Archives, with online certificate requests (the domain changed to `arhiva.gov.md`).
- **The Baltics:** Latvia's Raduraksti (church books, revision lists, 1935 census), Lithuania's ePaveldas, Estonia's Saaga.
- **Poland and the Habsburg layer:** Szukajwarchiwach, Geneteka (volunteer index covering Polish, Lithuanian, Belarusian and western-Ukrainian parishes), AGAD (historical eastern-territory collections), Matricula Online, Mapire (Habsburg cadastral and military maps), Kriegsarchiv and successor-state archives (military personnel records; custody and survival depend on period and origin).
- **Jewish families of the region:** JewishGen, JRI-Poland, Yad Vashem, Routes to Roots Foundation (which archive holds which town's surviving records).

New reference **`references/habsburg-galicia-bukovina.md`**: the jurisdiction chain 1772–1945, Austrian-era metric books and consistorial copies, calendar verification by confession, period, and individual register (a 12- or 13-day discrepancy is a hypothesis to investigate), Habsburg conscription records, Galician land cadastres (Josephine and Franciscan records — household and landholding evidence that helps disambiguate namesakes), and a storage map for each record type. New eval cases cover the Galician jurisdiction chain and the 13-day date conflict.

## 1.1.0

Version 1.1.0 adds `references/field-lessons.md`, distilled from a real multi-week research case. Personal data from that case is not included.

- **Unindexed scans.** Most ex-USSR church books on FamilySearch are images only. The file shows how to find the right film (including archive-reference-to-film mapping), map it, skim the key column and zoom on candidates. It also covers what to log.
- **Reading cues that link records.**
  - An exact birth date in a marriage register can match a baptism day for day.
  - House numbers persist for decades.
  - Stillbirths are listed among births.
  - Patronymic formulas: Ukrainian possessive forms, Romanian *fiul lui / n.*, Church Slavonic, German.
  - Clerk name swaps, such as Grigorie and Gheorghe.
- **Marginal annotations.** Later Soviet-era notes on old registers show when a certificate was issued, which is evidence that the person or their family was alive and requesting documents.
- **Repression and deportation records.**
  - Published document collections and their typical contents.
  - How rehabilitation books group people.
  - How to read a "basis" column such as a 25-year sentence.
  - Why a family is linked to a deportation operation, not to the local incident used to justify it.
  - How to draft an archive request.
- **Military databases.** WWII loss records (survivors are absent), "surname nests" built from birthplace clusters, and which portals put up CAPTCHAs. Austro-Hungarian WWI casualty lists help for Galicia and Bukovina.
- **Places that no longer exist.** Liquidated hamlets, redrawn districts, and the difference between "born in" and "grew up in". Also archives in occupied or war-damaged areas.
- **Family materials as sources.** Passports, oral-history recordings with timestamps, and the user's own notes, all tagged by source type.
- **Browser technique.** Deep-zoom tile crops, composite column views for fast skimming, keeping long jobs in their own tab, polite crawling and retries.
- **Knowing when to stop.** When public sources are exhausted, the agent says so once, prepares questions for living relatives and request drafts for archives, and does not invent or loop.

Also in 1.1.0:

- The agent replies in the user's language; the intake template defaults to `requested_output_language: auto`.
- The skill description is bilingual, so it triggers for English-speaking users too.
- **CAPTCHAs are handed to a human.** The agent never solves or bypasses them, and the user signs in to sites themselves.
- More seed sources, each with a reliability class and role.
- New eval cases: language matching, unindexed scans, house-number identity, birthplace conflicts, exhausted sources, repression lists.
