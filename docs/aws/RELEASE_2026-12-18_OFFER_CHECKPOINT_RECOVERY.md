# Offer-history checkpoint recovery - December 18, 2026

The post-release screenshot showed the new advisory but an older Flipmine import
still paused on buyer offer history, with no actionable Buy List rows. Deploying
the advisory policy had not rewritten persisted waits or rejected decisions.

## Cause and correction

Run `b43b9cd3-0086-4157-926f-a0d9390bccce` started before the combined deployment.
Sheet10 (`ebe0e9c0-670a-494f-ab60-b10bbf302a39`) retained 37 source rows: 32 terminal
and five pending. Four pending rows had `api_wait.resource=offer_history` with a
midnight retry. A fifth lacked required listing evidence and had its own retry.
`row_capacity_wait` still honored those obsolete history waits before reaching
the updated evaluator.

The worker now ignores only saved offer-history waits, identified by their
resource or `offer_history_pending` reason. Real Trading/Browse limits and
checkpoint deadlines retain their normal behavior. An evidence wait takes
precedence, including its retry deadline and six-attempt review requirement.
The saved rows must still pass the current listing, identity, economics, prior
offer, inventory and operator-history checks.

## Bounded decision recovery

Nine exact opportunities from December 18 retained history-only rejection
diagnostics. Each was captured and dry-run through the existing stored-evidence
scorer, then freshly recaptured and submitted through
`sourcing_closeout_write_batch`. The exact allowlist and durable request/results
are retained locally under ignored `tmp/offer-history-checkpoint-recovery/`.
This used no eBay reads or marketplace writes and did not reset quota/history.

Eight decisions were written Open across three ASINs. The ninth was protected
by the mutation RPC's exact-pair/lifecycle checks and was not overwritten.
Multiple listings for the same ASIN remain subject to normal automatic
compaction; eight reopened listings do not mean eight different products.

| ASIN | Opportunity ID | Recovery result |
| --- | --- | --- |
| B000QAVV70 | `0829f9ac-858f-4e83-9e04-3e45d3fd60c6` | Open |
| B004VQBWCY | `3814ab9d-0ef6-407e-b756-754ccbd2f521` | Open |
| B00008KTRS | `a154a1d7-8c9b-413e-b29a-5ce8f882767d` | Protected; unchanged |
| B001CM0PR8 | `89e5f2ad-8cd1-4b47-8ce5-8e44565f8d90` | Open |
| B004VQBWCY | `7dc87b71-2efd-41f3-9247-f1c88e5724a2` | Open |
| B004VQBWCY | `51649ddc-4325-4df6-9747-755c55ad2ef3` | Open |
| B004VQBWCY | `58d906fa-2da1-4ec3-8620-67bf9d712005` | Open |
| B004VQBWCY | `43dc3385-f6a2-49bd-b854-a4dff054835a` | Open |
| B004VQBWCY | `38fcd7a1-3ff2-4be7-a786-219c900cb275` | Open |

## Validation and rollout

All 52 focused Python tests passed across Flipmine imports, guarded refresh and
buyer offer history. New coverage exercises future-dated saved history waits,
unrelated capacity limits, mixed waits and the real process-tab retry path.

A diagnostic execution of the unchanged server GET handler against production
data returned HTTP 200 and eight Best Offer rows after recovery, with the history
advisory. This is a local server-handler diagnostic, not hosted browser proof.
The browser helper still fails to start with OS error 3, so authenticated browser
verification remains outstanding. No browser credentials were extracted, and no
Cognito bypass was used.

No schema change was needed. The worker patch was deployed from scheduler base
203, schedule settings were retained, and the matching web build pins its general
and receipt workers to 204. Only the saved import above was resumed through
`--resume-run-id` with a 120-second checkpoint deadline. No new Google tabs,
broad sync, quota-policy change or protected-quota override was part of recovery.

## Deployment receipt

Source commit: `8626a5c2f727`, committed and pushed from a clean checkout.

| Component | Released version |
| --- | --- |
| Web ECS task | `mbop-web-task:262` |
| Web image digest | `sha256:09bb09b65e21b63cff49eed2160a132617ee0f054d84868a4cc85c5ebff02ef8` |
| Scheduler ECS task | `mbop-scheduler-task:204` |
| Scheduler image digest | `sha256:46253dacdb19062958475bdf476fee830ec36a61dc2e4368573a050643aa31e1` |
| Web build variables | `8626a5c2f727` |
| General scheduler / receipt pins | `mbop-scheduler-task:204` |
| Separate ZFI purchase pin | Preserved at `mbop-scheduler-task:195` |

The running web task and bounded recovery worker match those image digests.
Both images built successfully. All 21 schedules target worker 204; their states,
expressions and timezones exactly match the captured pre-fix snapshot. The Keepa
rolling schedule remains disabled. `CLOUD_DEPLOYMENT=true` and
`LOCAL_SYNC_ENABLED=false` are preserved.
The documented `scripts/aws-web-status.ps1` readback confirms web task 262 reached
COMPLETED / steady state at 9:42 PM Pacific with one desired/running task and zero
pending tasks. Its ALB target is healthy.

Bounded recovery task `50198f85a1be4947bd8447cfdbed75cc` exited 0. Its command was:

```text
python integrations/import_flipmine.py --resume-run-id b43b9cd3-0086-4157-926f-a0d9390bccce --max-seconds 120
```

All four obsolete-history pending rows were evaluated and qualified as Best
Offers: row 2 / B0086V5UF0, row 6 / B0B57S8484, row 11 / B00009ZVHY and
row 31 / B000AB603U. The checkpoint now has 36 terminal rows and one pending
row. That remaining row, 34 / B00DC7G0GG / listing 287654404969, still lacks
`localizedAspects.Game Name`; its original evidence wait was preserved without
spending a retry. The run now reports `paused_resource=evidence`, with retry at
December 19, 12:00 AM Pacific, rather than an offer-history pause.

Import Browse usage rose from 22 to 26 calls; Browse ledger used/remaining changed
from 816/4184 to 820/4180. Trading stayed at 4532 used / 468 remaining. No protected
reserve override was applied. The stored-decision recovery above used zero calls.

Normal duplicate-ASIN compaction retained one of the six B004VQBWCY listings.
The final unchanged server-handler diagnostic returned HTTP 200 and **seven Best
Offer opportunities across seven ASINs**, including all four resumed rows. The
history warning remains advisory. This read still does not substitute for an
authenticated hosted browser check; the browser helper remains unavailable.

Temporary ECR Docker credentials were removed after both image pushes. Only the
receipt documentation changes after the deployed source commit; no image rebuild
is required for the final receipt commit.
