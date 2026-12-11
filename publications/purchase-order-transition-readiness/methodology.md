# AP-PUB-001 — Methodology, decision rules and known limits

Companion methodology v0.4. The evaluator, fixtures and 22 tests are unchanged from v0.3. The exercise is a static CSV and a small verification script, not an operational system. All identifiers, evidence and amounts are synthetic.

## 1. Decision conditions

| ID | Condition | Result if not met |
|---|---|---|
| C01 | Expected unique source ID inventory and common source cutoff; fixed schema | Stop entire batch |
| C02 | Canonical nonnegative USD amounts with two decimal places; authorized less relief equals reported open amount at order level | Stop entire batch |
| C03 | Prepared source monetary totals agree with separate expectation file | Stop entire batch |
| C04 | Flags are YES, NO, or UNKNOWN and versions are positive integer strings | Stop entire batch for malformed values |
| C05 | Nonblank supplier ID, owner, reviewer and evidence reference; reviewer label distinct from owner (normalized comparison) | Hold affected order |
| C06 | Receipts and invoice exceptions cleared; scope confirmed | Hold affected order for NO or UNKNOWN |
| C07 | Reviewed version equals record version | Hold affected order |
| C08 | Migration intent, verified mapping and positive open amount under this example's narrow policy | Hold affected order if conditions not met |
| C09 | Closure intent, verified completion and zero open amount | Hold affected order if conditions not met |
| C10 | All accepted records assigned to exactly one disposition; counts and remaining monetary amounts reconcile | Stop entire batch on failure |

Rules C05–C09 produce candidate dispositions only. Neither migration nor closure is authorized. The positive-balance migration rule is a deliberately conservative illustrative policy, not universal: legitimate zero-balance orders may require migration or archival under actual policies. Receipts/invoices_clear flags mean no unresolved blocking discrepancy, not that every receipt or invoice is complete. Pending ordinary activity can be permitted by approved migration policy. Unknown intent is held. Missing/invalid amounts are never treated as zero. C01–C04 and C10 are batch-integrity checks; C05–C09 are order-review checks.

## 2. Data dictionary

- `order_id`, `cutoff`: unique order identifier and shared synthetic extract date.
- `supplier_id`, `owner`, `reviewer`, `evidence_ref`: fictional references only; existence of real entities, source documents, permissions or identity is not verified.
- `intent`: proposed source disposition (MIGRATE/CLOSE); other values require clarification.
- `authorized_usd`, `relief_usd`, `source_open_usd`: exact USD amounts, simplified single-order balance; relief is a supplied recorded amount, not calculated from receipt or invoice events; no changes, cancellations, amendments, taxes, accruals or line-level details modeled.
- `receipts_clear`, `invoices_clear`, `scope_confirmed`, `mapping_verified`, `completion_verified`: declared synthetic status flags; mapping is irrelevant to closure, completion flag is not required for migration.
- `record_version`, `reviewed_version`: simulated version labels; equality does not prove approval authenticity or that a material change was captured.

## 3. Reproduction

With Python 3 and standard library, in this directory run `python verify_exercise.py`. It reads the CSV and hand-specified JSON expectations, runs 22 tests against copies of the fixture in memory, then prints baseline results and totals. It does not write source records or contact external systems. `verification_results.txt` records the actual author-side run on December 11, 2026. The separate expected controls file was authored within the same exercise, not by an independent source owner. The script is a bounded teaching aid; arbitrary inputs and malformed expectation files are outside its validation contract.

## 4. Evidence mapping

| Check | Tests |
|---|---|
| Baseline disposition and amounts | 01 |
| Zero-dollar dispute and recovery | 02, 17 |
| Supplier mapping and stale review | 03, 04 |
| Unknown flags, role distinction, missing evidence and owner | 05, 06, 07, 18 |
| Missing amount, inconsistent arithmetic, incorrect control total | 08, 09, 13 |
| Duplicate or omitted identity and cutoff | 10, 11, 12 |
| Closure eligibility and invalid flag | 14, 15, 16 |
| Scope NO/UNKNOWN and recovery to YES | 19 |
| Zero-balance migration (illustrative exclusion) | 20 |
| Unknown disposition intent | 21 |
| Known limit: offsetting per-order changes accepted by evaluator | 22 (documents limitation, not a detection control) |

Test inputs modifying review flags or versions simulate a declared resolution, not actual evidence or authorization. The suite and implementation were created together with ChatGPT assistance. Claude reported executing all 18 v0.2 tests without edits, with identical baseline JSON, and identified three undetected rule removals. The revised 22 tests were executed on the development side; the three targeted mutation probes now fail for the intended tests when their rules are removed. Claude subsequently reported executing all 22 v0.3 tests without edits, reproducing the baseline and independently preparing the three targeted rule removals. The review also reported that removing the receiving-issue, missing-supplier-ID or missing-reviewer checks survives the suite. These rules are present but lack targeted regression evidence. This is not a full mutation analysis or professional assurance. Test counts are not independently validated business requirements. Tests 10 and 11 exercise distinct duplicate and omission inputs but intentionally share the inventory rejection diagnostic.

## 5. Additional limitations

The sample uses invented source controls, declared evidence flags and simulated reviewer labels. It does not establish completeness or accuracy of real records, authentication, authorization, destination compatibility or migration success. Offsetting per-order errors may pass aggregate controls; test 22 documents this limitation. No actual financial or procurement outcome is claimed.
