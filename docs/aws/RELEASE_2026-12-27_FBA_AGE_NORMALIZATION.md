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

Execution receipt: pending.
