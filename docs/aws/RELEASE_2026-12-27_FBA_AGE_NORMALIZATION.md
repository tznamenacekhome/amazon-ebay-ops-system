# FBA inventory age normalization deployment

Deployment approved December 27. This approval covers web/worker deployment;
the separate saved-report data repair remains unapplied. No new Amazon report,
price/listing write, repricing setting change or schema migration is included.
See [normalization, impact, tests and recovery plan](../fba_inventory_age_normalization_2026-12-26.md).

Baseline: web276, source `1794148a50f5`; inventory schedule worker206;
manual inventory-planning groups previously inherited default worker210.
The new dedicated inventory-planning pin routes only dashboard/repricing/
fba-inventory-daily manual groups to the fixed image. A task derived from
worker206 preserves scheduled configuration; a separate task derived from
worker210 preserves the manual groups' original environment. Sourcing210,
receipt206, MF returns215 and ZFI195 pins remain unchanged. The routing test
verifies these scopes, explicit overrides and safe fallback without the new pin.

Deploy the scheduler through `scripts/deploy-scheduler.ps1` with the exact
inventory schedule prefix, then deploy web through `scripts/deploy-web.ps1`
with only the new InventoryPlanningTaskDefinition override. Preserve schedule
cadence, command, resources, IAM and networking. Do not launch the normal
inventory group for verification because it requests an Amazon report.
Read-only ECS replay uses saved raw JSON for the ten December 25 affected
snapshots and the actual normalizer. No report requests or snapshot updates
are allowed in that verification. Confirm the stable web task/image and
authenticated repricing screen; document any browser verification blocker.

## Execution receipt

Runtime source: `c69e63a64cd0` (normalization source `1bdf37b`, plus independent
manual-worker routing). Scheduled task216 clones worker206; manual task217
clones worker210. Both use
`sha256:966708d0918691c3075a3b9e200b7ea0d0c92077ba46470260adc9ac46d6cdc7`.
Structural comparison of complete task definitions confirmed only image changed
from each respective baseline. Complete inventory schedule comparison confirmed
only its task reference changed; command, cron, timezone, networking, IAM and
resource overrides are preserved. No other schedule was updated.

ECS read-only replay task `c107ce8647ef4b478ca0ccaf28be4c50` on worker216 exited
zero. CloudWatch records:
`FBA_AGE_ECS_VERIFIED {"snapshots": 10, "normalized_oldest_units": 55, "stored_oldest_units_unchanged": 0, "read_requests": 1, "writes": 0, "amazon_requests": 0}`.
The process blocked all non-GET/HEAD or non-MBOP database HTTP calls and all
provider Requests calls. It replayed full saved raw JSON through the actual
normalizer and verified overlapping representations, zero, partial and legacy
cases. Existing normalized database totals were not changed. This verifies the
fixed deployed worker, not an applied recovery or a completed scheduled sync.

The independent worker routing test, TypeScript and web Docker production
build passed. CUA and native browser helpers both fail to start with
`os error 3`; authenticated hosted repricing screen/API verification remains
blocked. Local compile/tests and ECS replay are not claimed as browser proof.

Web277 is the sole PRIMARY/COMPLETED deployment, desired/running 1/1 and
pending zero, source `c69e63a64cd0`. ECS reached steady state December 27 at
16:52:03 Pacific. Immutable web image:
`sha256:2908eed4272346fe599ad128daf0f038044d25d19954f5cd3e799f81577e12de`.
The new ALB target passed health checks. Readback confirmed manual planning217,
sourcing210, receipt206, MF returns215 and ZFI195 pins. No production backfill
was applied; the checked-in DML still ends with ROLLBACK. Existing saved totals
remain unchanged until a separately approved recovery or future normal import.
Authenticated hosted screen/API verification remains blocked by the helper
startup failure described above.
