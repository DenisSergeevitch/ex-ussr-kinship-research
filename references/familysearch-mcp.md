# FamilySearch MCP research tools

Read when FamilySearch MCP is connected or the user requests setup. Use a suitable connection within the task and its permissions without a separate opt-in mode. Otherwise continue in the browser and with available materials.

## 1. Connection and destination

Discover actual tools and read the schemas for relevant operations. Use authorization diagnostics, if available, to check account, environment and rights. A missing tool named `auth_status`, for example, does not block supported operations.

Honor the user’s selected tree and output destination. A connection does not authorize moving a local GEDCOM or other result to FamilySearch. Uncertainty about the account or target tree blocks only the affected write. Verify the environment: Beta success does not establish a production change.

## 2. Search and reading

Structured searches, profile reads and archive image views have different capabilities. Check supported filters and pagination before passing DGS, dates or parents. When a filter or view is unavailable, choose a browser route in `familysearch-indexes.md` and `field-lessons.md`.

Empty or truncated responses cannot establish absence. Assess coverage and loading under `search-result-validation.md`. An inaccessible view leaves the document’s existence open. Continue other routes.

On 4–5 December 2026 the author of [#438](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/438) reported out-of-film records, repeated pages and a catalog count inconsistent with a narrow query. These observations lack independent reproduction and establish neither internal parameter semantics nor a permanent result limit. Check effective filters, film and result IDs under `search-result-validation.md`. If another slice helps, try filters supported by the current interface or variants returned in results, then verify they took effect. An unverified count cannot establish completeness. For a locality, start with the structured place route in `field-lessons.md` §1. Use keywords as a fallback for useful title, spelling or historical-name variants and inspect matching cards. The author of [#453](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/issues/453) reported on 6 December 2026 that adding words removed relevant cards while keyword counts stayed unchanged. This was a tool observation for one locality. [FamilySearch Catalog help](https://articles.familysearch.org/hc/en-us/articles/40890974066971-How-do-I-search-the-FamilySearch-Catalog-for-records).

The same contributor reported a 429 while using the tool and browser together. This does not establish a safe request frequency or a shared limit for all clients. On an actual limit, save existing results and coordinate retries under `browser-and-captcha.md` §7. Continue other permitted sources and analysis.

Save stable FamilySearch IDs/ARKs, query, retrieval time, original fields, links and actual coverage in the existing case. A record returned as GedcomX JSON can be saved as is and analyzed with `familysearch.py gedcomx-import` (`familysearch-indexes.md`). Treat trees and hints as starting materials. Evaluate claims, identity, each relationship edge and dependence of copies under `evidence-protocol.md`. Read the underlying document before drawing conclusions from a source description or Memory.

## 3. Authorized changes

Perform routine changes covered by the task and existing permission without asking at each step. Read the target first and verify people, facts and relationships. Use the actual operation schema and preserve reasons and sources. Never silently replace another person’s information or infer a second parent from marriage alone.

If the interface cannot adequately represent a hypothesis or express the intended scope (e.g. a separate private tree), save it in the case and queue only the transfer. A generic write tool does not prove support for that tree. Never substitute another scope or invent life status, permissions or missing facts to complete a write.

After writing, reread the result and map remote to local IDs. After a timeout, interruption or ambiguous reply, check whether the write took effect before repeating a non-idempotent operation. A success code alone does not establish the correctness of data or conclusions.

For apparent loss of Memories or links, compare the current set with the case work log. Look for detachments followed by reattachment of the same object to the same profile. The author of [#206](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/206) observed such pairs on 10 November 2026 with no change in linked objects. Replacement of the whole list is one possible explanation. Distinguish a missing object from a missing link. Repair a verified gap within the task, accounting for visibility and permission to transfer files.

Before an authorized merge inspect both records, identity, relationships and the surviving record in the available preview. Save prior IDs, relationships and reasons in the case. Evidence against one candidate parent leaves another untested. Preserve conflicts and defer merging if the tool forces an unsupported choice or loss of a relationship. A separate correction needs case evidence and user authorization.

Family group trees allow members to see living people and merge duplicates within one tree. Check visibility, support for the operation in the selected tree and actual life status. Record a refused merge. Change status only when established and authorized. [Family group trees help](https://www.familysearch.org/en/help/helpcenter/family-group-trees-learning-center).

After an authorized merge, reread the survivor, verify the old ID’s actual state and update the case mapping. Undo availability depends on later profile edits. Restoring a deleted record may require separate reconciliation. [Undoing a merge](https://www.familysearch.org/en/help/helpcenter/article/how-do-i-undo-a-merge-in-family-tree).

Reconcile revised conclusions with information already entered. Absence from a new export does not authorize automatic deletion of people or relationships. Follow privacy and coordination rules and preserve contradictions.

## 4. Access, privacy and setup

The user signs in through the connection’s supported flow. Never extract cookies or tokens or bypass safeguards. For login and actual restrictions see `browser-and-captcha.md`. A connected server remains subject to source terms, limits and image-specific access.

Apply `privacy-and-safety.md` to living people, private files and publication, respecting existing consent. Verify the visibility of the selected operation separately from citation. Neither Memories nor public-tree records are private by default. Permission to edit facts or relationships does not automatically include file transfer.

Set up the user’s chosen client and server on request using their documentation. Preserve existing settings and limit access to the task. MCP does not require a particular third-party implementation or a browser switch. Do not propose browser-session extraction or client disguise to connect or overcome refusal.

Distinguish verified changes, proposals and blocked actions in the report. `audit_evidence.py` checks local registers. Verify the remote change list by reading target records.
