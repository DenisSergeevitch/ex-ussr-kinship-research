# Archive catalogues on the Tomica platform

Several Russian regional archives run the same catalogue software. Known installations
checked on 11.12.2026: `catalog.krasarh.ru` (State Archive of Krasnoyarsk Krai) and
`archtomsk.tomica.ru` (State Archive of Tomsk Oblast). Others may share the layout.

## Detect it

`/search?p0.v=<query>&type=simple&p0.c=<id>&p0.a=<id>` returns an application shell:
navigation, empty result area, no case titles in the HTML. Absence of text in that HTML
does not mean the catalogue has no records. The `p0.c` and `p0.a` values are per installation
and come from the live search form, not from documentation.

## Read results without clicking through pages

One browser pass is enough to learn the identifiers; the rest can be replayed with ordinary
HTTP requests against the same endpoints.

1. Open the search URL in a browser and capture XHR requests. The result set gets a
   `treeId`: `/ajax/tree/<treeId>?page=1&nPage=1&id=0&...`.
2. `/ajax/tree/<treeId>?...&id=0` returns the tab nodes of the result set, for example
   `Фонды (9)`, `Описи (4)`, `Дело (948)`, `Документы (91)`. Each node id encodes the tab and
   its size: `<component>_<part>_<count>` (`1037_0_292` = "Дело (292)").
3. Records of a tab: same URL with `nPage=<page>` and `id=<tabId>`. `nPage` is the page number
   (20 records per page); the `page` parameter is ignored. The first node of every response is a
   pagination row with the text `1,1,<current>,<next>,<total>`.
4. A single record card: `/ajax/obj/<objectId>/<treeId>?children=false`. The `objectId` is the
   node id of the row itself, not the tab id — using the tab id returns HTTP 400. The JSON
   carries `Шифр`, `Наименование`, `Крайние даты`, `Аннотация` and the fond/opis/delo numbers.
5. Continue the tab with `nPage=2,3,…` until the pagination row reports the last page.

## Practical notes

- A page can take 5–10 seconds. A result set of 900 cases is a multi-minute job: write progress
  and harvested rows to a file, and do not hold one agent turn open polling it.
- Harvesting is descriptive only. A catalogue entry confirms that a file exists under that
  title; it does not confirm that the book, year or section survived, and a missing title does
  not prove the record is absent. Check the inventory and the current custodian.
- Both installations above catalogue fonds, opisi and dela; scans, where they exist, are served
  elsewhere and usually require an account or a reading room.
