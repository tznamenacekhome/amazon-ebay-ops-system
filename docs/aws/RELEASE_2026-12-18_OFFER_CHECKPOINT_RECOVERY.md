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
verification remains outstanding. No credentials or Cognito bypass were used.

No schema change is needed. Deploy the worker patch from the current scheduler
base, retain schedule settings, align the web's general and receipt pins, then
resume only the saved import above through `--resume-run-id` with a bounded
deadline. No new Google tabs, broad sync, quota-policy change or protected-quota
override is part of this recovery. Real evidence/capacity waits may still pause it.

## Deployment receipt

Record final source commit, task revisions, worker exit and saved checkpoint
readback after rollout and the bounded resume.
