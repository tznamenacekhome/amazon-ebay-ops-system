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

## Recovery preflight and blocker

The documented capacity gate passed: database up, approximately 1.46–1.56 GiB
available RAM, 45% swap free, 9.77 GiB disk free, and a successful tiny read.
The recovery is limited to the three operator-supplied ASIN/listing pairs.

Browse remaining is 242 against a 250-call operational reserve. Normal admission
paused with `protected_operational_capacity` before any run, seed, candidate or
opportunity writes. Receipt: `tmp/sourcing-recovery-20261213-normal/receipt.json`.
The catalog lease was released. One quota-Analytics refresh used its normal
resource budget; no listing reads were made by this recovery attempt.

An asynchronous question requests up to 12 additional protected recovery reads.
Until its answer arrives, the protected reserve must not be used. The ordinary
reset is December 14 at midnight Pacific; the existing 00:10 job will use the
corrected image without creating an extra schedule.

## Bounded recovery helper

`scripts/recover-sourcing-miss-examples.py` defaults to plan-only. It verifies the
project, capacity, exact targets and current seed context. `--apply` enables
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

Only after explicit protected-call approval, use a fresh receipt directory:

```powershell
.\.venv\Scripts\python.exe scripts/recover-sourcing-miss-examples.py --apply --allow-protected --output tmp/sourcing-recovery-20261213-approved
```

The helper refuses to overwrite a receipt; inspect partial results before any
repeat attempt. An offline regression verifies default planning has no provider
or workflow writes, and quota denial precedes workflow writes and releases the
lease. The helper is an operator recovery command, not a newly scheduled job.
