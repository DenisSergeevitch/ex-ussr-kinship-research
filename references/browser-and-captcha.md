# Browsers, dynamic sites and CAPTCHA

Read when using an in-app browser, downloading materials or encountering restrictions, CAPTCHA, sign-in or limits.

## 1. Identify capabilities

Choose available search, page viewing, APIs, HTTP requests and local tools for the task. Missing browser capabilities leave other sources and existing materials available. Report only actions the tool performed.

## 2. Normal viewing workflow

1. Open the source page.
2. Check owner, title, date and stable identifier.
3. Follow a snippet or index to its underlying source.
4. Record query and URL.
5. Save the minimum necessary excerpt and provenance.
6. Observe delays, limits and site rules. Avoid bulk collection.

### Loading frames and indexes

After navigation match the selected frame number to the actual image or cards. If stale contents or an empty panel persist, wait for refresh using available viewing tools and check the relevant area again. After zooming, verify that the necessary image regions have loaded and are legible.

For an apparently temporary failure, reopen the frame if permitted. For CAPTCHA, blocking or `429`, follow §§5 and 7. Log persistent failure and resumption point under §8, then continue elsewhere. Leave unloaded cards or image areas unchecked. For index result completeness see `search-result-validation.md`.

## 3. Documents and scans

For a possibly incomplete PDF transfer check tool messages, expected size of the same copy in a comparable representation, and whether a PDF tool opens the relevant pages. HTTP status, signature and hash document the response and received bytes. Check file completeness and page legibility separately. If reading fails, report the observed failure without inferring an unverified cause. PDF and print pagination may differ.

Record transfer status, contents received and pages actually read. For another permitted copy verify provenance and give its actual URL. Use readable fragments with stated boundaries. Limit negative findings to pages read under §8.

- Inspect relevant scanned PDF pages visually.
- Use OCR as an aid only.
- Save permitted evidence copies and extracts to the case with SHA-256. Routine individual files need no additional consent.
- If copying is unavailable or prohibited, continue viewing and record URL, frame/page and archival reference.
- If a source such as Wikimedia Commons offers one large PDF and page viewing is slow, download the file when permitted and extract embedded images, preserving original encoding where supported, e.g. Poppler `pdfimages -j` for JPEG or `pdfimages -all`. On 29–30 October 2026 a contributor reported that 0.2–0.7 GB Commons PDFs downloaded in minutes and yielded original JPEGs around 530 ppi, while per-page API rendering took 4–60 seconds at 960–1280 px wide and continuous viewing received `429`. Use thumbnails to locate covers/contents and full resolution for hard-to-read text. Link images to original PDF and SHA-256 and preserve page-to-image mapping with e.g. `pdfimages -list` or page numbers in filenames (`pdfimages -p`). On `429` follow §7.
- [#534](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/534) reports that Commons offered page previews when a PDF download was rate-limited. Respect any requested delay. If the service explicitly offers previews under the limit, use those links as directed. Otherwise wait for normal access. Open only the needed pages, one at a time. Check that the response decodes as the intended image. Record the preview as a derivative with its page, width and original file URL. Seek the original when detail or an exact copy matters.
- Local cropping, enlargement, OCR and translation are part of research. For external transfer of private material see `privacy-and-safety.md` §4.

## 4. Authorization

Use an available, lawful user session within the assigned task. Never:

- Guess or brute-force passwords.
- Use another person’s cookies or tokens.
- Fabricate an identity for access.
- Bypass an invitation or closed group.
- Accept legally binding terms for the user without explicit authorization.
- Extract data beyond the family-history purpose.

## 5. Handling CAPTCHA

Inspect the actual page response. Previous CAPTCHAs on a site do not justify handing normal search back to the user.

1. For an actual CAPTCHA allow **at most one attempt** through ordinary visible controls in the agent’s in-app browser, only if permitted by the source, tools, environment and user restrictions. If prohibited or unavailable, mark the route `blocked` and follow steps 3–4. Record any attempt in the log’s `captcha_attempts`. If authorized access succeeds, continue in that session.
2. On failure, a repeated CAPTCHA or lack of a suitable method, hand the step to the user. Refreshing or switching tabs never starts a new attempt cycle. Leave telephone, identity document, biometrics and payment steps directly to the user.
3. Open or show the exact blocked tab in the in-app browser where supported. Preserve page and query and avoid duplicate tabs. Without a browser or user-accessible tab, give the URL and state the actual limitation. Claim a tab was opened only if it was.
4. Give the user the resumption point once under §8, mark the route `blocked` and continue with other sources and materials without waiting. After the user completes the check, return in the available lawful session.
5. Never use external solving services/programs, extract or substitute tokens, spoof fingerprints/User-Agent, rotate proxies, use another’s session or evade rate limits. The ordinary-interface attempt grants no permission to bypass verification or other restrictions.

Group several blocked routes on one domain in the existing plan if useful. On returning to an authorized session, reuse a suitable open tab and verify each response separately. For a new restriction follow step 2 and §7.

## 5a. Account sign-in

Reuse an available lawful session within scope. When a source such as FamilySearch actually requires login, open or show its sign-in page or relevant tab with the prompt in the agent’s browser if supported. Show the appropriate tabs for separate blocked sources and reuse existing ones. Otherwise give the exact URL and limitation without claiming a tab opened.

Explain once where and why login is needed. The user signs in personally. Never enter passwords, create accounts or extract tokens for use outside the browser. Mark only this route `blocked` and continue other sources and analysis. Resume in the session after login.

A user-connected MCP manages authorization through its supported connector. Never independently extract, copy or transfer cookies or tokens or include secrets in queries, registers or reports. For FamilySearch MCP verify environment and account under `familysearch-mcp.md`.

Use an available supported tool for targeted FamilySearch searches. View documents in a lawful session with access to the specific image. Analyze permitted minimal fragments with local `browser-import` without transferring the session (`familysearch-indexes.md`). Successful login or an MCP response proves neither access to a frame nor absence of its index. Preserve ambiguity.

## 5b. Browser techniques

For deep-zoom viewers and transient failures see `field-lessons.md` §7.

Near send, pay or confirm controls select a field by its current element or ref if supported. For coordinate controls refresh the snapshot after scrolling or loading and verify target and focus before typing. On 30 October 2026 the author of [#128](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/128) reported such a click opening a messaging window. After an accidental opening check available action history and window state, close it and report what actually happened. Claim nothing was sent only when verified. Follow `correspondence.md` within existing permission.

For clicking, typing or selecting, check the current page and accessible target. Stop before acting on hidden, disabled or covered targets, including hidden ancestors despite a bounding rectangle. If a tool returns `false` without stopping the following command, separate the check and action. Continue through a supported accessible control, e.g. the visible associated label of a styled checkbox when permitted.

When reporting a verified refusal before action, state observed target state and evidence that no click/input occurred. A missing element, a different page or a successful click on a visible target does not verify how the inaccessible target behaved.

## 5c. Digitized files and viewing terms

A “digitized” label or ЭФП (electronic use collection) establishes neither free nor paid remote access. Check images, viewing mode and current institutional terms for the specific file. Until access exists, retain its reference and continue open catalogs, permitted library copies and other sources.

If viewing requires registration or a subscription purchase, prepare the list of needed files and leave that step to the user under §§4–5a. Use an existing lawful session within scope. Check which inquiry services the archive supports (`source-strategy.md` §11). Restrictions at one archive do not generalize to others.

Some archive portals offer a notice when a file is digitized. Mention it when a relevant file is unavailable. The subscription uses the user's account and contact details, so subscribe only if the user asks, in the user's own session (§§4–5a). Record the file reference and the date in the working plan as awaiting digitization. The site may not confirm the request. Check the subscription in the account if possible.

For time-limited paid access, prepare files and book sections before activation and check when time starts and payment is credited. Size the session to task and agreed terms without a mandatory separate schedule.

## 5d. Assigned searching in the user’s browser

Use allowed tools in the user’s lawful session to perform ordinary site searches and read relevant catalogs, cards and accessible images. Hand off only for an actual obstacle and reuse existing authorization. For scope and permitted copies see §3, and for session, sign-in and paid access see §§4–5c.

`robots.txt` describes crawler rules rather than access rights ([RFC 9309](https://www.rfc-editor.org/rfc/rfc9309.html) §1). Its presence alone does not turn targeted reading into bulk collection. The user’s browser, session, work pace and consent do not override applicable source or environment rules.

If applicable rules prohibit a step or tools/permission review reject it, explain the concrete restriction. Do not circumvent it by switching clients, disguising access or seeking repeated consent. Leave that route pending and continue available checks under §§5–8. Follow existing CAPTCHA and login procedures. A supplied browser grants no permission beyond the task or to transfer private materials.

## 6. Geographic restrictions

Do not use VPNs or proxies to bypass restrictions. Look for:

- An official alternative domain.
- An open catalog of the same archive.
- A library copy.
- A permitted web archive.
- An official inquiry route.

**Web archives.** For a previously public page/file, search the [Wayback Machine](https://help.archive.org/help/using-the-wayback-machine/) by known original URL. Verify the snapshot corresponds to the desired item. Save original URL, snapshot URL and capture date. Date the version used and verify current terms, coverage and references with the custodian. Apply ordinary access and privacy rules when selecting and saving snapshots.

For suspected routing issues account for existing VPNs or tunnels. Browser and command-line clients may use different connections. Available local settings can clarify the route to a specific site. Do not automatically change settings or unnecessarily contact an external geolocation service. With split routing another site’s displayed address does not establish the archive route. Record a blocking cause only if verified. Failure or timeout alone cannot establish geoblocking.

A remote AI search does not show which network opened a source. Its link, paraphrase or no-result message describes tool output. Establish access or coverage only from the source actually opened. Evaluate a paraphrase under `evidence-protocol.md`. A tool name does not create an independence group. For restrictions use permitted alternatives above. [Proposal #392](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/392).

The author of [PR #79](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/79) reported that portals responded directly for an in-country user but timed out through that user’s VPN. This is an observation about one setup. If access from the user’s actual location is permitted, explain how to restore an ordinary direct connection for that site in their existing client. The user changes the settings. Never falsify location or bypass access terms. If direct routing is unavailable, continue the permitted alternatives.

**Failure stage.** Where useful distinguish confirmed DNS failure, TCP timeout before TLS, certificate validation error and HTTP response/block page. Generic “timeout” does not locate the stage. Use available client diagnostics without requiring a network investigation. An additional trusted certificate can address a specific trust-chain error if provenance, validity and client use are verified. It cannot fix DNS, unreachable TCP, a hostname mismatch, expiry or HTTP refusal. For the existing GWAR client see `ww1-search.md`, technical details. Keep TLS verification and system trust intact. For a confirmed TCP timeout record known time, client and stage under §8, leave unknown causes open, pursue alternatives and retry on new grounds. Observations in [#362](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/362) on 28 November 2026 concerned one environment and establish neither current portal availability nor geoblocking. Changing networks, proxies or VPNs to bypass real restrictions is prohibited. Returning to a permitted direct connection from an existing VPN is described above.

### Memorial snapshots

For the former USSR repression index on `lists.memo.ru`, a surname can lead to a public record even without a known item URL. On 26 December 2026 the [contributor](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/596) followed links from the [alphabet](https://web.archive.org/web/20250101155822/https://lists.memo.ru/) through [letter А](https://web.archive.org/web/20250104012308/https://lists.memo.ru/index1.htm) and its [first surname range](https://web.archive.org/web/20250104012616/https://lists.memo.ru/l1.htm). Continue to the spelling and its entries where available. Captures can be missing. Keep sensitive details in the private case.

- If a frame stays blank, follow the printed link's `href` separately. Resolve relative paths against the original page URL and look up that page in Wayback. Follow the actual links for each spelling, without guessing file numbers.
- A surname link with a fragment (for example, `page.htm#entry`) points into a shared page. Look up the page without the fragment, then restore the anchor and verify the heading and all entries for that spelling. Record the original URL, final replay URL including the anchor, actual capture date after redirects and the entry’s «Источник». The index and record may have different capture dates.
- A replay of the `base.memo.ru` search form does not establish that its POST search works. Log a missing capture or failed search as a coverage gap. Group copies derived from the same memory-book entry together, including matching Open List entries.

## 7. Rate limits and blocking

For sequential name queries against one source inspect the actual response before sending the next, including HTTP 200 challenge/block placeholders. Leave unsent queries in the plan when a barrier appears. If the tool cannot stop within a batch, issue one query at a time. Log attempts and restrictions under §8. For CAPTCHA follow §5.

On `429`, temporary blocking or repeated CAPTCHA:

1. Stop repeat requests.
2. Save failure and resumption point under §8. Hand a repeated CAPTCHA to the user under §5 without another agent attempt.
3. Once normal access returns, resume targeted searches at lower volume.
4. Use an alternative official source.
5. Never distribute requests across IPs or accounts.

On 1 November 2026 the author of [#150](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/150) reported Saratov ЕАИС replacing frames with a block image without an HTTP error. Inspect actual files, exclude placeholders from document registration and stop as above. One observation cannot establish a universal safe interval. Resume targeted viewing at a volume and pace consistent with source rules after normal access returns.

On 12–13 November 2026 the author of [#247](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/247) reported the ОГАЧО viewer showing an error instead of a folio and possible cached placeholders on reopening. Appearance alone establishes neither cause nor restored access. Keep the frame unviewed and return through normal means when conditions change under §8.

On 3–4 November 2026 the author of [#160](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/160) reported FamilySearch index HTTP 403 with `errorCode 15` despite accessible images. On 9 November 2026 the author of [#236](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/236) reported failed image loads with accessible metadata. Causes were not established. Log only the affected route under §8, stop retrying it and continue available checks and saved materials. Return after restored access or changed conditions.

On 13 November 2026 the author of [#279](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/279) reported errors on previously accessible FamilySearch frames without a login prompt. A related request returned `401`. Under [RFC 9110 §15.5.2](https://www.rfc-editor.org/rfc/rfc9110.html#name-401-unauthorized) that status means the request lacked valid credentials for that resource. It does not establish browser sign-in state.

Save the ordinary viewer URL without session parameters and the frame number under §8. Where useful, check login state through the normal interface without reloading images or saving account contents. Hand off explicit sign-in requests under §5a. With active or unclear sign-in, leave the frame unviewed and log the actual failure without guessing its cause. Continue available checks.

A restriction in a user account can affect the entire account. For DNA services see the DNA section of `evidence-protocol.md`.

Plausible-looking irrelevant results alone do not prove a protective response. For Geneteka/Arolsen observations and validation see `search-result-validation.md` on what a result set answers. Handle confirmed access limits as above and leave unconfirmed causes open.

## 8. Failed access and negative evidence

Inaccessibility, CAPTCHA, catalog errors or absence of full-text search do not establish absence of the record. One past error does not establish permanent unavailability. Keep the history in the existing search log (exact query, time, method, symptom and actual result). If only the user can check significant material, give them the locator and specific action.

### Handing off a blocked link

Use the [working plan](../assets/research-state.template.md#blocked-or-paused-routes) or an existing equivalent. Keep one current line per stable link and target, preserving frame numbers and meaningful parameters but removing session data. Link search IDs. Count one deliberate pass per target, including the first. An actual retry after a coordinated pause adds one to the same count. Redirects, automatic requests and reviewing the plan do not count. Use a documented minimum (≥2) or ? for incomplete history. A dash means no value recorded.

For scheduled checks, record **Last check** and **Not before** (earliest retry) as ISO 8601 timestamps with offset or Z. Preserve the precision of older entries. Never infer that a wait expired from an incomplete timestamp. **Handling** gives the queue state and reason, e.g. eligible (timeout), held (sign-in), held (unknown), or done. Only eligible items with a due time and a valid retry reason can run. In **Context** record the owner, what was read and what remains blocked. Claim an item under the shared write procedure before opening it. Mark it held while in progress, release it on completion, and verify an interrupted owner's status before reassignment.

- Record success, partial access, failure or unknown against the specific goal. Record only the user's actual instructions or advice in the user column. Keep observations and the researcher's assessment separate. Put any needed action by the user in the action field and identify who should act. Give the cause when established, otherwise mark it unknown and name a useful next check.
- For an agreed background review, assign one researcher and let others continue. Reconcile concurrent edits, current ownership, user instructions and shared pauses before acting and when saving ([coordination](research-coordination.md)). Keep review cadence separate from retry timing. An hourly review may make zero requests. Only promise scheduling when it is actually configured.
- Select only eligible targets with a reason to retry. Honor service waits (§7). Space out transient failures. Pause repeated unchanged failures until conditions change. For a stale link try the custodian's catalog. For a viewer failure check the ordinary interface or a saved copy. For sign-in, paid access or CAPTCHA follow §§5–5c. Keep completed items and user holds out of automatic retries.
- When access returns, read the requested material and save permitted copies or extracts with provenance (§3). Record exactly what was read and what remains blocked. A working catalog card alone leaves the images unchecked.

Attribute a warning to the service and target where it appeared. Distinguish an explicit request to disable a VPN from a user report that a VPN is needed. A timeout or HTTP 403 alone establishes neither a rate limit nor a VPN requirement. Keep network settings unchanged and follow §6.

The author of [#226](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/226) reported on 10–11 November 2026 that other pages in a paid Kursk ЕАИС session stopped responding during a long search. Cause unknown. Avoid similar queries and extra testing tabs. Save unfinished query and resumption point, then continue available work. After recovery, use a direct card or targeted search if its reference is known. When relevant notify the user of expiring access and unfinished scope.

Distinguish in the report:

- `not found in searched scope`
- `source unavailable`
- `search incomplete`
- `record set not preserved/unknown`

## 9. Working tabs

Reuse suitable tabs. After a check or batch close agent-created tabs with no remaining useful state, including duplicates, finished sources and empty error pages. First save relevant URLs, references/IDs, frames, results and resumption point in the existing log or plan. For evidence copies see §3.

- **Shared browser.** Agree who controls each tab. Where supported, explicitly select its current ID. Reuse an appropriate tab and create a separate one when independent navigation needs isolation. Before reading, saving or typing match current URL and contents to the intended document, frame or recipient. Serialize conflicting actions if the tool controls only a shared active tab or uses common window focus. After group recreation or lost control, reestablish the available working tab and actual page. For other coordination see “Multiple researchers and a shared archive” in `research-coordination.md`.
- Preserve user tabs, unsaved forms and current CAPTCHA/login pages. Leave others’ or shared tabs open unless coordinated. If ownership is unknown, leave open. Never clear cookies/sessions or close the whole browser to free memory.
- Before finishing check remaining task tabs against those opened during work. After saving necessary links/results close only your unneeded tabs and skip already closed ones. Do the same at an early stop if control remains.
- Verify closure with an available tool. Briefly identify remaining tabs requiring user action or failed closures at handoff. If control is lost, report closure as unconfirmed. Repeat cleanup only with new grounds.
