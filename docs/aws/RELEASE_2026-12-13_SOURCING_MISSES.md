# Sourcing false-negative release — December 13, 2026

Application commit `de5054001891` is pushed to `origin/main`. See the
[implementation notes](../sourcing_miss_fixes_2026-12-13.md) and
[audit](../sourcing_opportunities_miss_audit_2026-12-13.md).

## Deployment

Images were built from a clean detached checkout at that commit under
`tmp/sourcing-release-20261213`. Unrelated local profitability/VIP Outlet work
was excluded from the scheduler context and left untouched.

- Web task **257**, build `de5054001891`, digest
  `sha256:9d8d33c789c28653cd826a5fc6e6a21a8e627d9cf636aebc8b1cd45b4307c8df`.
  AWS confirmed COMPLETED/steady at 10:31 AM Pacific: desired/running 1/1,
  pending 0. The container build passed TypeScript and page generation.
- Scheduler task **201**, digest
  `sha256:6b78f98380aafdbc741548f4f3ce8d0e84942784253ee20c4e5322f7e1a53e0d`.
  Registered from sourcing base revision 199. Only `mbop-sourcing-catalog` was
  updated; its command, enabled state, timing, timezone, roles and networking
  were preserved. It runs `python run_all_syncs.py --group sourcing-catalog`
  at 00:10 Pacific. Schedule target was verified afterward.
- Both temporary Docker credential files were confirmed removed.
- No migration, quota-policy change or feedback/history reset was applied.
- Authenticated browser verification remains outstanding: the computer-use
  helper failed to start with `The system cannot find the file specified.
  (os error 2)`. ECS checks do not establish production UI behavior.

Rollback: web task 256/build `35e1c78ed876`; sourcing schedule task 199/image
`f4e96aa47a7c`. Leave unrelated schedules alone during rollback.

## Recovery preflight and authorization

The documented capacity gate passed: database up, approximately 1.46–1.56 GiB
available RAM, 45% swap free, 9.77 GiB disk free, and a successful tiny read.
The recovery is limited to the three operator-supplied ASIN/listing pairs.

Browse remaining is 242 against a 250-call operational reserve. Normal admission
paused with `protected_operational_capacity` before any run, seed, candidate or
opportunity writes. Receipt: `tmp/sourcing-recovery-20261213-normal/receipt.json`.
The catalog lease was released. One quota-Analytics refresh used its normal
resource budget; no listing reads were made by this recovery attempt.

The operator subsequently approved protected quota for December 13. That
authorization is limited to today's recovery; the saved quota policy and
scheduled-job priorities were not changed. The ordinary reset is December 14
at midnight Pacific; the existing 00:10 job uses the corrected sourcing image.

## Completed targeted recovery

At 4:54 PM Pacific, the helper completed run
`04240649-3c8e-46e6-84e9-0410334742c0`, batch
`9dfaf8b2-b0ff-4e31-8133-467787fa0775`. It used **3 Browse reads and 1 quota
Analytics refresh**, with no Trading calls. All three exact listing reads
succeeded. Receipt: `tmp/sourcing-recovery-20261213-approved/receipt.json`.

Initial normal scoring admitted all three. Existing one-open-ASIN cleanup kept
Harry Potter listing `257741464924` (Best Offer, item-price cap **$10.78**) and
automatically compacted alternative `840217712935` (Buy Now, estimated profit
**$8.43**, ROI **56.2%**). Both scored 100; the existing recency tie-break selected
the later-scored listing. This cleanup does not rank purchase certainty or
prefer Buy Now to Best Offer. The compacted alternative and keeper link remain
available in history. A subsequent read observed the keeper in
`purchased_pending_match`; that operator workflow was left untouched.

Gears listing `128213347323` initially reached Best Offer with an item-price cap
of $43.33. Post-write review found its disclosed **"seal is old and wore out"**
was not recognized by the condition parser. A narrow wrapping-review rule now
recognizes that wording. The exact captured listing is covered by a regression
with missing catalog identity, independent of package corroboration. **117
targeted tests passed**, including existing negation, hypothetical/other-item,
factory-vent, used/opened and cracked-case controls.

The normal `sourcing_closeout_capture` / compare-and-write workflow corrected
only Gears opportunity `7c982317-ef95-48ec-96e5-7aad9417c9f1` from `open` to
`rejected`, recommendation **Review**, due to disclosed wrapping wear. Result
was `written`; no operator protection was bypassed. Correction receipt:
`tmp/sourcing-recovery-20261213-approved/gears-condition-correction.json`.
The original recovery receipt describes outcomes at completion and is retained
unchanged. Gears is not counted as a valid recovered Buy List opportunity.

The follow-up parser correction is deployed from commit `2676799ffd2d` in
**scheduler task 202**, image digest
`sha256:593fc156fae9e304919b362ff584772490898359f4ec4be022840b9960d16938`.
Readback confirmed the existing sourcing schedule changed only its task reference
and modification time; cadence, timezone, command, roles, networking, enabled
state and Phase 3/Trading/cloud guardrails were preserved. An offline container
check of that exact image passed the worn-wrap and negation assertions. Temporary
Docker credentials were confirmed absent afterward. The wrapper reported a
cleanup error removing the now-empty configuration directory after the successful
deployment; credential-file deletion succeeded. Web remains on revision 257;
this follow-up is Python-only. Rollback for this follow-up is scheduler task 201.

## Additional automatic-compaction recovery

A bounded latest-pass inspection identified two at-ask-profitable listings with
proven automatic duplicate history and no current open ASIN sibling. The helper
now accepts at most ten validated explicit `--target ASIN:LISTING` pairs; defaults
remain the original three. Two offline helper tests passed, including target
validation/deduplication/cap, plan-only behavior and quota denial before writes.

At 5:02 PM Pacific, after the database gate passed again, run
`9e6fe622-5907-4309-a62c-97ab61b8388f` completed, batch
`66e917c0-d82c-401a-994a-3547a6b8436b`. Fresh reads and normal scoring recovered:

| ASIN | eBay listing | Result | Estimated economics |
| --- | --- | --- | --- |
| B072QG6SWN | 164189861018 | Open, Best Offer | Item-price cap $6.41; at ask profit $14.97 / 88.3% ROI |
| B0011E08YC | 115171357537 | Open, Buy Now | At ask profit $10.30 / 71.6% ROI |

This run used **2 Browse reads, no Analytics refresh, no Trading calls**.
Receipt: `tmp/sourcing-recovery-20261213-compaction-approved/receipt.json`.
Across both successful recovery runs, five fresh Browse reads and one Analytics
refresh were used. The normal-admission attempt before approval used one further
Analytics refresh and no listing reads. Gears' guarded correction made no
additional provider call. No marketplace writes, saved quota-policy changes,
operator-history resets, coverage checkpoint resets or extra schedules occurred.

## Bounded recovery helper

`scripts/recover-sourcing-miss-examples.py` defaults to plan-only. It verifies the
project, capacity, explicit targets and current seed context. `--apply` enables
workflow writes. It uses the catalog lease, fresh exact-listing Browse evidence,
normal matching/holds/offer-history verification, snapshots and target-ASIN-only
duplicate compaction. It permits at most ten provider reservations plus two
quota-Analytics refreshes. No marketplace writes occur; old reviews are retained.

Plan completed successfully:

```powershell
.\.venv\Scripts\python.exe scripts/recover-sourcing-miss-examples.py --output tmp/sourcing-recovery-20261213
```

Normal admission attempted and paused before workflow writes:

```powershell
.\.venv\Scripts\python.exe scripts/recover-sourcing-miss-examples.py --apply --output tmp/sourcing-recovery-20261213-normal
```

Executed after explicit protected-call approval, with a fresh receipt directory:

```powershell
.\.venv\Scripts\python.exe scripts/recover-sourcing-miss-examples.py --apply --allow-protected --output tmp/sourcing-recovery-20261213-approved
```

The helper refuses to overwrite a receipt; inspect partial results before any
repeat attempt. An offline regression verifies default planning has no provider
or workflow writes, and quota denial precedes workflow writes and releases the
lease. The helper is an operator recovery command, not a newly scheduled job.

The additional bounded recovery command was:

```powershell
.\.venv\Scripts\python.exe scripts/recover-sourcing-miss-examples.py --apply --allow-protected --target B072QG6SWN:164189861018 --target B0011E08YC:115171357537 --output tmp/sourcing-recovery-20261213-compaction-approved
```
