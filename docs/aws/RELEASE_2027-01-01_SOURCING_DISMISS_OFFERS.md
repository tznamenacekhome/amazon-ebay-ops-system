# Sourcing dismissal and repeat offers ? January 1, 2027

Single-row dismissal now uses the bulk reason picker. Selecting a reason saves
and closes the dialog after success. Notes and ASIN blocking remain available;
matching review controls are removed from this dismissal entry point.

Previously offered listing eligibility now requires a profitable item offer at
least $1.00 above the retained prior-offer floor. The scorer uses Keepa's 90-day
Buy Box average (existing new-price average fallback), existing fee estimates,
full shipping reservation, minimum profit and ROI, and existing offer limits.
The API enforces the same dollar boundary from the persisted
`matching_diagnostics_json.repeat_offer_max_price`. Missing averages and old
scores without this evidence stay hidden until rescored. Existing dismissals,
holds and purchase decisions remain authoritative. No schema migration needed.
The existing USD/non-variation offer-history identity scope is retained.

Deployment requires both web and sourcing scheduler images. Preserve independent
scheduler configurations; update only sourcing schedules and the web's on-demand
sourcing task pin. Do not run broad syncs merely to refresh scores; normal bounded
sourcing cycles populate the new evidence.

Validation: sourcing progressive-batch suite (16 tests), Node offer suppression
suite including $0.99/$1.00 boundary, and TypeScript compile check.
Deployment results are recorded after rollout.

## Deployment receipt

Application commit: `67da30e14239` pushed to `origin/main`.
Web revision: `mbop-web-task:284`; immutable image:
`sha256:d21e2ef71cc15629dba3d6e53d394dc535425ee8a9e20aae4542316f97c2ccde`.
Sourcing schedule revision220 clones219; on-demand sourcing revision221 clones210.
Both use `sha256:196e06c7b6b7aac55c4882700077bc921b135e782ef340a1871ef6a24a9d7d33`.
Only `mbop-sourcing-catalog` changed its scheduled target. The web deployment
uses the new `-SourcingTaskDefinition` option, preserving receipt206, ZFI195,
MF returns215 and inventory planning217 independently.

Docker Desktop was started; the documented temporary ECR auth fallback was
required after credential-helper failure. Temporary auth files were removed.
Production Docker Next build and TypeScript passed, as did scheduler `--list`
and 12 buyer-offer tests inside the Linux image. API suppression and history
Node suites and 16 progressive-batch Python tests passed.

Authenticated browser verification remains blocked: CUA helper failed to start
with system path not found (os error 3). No production dismissal or sourcing
run was submitted for testing. Old scores lacking repeat-offer evidence remain
hidden until normal bounded rescoring; no broad backfill or orchestration ran.
Rollback: web283; scheduled sourcing219; on-demand sourcing210.

Final AWS verification: ECS services-stable waiter passed. Revision284 is the
sole PRIMARY/COMPLETED deployment with one running task and no pending tasks.
Running task image digest matches the immutable web image above; ALB target
health passed. Cloud/local flags are true/false; independent pins read back as
specified above. Authenticated UI behavior remains unverified.
