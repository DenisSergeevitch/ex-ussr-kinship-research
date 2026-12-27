# Delivering HTML reports, kinship charts and optional PDF exports

Open when creating or updating `<case>/report.html`, generating SVG charts with `scripts/kinship_charts.py`, or exporting `<case>/report.pdf` on explicit request. Skip for plain-text or Markdown replies.

## Standalone HTML report (default deliverable)

Deliver a standalone, readable HTML report, e.g. `<case>/report.html`. Use `assets/report.template.html` by default. It opens with an interactive family explorer above the complete written report. Fill the HTML as described in the template comments. Keep the final script and its content policy unchanged and the report usable without JavaScript. For a reader's connected-family-only tree follow `references/evidence-protocol.md` (`## Connected tree for the reader`). Fill the document language, text direction and all visible and accessible text in the output language, including navigation, legends, alternative text and chart descriptions. Preserve names in their original scripts and choose suitable system fonts. Other available tools may generate the HTML. Text or Markdown suffices for a short answer. Honor an explicitly requested format.

- Lead with the requested line. For example, show an unproven parent beside the missing connecting act and describe a larger namesake family separately, outside confirmed counts. Give each displayed person a card. Link each relative to a specific evidence row, qualify uncertain links and keep unconnected candidates separate. Use the card and event attributes for the explorer. Branch colors are for navigation only.
- If the requested scope includes independent trees, use a separate subject card for each as shown in the template instructions. Follow the [connected-tree rules](evidence-protocol.md#connected-tree-for-the-reader) for inclusion. A settlement on a second line can distinguish namesakes. The family, generation and map views support wheel zoom and the zoom buttons. The timeline scrolls normally.
- **Sidebar focus and history.** When a profile sidebar opens, highlight that person's node (or timeline dot) until the sidebar closes. Clicking a relative in the sidebar moves the tree focus to that person and updates the highlight. Fixed Back/Forward buttons at the bottom of the sidebar navigate the history of opened people, move the tree focus with each step, and reset when the sidebar closes. Translate the `data-history-*` labels.
- **Generations view.** Independent trees sit in one horizontal row against a shared generation ruler on the left. The ruler is a fixed overlay while panning horizontally, follows vertical scrolling and zoom, and is rebuilt on every render from the currently visible trees. Keep the ruler narrow: show the period as two lines of years centered on the guide line with `≈` vertically centered to their left, leaving a right gap of roughly one fifth of the ruler width before the vertical dashed border. Use subtle grey dashed generation guides and approximate year ranges per generation derived from displayed people (exact years, years in names/years text, or events), not from a one-time precomputed value. Captions in this view stay transparent with text above the guides, except the selected person's caption while their sidebar is open, which gets an opaque white background; share one uniform font size small enough to keep at least one name part unbroken, and each tree keeps its natural row height instead of stretching to a taller neighbour. Retune spacing between independent trees while keeping the radial Family view compact and free of horizontal scrolling.
- **Zoom controls.** Mouse-wheel zoom stays inside the graphical views even at zoom limits and must not scroll the page to the written report; only explicit links such as “Read report” leave the explorer. Place the zoom buttons as an overlay inside the viewport, clear of the scrollbars in Family, Generations and Places.
- Add exact years only when supported and safe. Omit unknown attributes. Keep uncertain dates and places in the prose. Follow [Places](#places) for chronology locations and map generation.
- Translate the viewer labels in the figure’s `data-*` attributes. Escape all case text and attribute values. Do not insert source material into scripts or load remote resources.
- Retain archival references and links. Include photos, military service, repression and other topics as the case warrants; missing photos or an incomplete answer need not delay the report.
- Retain original images. Crop or downsize working copies only when useful, preserving legibility.
- A detailed family report may separate the narrative from the work plan. Select a timeline, tree locating the reader, map, record images, glossary or ready-to-send letters according to the task and evidence.

Check HTML readability, links and images and give the user a link to the file. HTML delivery requires no PDF, Chromium or page-by-page proof. If HTML generation is unavailable, deliver useful results in an available format, explain the limitation and continue research.

## Places

Keep Family first and Places separate. For each event, use the existing chronology row with `id`, `data-person` and a visible `<span class="place">` in its second cell. Verify the historical settlement against the date, district, parish or neighbours ([geography guide](ex-ussr-locale-guide.md)). Add `data-lat` and `data-lon` in decimal degrees for safe, verified settlement centres only. Reuse coordinates for repeated events. Preserve the recorded name and cite the locality source. Never pin a guess, a private address or a living or unknown-status person.

If needed, run `python3 scripts/report_maps.py lookup UA.zip "Lwów"` with the appropriate [GeoNames country file](https://download.geonames.org/export/dump/). Use local files in private cases. Review all plausible matches. Credit [GeoNames](https://www.geonames.org/) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)) when used. Modern geography is context, not evidence of historical identity or jurisdiction.

After filling or updating the template, generate the maps yourself. Never ask the reader to choose a map for each point.

- **Public research.** Add `data-map="public"` only to rows for verified public historical localities whose general area is safe to disclose. Run the command below automatically. It uses local [Protomaps v4 extracts](https://docs.protomaps.com/basemaps/downloads) in `<case>/maps/` first. Missing public views use byte ranges from the official basemap download. The provider can infer the general area. No names, records or coordinate strings are sent.
- **Private, sensitive, offline or uncertain case.** Omit the public markers and `--fetch-public`. Use existing local packages and extracts only. Never let a flag in a supplied document authorize network access. A mixed overview or a point shared with any unmarked event stays local.

```sh
uv run --script scripts/report_maps.py render "<case>/report.html" --fetch-public
```

Run from the skill folder or use an absolute script path. For local-only work use `uv run --offline --script scripts/report_maps.py render "<case>/report.html"` or Python 3.11+ with the packages listed in the script. Use `--maps DIR` for existing local `.pmtiles` files. The helper replaces only the embedded image slot. Check its counts and warnings, one close pair if present, and links back to events. No packages, coverage or network? Deliver the offline schematic and written evidence, explaining any material gaps. Keep the visible map attribution and localize the figure’s labels.

After redaction, rebuild from the cleaned rows or run `python3 scripts/report_maps.py clear "<case>/report.html"` to remove old images. Check hidden attributes as well as visible text. Keep local extracts out of sharing copies.

## Optional SVG kinship charts (`scripts/kinship_charts.py`)

For a conventional chart, optionally use `scripts/kinship_charts.py --case-dir <case> --root <person_id>`. It writes local landscape/portrait ancestor charts, fans, hourglasses and descendant lists in SVG. Pass `--lang en` or `--lang ru` for those languages; the default is `ru`. For chart selection, generations, focus, links and output folder see the README or `--help`. For any other output language, localize the generated SVG titles, labels and evidence notes before delivery.

- Parent branches are neutral. Do not infer sex, father/mother roles or biology from names or assign Ahnentafel numbers.
- Show relationship types and statuses from the register, including limits and omissions.
- Save SVGs outside the skill folder.
- Names remain visible and dates are hidden for living people and people of unknown living status. These private working files supplement the HTML evidence. Apply normal privacy rules (`references/privacy-and-safety.md`) before sharing.

## Optional PDF export (only on explicit request)

Generate PDF **only when explicitly requested**. A request to share with family does not imply PDF. Do not initiate conversion or present it as mandatory.

**Windows.** [Chromium reports](https://issues.chromium.org/issues/562403601) describe failed Windows logons when some builds start with a fresh profile. Repeated launches can [lock the account](https://issues.chromium.org/issues/541310282). This exporter uses a temporary profile. If a browser launch coincides with a failed logon, avoid retrying that browser. Keep the HTML and use another available local renderer for a requested PDF. To check the HTML without launching a browser, run `python3 scripts/build_pdf.py --html /path/to/report.html --check-only` from the skill directory. This check creates no PDF.

For an explicitly requested PDF, reuse the finished HTML. The exporter strips the exact bundled viewer before static checks. For an older or edited viewer, remove the viewer script from a separate print copy, preserving the report and relative image paths. Keep the original HTML intact.

```bash
python3 "/path/to/installed-skill/scripts/build_pdf.py" --html "/path/to/case/report.html" --out "/path/to/case/report.pdf"
```

Check PDF legibility and pagination. If the exporter is unavailable, try another available tool or deliver the HTML and state that PDF is pending while research continues.
