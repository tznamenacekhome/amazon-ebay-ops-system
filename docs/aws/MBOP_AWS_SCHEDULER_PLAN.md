# MBOP AWS Scheduler Plan

## December 27, 2026 FBA age normalization release

`mbop-fba-inventory-daily` uses worker216, source `c69e63a64cd0`, preserving
its exact prior cadence, command, resource overrides, network and IAM settings.
A full structural comparison confirmed only its task reference changed.
Manual inventory-planning groups use independent worker217 with the same image,
but retain the prior manual worker210 environment. Other group/task pins and
all other schedules are unchanged. Read-only replay on deployed worker216
verified the 55-unit normalization without writing snapshots or requesting
reports. No scheduled group was launched for verification and historical
backfill remains unapplied. [Receipt](RELEASE_2026-12-27_FBA_AGE_NORMALIZATION.md).



## December 27, 2026 MF returns encoding release

`mbop-amazon-sales-recent-day` and `mbop-amazon-sales-recent-catchup` now use
worker215, source `2b5d46fcb210`, retaining their commands and Pacific cron
cadence. This fixes UTF-8-only decoding of Amazon's Cp1252 return report.
Manual MF-return refresh has a separate worker215 pin; sourcing210, receipt206
and ZFI195 are preserved. Four returns were imported in a completed production
data sync; a separate read-only ECS task verified the deployed decoder and
source view. No report was requested by that ECS check. See the
[release and verification limits](RELEASE_2026-12-27_MF_RETURNS_SHIPPING.md).


## December 24, 2026 sourcing options and recovery release

Last verified: `mbop-sourcing-catalog` and `mbop-keepa-catalog-priority` use
worker210, source `e12f245738e0`, with existing commands, cadence and resource
overrides preserved. The latter includes saved Flipmine checkpoint recovery.
Manual sourcing/Flipmine launches use the same immutable revision through
web269. Other schedules retain their existing targets; inspect live AWS.

The worker retains all qualifying listing/variation options per ASIN and no
longer applies ASIN-level cleanup. December 22–24 retry, coverage rollover and
blocked-coverage reporting fixes are included. Historical snapshots below do
not override this checkpoint. See the [release record](../sourcing_all_listing_options_2026-12-24.md).

## September 19, 2026 ZFI P&L completeness repair

Scheduler100 serves both Amazon-sales schedules plus FBA inventory and shipment
schedules. Scheduler101 serves the three finance-refresh schedules and preserves
finance payload archive configuration. Scheduler102 is the latest manual-launch
revision and preserves Phase 3 configuration. All use commit `36a248a1e5f1` and
image digest `sha256:a47b11f4d67f689341794bed56074e22d9f2907798061d7dd37516d6e58ee91c`.
All 20 schedules were compared; only the same seven task references changed,
with cadence and all other configuration unchanged. See [deployment and
readback](../RELEASE_2026-09-19_WEB161_ZFI_PNL.md).

## September 18, 2026 ZFI v3 publisher

Seven summary-producing schedules now use scheduler97 (sales/FBA) or scheduler98 (finance archive enabled). Scheduler99 is the latest family revision for manual launch, preserving the prior scheduler93 configuration. All use commit `0c94d3fb0b41`; web159 and the separate ZFI Buying purchase pin are unchanged. All 20 schedules were compared; only the seven task references changed. See [production push and verification](../ZFI_V3_DEPLOYMENT_2026-09-18.md).

## September 10, 2026 finance payload archive

Only `mbop-finance-refresh-morning`, `mbop-finance-refresh-afternoon`, and
`mbop-finance-refresh-evening` now use `mbop-scheduler-task:88`, source commit
`d1f739eb1469`. This task preserves revision 66's configuration except for the
new image and `MBOP_FINANCE_PAYLOAD_ARCHIVE=1`. All 20 schedule definitions
were verified: only those three task references changed; cadence is unchanged.
Production smoke task `c823722011484fb4815801eea9a58579` exited zero after
verifying worker IAM, archive recovery, and unchanged balance fields without
database writes. See [finance storage](../FINANCE_PAYLOAD_STORAGE_2026-09-10.md).
Sourcing and purchase ingestion remain on their previous targets.

## September 8, 2026 sourcing/offer release

`mbop-sourcing-catalog` and both `mbop-purchase-ingestion-*` schedules now use
`mbop-scheduler-task:86`, commit `11dfabd0a41c`. All 20 schedule configurations
were compared to their saved pre-release definitions: only those three task
revisions changed. Web revision 138 pins ZFI purchase refresh to revision 86.
The new buyer-decline import precedes purchase/catalog work; scoring remains
streamed in batches of 100. Revision 85 is superseded and must not be used.
See [release evidence](../RELEASE_2026-09-08_SOURCING_OFFERS.md).
Older revision references below are historical deployment snapshots.

## ZFI Buying on-demand extension (2026-09-07, active)

Purchase-ingestion hourly/catchup targets now use mbop-scheduler-task:84, built from 3c1273029d18. The web/API uses revision 136 with separate Secrets Manager credentials and a pinned purchase revision. Every orchestrator group containing the buyer importer uses the shared reservation, including existing Purchases/Dashboard refresh. All cadence, timezone, state, retry, network and command settings are unchanged. The existing schedule-target smoke and concurrent ZFI refresh passed. [Activation evidence and rollback](../ZFI_BUYING_ACTIVATION_2026-09-07.md).


Last updated: 2026-08-30

## Architecture Decision

Use a separate ECS/Fargate scheduled-task path for Python sync jobs. Keep the web service web-only and cloud-safe:

```text
CLOUD_DEPLOYMENT=true
LOCAL_SYNC_ENABLED=false
```

EventBridge Scheduler owns scheduled execution. Web/API routes must not spawn
local Windows or Python scheduler jobs in cloud mode. Local Windows Task
Scheduler jobs are retired and should not be recreated unless a deliberate
local fallback is designed.

## Scheduler Image

The repo now includes `Dockerfile.scheduler` for a scheduler-only image. It includes:

- Python runtime
- `requirements.txt`
- `run_all_syncs.py`
- `integrations/`
- writable `/app/logs`, `/app/data`, and `/app/credentials`
- an entrypoint that writes `GOOGLE_APPLICATION_CREDENTIALS_JSON` to a file if that secret is supplied

Build from the repo root:

```powershell
docker build -f Dockerfile.scheduler -t mbop-scheduler:<tag> .
```

ECR repository:

```text
297464765814.dkr.ecr.us-west-2.amazonaws.com/mbop-scheduler
```

Validate locally or in ECS:

```powershell
docker run --rm mbop-scheduler:<tag> python run_all_syncs.py --group purchase-ingestion --list
```

## ECS Task Definition

Target:

```text
Task definition family: mbop-scheduler-task
Last verified revision for mbop-sourcing-catalog: mbop-scheduler-task:210 (2026-12-24)
Container: mbop-scheduler
CPU: 512
Memory: 1024 MiB
Log group: /ecs/mbop-scheduler
Stream prefix: scheduled
```

Default command:

```json
["python", "run_all_syncs.py", "--group", "purchase-ingestion", "--list"]
```

Current ECR image:

```text
297464765814.dkr.ecr.us-west-2.amazonaws.com/mbop-scheduler@sha256:ce5d56d26455c219953717b54e0a5466f3af793eafab0a949189b744104d085b
tag: scheduler-e12f245738e0
```

The sourcing task definition is digest-pinned. It retains every distinct
qualified listing per ASIN and includes the normal Trading `GetItem`
availability fallback. It never dismisses an option solely because another
listing shares its ASIN. The old cleanup entry point is a compatibility no-op.

EventBridge Scheduler should override the command per group:

```json
{
  "containerOverrides": [
    {
      "name": "mbop-scheduler",
      "command": ["python", "run_all_syncs.py", "--group", "purchase-ingestion"]
    }
  ]
}
```

## AWS Scheduler Groups

These group names are now accepted by `run_all_syncs.py`:

- `purchase-ingestion`: eBay buyer purchases, sourcing purchase matching
- `purchase-tracking`: EasyPost inbound purchase shipments
- `returns-order-problems`: eBay order problem returns/inquiries, EasyPost order problem returns
- `purchase-enrichment`: RevSeller enrichment
- `amazon-sales-recent`: Amazon sales orders, recent finances, Veeqo labels, profitability, ZFI business summary push
- `finance-refresh`: Amazon finance balances, ZFI business summary push
- `fba-inventory-daily`: Amazon FBA inventory, Amazon inventory planning, ZFI business summary push
- `fba-shipments`: Amazon FBA shipments, FBA EasyPost carrier tracking, ZFI business summary push
- `amazon-return-recovery`: Amazon FBA customer return and reimbursement report import
- `reconciliation`: inventory reconciliation with `--skip-if-unchanged`
- `repricing-catalog`: Amazon listing status, Informed repricing reports
- `sourcing-catalog`: unified daily catalog sourcing, Browse sourcing listing
  availability, Trading `GetItem` availability fallback, Matching Intelligence
  refresh. The unified queue also admits eligible ASINs discovered by wholesale
  matching at existing catalog priority using stored matching and shared
  eligibility evidence; cadence, Browse quota reserve, and command are unchanged.
- `keepa-catalog-priority`: the only scheduled Keepa token-spending group.
  It enriches purchases first, then active sourcing opportunities, then the
  remaining non-blocked catalog ASINs oldest Keepa snapshot first.
- `fba-pricing`: Keepa FBA prep pricing, Amazon Product Fees estimates

Manual/audit groups remain manual-only initially:

- `finance-audit`
- `listing-audit`
- `inventory-audit`

Do not use `all`, `core`, or `daily` for production AWS schedules.

## EventBridge Schedules

Production schedules are enabled in EventBridge Scheduler with timezone `America/Los_Angeles`. They launch scheduler tasks on `mbop-cluster1` through role `mbopEventBridgeSchedulerEcsRole`.

ZFI-enabled schedules currently launch `mbop-scheduler-task:4`: `mbop-amazon-sales-recent-day`, `mbop-amazon-sales-recent-catchup`, `mbop-finance-refresh-morning`, `mbop-finance-refresh-afternoon`, `mbop-finance-refresh-evening`, `mbop-fba-inventory-daily`, and `mbop-fba-shipments-active-window`. Other production schedules still use the older scheduler revision until their next deployment.

```text
mbop-purchase-ingestion-hourly: cron(0 7-22 ? * * *)
mbop-purchase-ingestion-catchup: cron(0 4 ? * * *)
mbop-purchase-tracking-hourly: cron(20 7-22 ? * * *)
mbop-purchase-tracking-catchup: cron(20 4 ? * * *)
mbop-returns-order-problems-day: cron(15 7,11,15,19 ? * * *)
mbop-returns-order-problems-late: cron(0 22 ? * * *)
mbop-purchase-enrichment: cron(35 8/2 ? * * *)
mbop-amazon-sales-recent-day: cron(50 7,9,11,13,15,17,19,21 ? * * *)
mbop-amazon-sales-recent-catchup: cron(30 4 ? * * *)
mbop-finance-refresh-morning: cron(30 6 ? * * *)
mbop-finance-refresh-afternoon: cron(0 14 ? * * *)
mbop-finance-refresh-evening: cron(45 20 ? * * *)
mbop-fba-inventory-daily: cron(30 20 ? * * *)
mbop-fba-shipments-active-window: cron(40 8,12,16,20 ? * * *)
mbop-amazon-return-recovery-daily: cron(45 15 ? * * *)
mbop-reconciliation: cron(0 21 ? * * *)
mbop-repricing-catalog: cron(30 21 ? * * *)
mbop-sourcing-catalog: cron(10 0 ? * * *)
mbop-keepa-catalog-priority: rate(30 minutes)
```

Most schedules use the default scheduler task size of `512 CPU / 1024 MB`.
`mbop-sourcing-catalog` is intentionally overridden to `1024 CPU / 2048 MB`
because `Matching intelligence refresh` was killed by ECS with
`OutOfMemoryError` at the default 1 GiB size. A manual 2 GiB retry on
2026-06-21 completed successfully.
`mbop-sourcing-catalog` runs at 12:10 AM in `America/Los_Angeles`, shortly
after the eBay Browse quota reset, so the unified daily coverage-cycle runner
can spend the usable quota before lower-priority Browse consumers.
As of 2026-09-03 verification, `mbop-sourcing-catalog` targets
`mbop-scheduler-task:73` and runs:

```text
python run_all_syncs.py --group sourcing-catalog
```

The target still overrides the task to `1024 CPU / 2048 MB` and keeps the same
cluster, public subnet set, security group, and EventBridge Scheduler role.

`fba-pricing`, `finance-audit`, `listing-audit`, and `inventory-audit` remain manual/on-demand.
Amazon Return Recovery removal order/shipment report imports also remain
manual until Amazon returns reliable item identity and LPN evidence for those
reports.

## Secrets Manager Entries

Create these if missing. Map each secret to the listed environment variable in the scheduler task definition.

```text
/mbop/prod/ebay/client-id -> EBAY_CLIENT_ID
/mbop/prod/ebay/client-secret -> EBAY_CLIENT_SECRET
/mbop/prod/ebay/refresh-token -> EBAY_REFRESH_TOKEN
/mbop/prod/easypost/api-key -> EASYPOST_API_KEY
/mbop/prod/easypost/webhook-token -> EASYPOST_WEBHOOK_TOKEN / EASYPOST_WEBHOOK_SECRET (web task)
/mbop/prod/amazon-spapi/client-id -> AMAZON_SP_API_CLIENT_ID
/mbop/prod/amazon-spapi/client-secret -> AMAZON_SP_API_CLIENT_SECRET
/mbop/prod/amazon-spapi/refresh-token -> AMAZON_SP_API_REFRESH_TOKEN
/mbop/prod/amazon-spapi/marketplace-id -> AMAZON_SP_API_MARKETPLACE_ID
/mbop/prod/amazon-spapi/aws-access-key-id -> AMAZON_SP_API_AWS_ACCESS_KEY_ID
/mbop/prod/amazon-spapi/aws-secret-access-key -> AMAZON_SP_API_AWS_SECRET_ACCESS_KEY
/mbop/prod/keepa/api-key -> KEEPA_API_KEY
/mbop/prod/revseller/google-sheet-id -> REVSELLER_GOOGLE_SHEET_ID
/mbop/prod/google/service-account-json -> GOOGLE_APPLICATION_CREDENTIALS_JSON
/mbop/prod/veeqo/api-key -> VEEQO_KEY
/mbop/prod/informed/api-key -> INFORMED_REPRICER_API_KEY
/mbop/prod/openai/api-key -> OPENAI_API_KEY
/mbop/prod/zfi/supabase-url -> ZFI_SUPABASE_URL
/mbop/prod/zfi/supabase-service-role-key -> ZFI_SUPABASE_SERVICE_ROLE_KEY
```

These secrets exist in AWS Secrets Manager. Core MBOP scheduler secrets were created as of 2026-06-20, and the ZFI outbound secrets were added on 2026-06-28 from local `.env` values without printing secret contents.

Optional non-secret environment:

```text
SUPABASE_URL=https://froeucjkcepuhgwisped.supabase.co
KEEPA_DOMAIN_ID=1
KEEPA_API_ENDPOINT=https://api.keepa.com
REVSELLER_WORKSHEET_NAME=Sheet1
OPENAI_MATCHING_MODEL=<approved model>
```

## IAM

The task execution role needs ECR pull, CloudWatch Logs write, and Secrets Manager read access for scheduler secrets:

```json
{
  "Effect": "Allow",
  "Action": ["secretsmanager:GetSecretValue"],
  "Resource": ["arn:aws:secretsmanager:us-west-2:<account-id>:secret:/mbop/prod/*"]
}
```

Add `kms:Decrypt` only if the secrets use a customer-managed KMS key.

The task role can remain minimal until a workflow needs AWS API writes beyond
logs and secret injection. Provider-cost sync is now one of those workflows:
`integrations/provider_costs.py` uses boto3 for Cost Explorer, Budgets, and STS.
The scheduler task definition therefore needs a dedicated application task role
before AWS provider costs can run in production. Minimum read permissions:

- `ce:GetCostAndUsage`
- `ce:GetCostForecast`
- `budgets:DescribeBudgets`
- `sts:GetCallerIdentity`

The execution role is not enough for this; attach the provider-cost role as the
ECS task `taskRoleArn`, for example with:

```powershell
.\scripts\deploy-scheduler.ps1 -TaskRoleArn arn:aws:iam::297464765814:role/mbop-scheduler-task-role
```

Current execution role:

```text
arn:aws:iam::297464765814:role/ecsTaskExecutionRole
```

It has the AWS-managed `AmazonECSTaskExecutionRolePolicy` plus inline policy `mbop-phase1-secret-read`, which now allows `secretsmanager:GetSecretValue` for the existing phase-1 Supabase secret and `/mbop/prod/*`.

EventBridge Scheduler role:

```text
arn:aws:iam::297464765814:role/mbopEventBridgeSchedulerEcsRole
```

The schedules are created and enabled. A one-time EventBridge Scheduler smoke test launched an ECS task successfully and auto-deleted after completion.

The EventBridge Scheduler launch role must pass both ECS roles used by the
scheduler task definition:

- `arn:aws:iam::297464765814:role/ecsTaskExecutionRole`
- `arn:aws:iam::297464765814:role/mbop-scheduler-task-role`

Reapply this policy with `.\scripts\ensure-scheduler-launch-role-policy.ps1`
after changing scheduler task roles.

Live verification on 2026-06-21/2026-06-22 found 18 enabled `mbop-*`
EventBridge schedules targeting ECS `runTask`.

## Telemetry

ECS task-local files are not durable. `sql/2026-06-20_add_scheduler_telemetry.sql` has been applied, including service-role grants.

Telemetry tables:

- `scheduler_runs`
- `scheduler_run_jobs`
- `scheduler_job_definitions`
- `scheduler_domain_freshness`
- `scheduler_locks`

`run_all_syncs.py` writes scheduler runs and per-job records to Supabase telemetry tables. System Health reads cloud scheduler run/job history when `CLOUD_DEPLOYMENT=true`.

System Health should treat `scheduler_runs` and `scheduler_run_jobs` as the
authoritative source for scheduler freshness, status, runtime, and group/job
membership. Domain table timestamps, such as product snapshots or finance
events, are supporting data-change signals only and must not override the
latest scheduler attempt timestamp. When orchestrator job membership changes,
update the System Health scheduler group config at the same time so disabled or
consolidated jobs do not appear as stale production failures.

The scheduler captures each job's stdout/stderr, parses summary lines into
standard counters such as rows read/inserted/updated/skipped and stores
additional human-readable metrics in `scheduler_run_jobs.metadata.metrics`.
System Health group drawers display those counters and metrics in recent-run
history. Jobs only show the richer metrics after they have run on scheduler
image `sha256:77b46ba7a474bc718fb34c994a763ebb98200c637d48982eb5c1474ca43ca58a`
or later; ZFI-enabled groups now run on image
`sha256:260dfc320f6f55638c90631d3a4823507e4f7d1f9fa5fab79625d7bb7be252dd`.

Smoke validation completed:

- Local container `purchase-ingestion --list`: passed.
- ECS one-off `purchase-ingestion --list`: passed.
- ECS one-off `--list` checks for all AWS scheduler groups: passed.
- Supabase telemetry smoke run: passed after grants were applied.
- Real ECS `purchase-ingestion` run: passed.
- One-time EventBridge Scheduler to ECS target smoke: passed.
- Manual ECS `sourcing-catalog` run at `1024 CPU / 2048 MB`: passed after the
  default 1 GiB task size hit `OutOfMemoryError`.
- Production telemetry after the migration shows successful `ok` runs for every
  enabled scheduler group: `purchase-ingestion`, `purchase-tracking`,
  `returns-order-problems`, `purchase-enrichment`, `amazon-sales-recent`,
  `finance-refresh`, `fba-inventory-daily`, `fba-shipments`,
  `reconciliation`, `repricing-catalog`, `sourcing-catalog`, and
  `keepa-catalog-priority`.
- ECS one-off expanded ZFI payload smoke run on `mbop-scheduler-task:4`:
  passed on 2026-06-28 with `ZFI business summary pushed`.

## Keepa Guardrails

Historical deep `offers=20` plus `stock` mode cost roughly 9.8 tokens per ASIN for active listings. MBOP no longer uses that mode for routine Keepa jobs. The current Keepa subscription refills at 25 tokens/minute with a 1,500-token accumulated pool.

Current scheduler-safe defaults:

```text
keepa-catalog-priority (24-hour freshness pass):
  --source freshness_24h
  --batch-size 100
  --limit 500
  --stale-hours 23
  --adaptive-limit
  --estimated-tokens-per-asin 1
  --no-history
  --no-rating

keepa-catalog-priority (active sourcing offers):
  --source sourcing_active
  --batch-size 5
  --limit 50
  --stale-hours 23
  --offers 20
  --only-live-offers
  --require-offer-data
  --adaptive-limit
  --estimated-tokens-per-asin 10
  --no-history
  --no-rating

keepa-catalog-priority:
  --source catalog_priority
  --batch-size 5
  --limit 100
  --min-tokens 10
  --offers 20
  --only-live-offers
  --adaptive-limit
  --estimated-tokens-per-asin 10
  --weekend-token-reserve 150
  --business-timezone America/Los_Angeles
  --cycle-progress
  --no-history
  --no-rating

fba-pricing:
  --source received_fba_prep
  --batch-size 20
  --limit 100
  --min-tokens 100
  --no-history
  --no-rating
```

The `keepa-catalog-priority` schedule first runs a one-token-per-ASIN freshness
pass across every known catalog ASIN and every ASIN discovered by wholesale
matching. It selects missing snapshots and snapshots older than 23 hours, which
allows the 30-minute schedule to complete each refresh before it reaches 24 hours, and
can process up to 500 ASINs per run. It then spends the remaining token budget
on active sourcing ASINs that have not received offer enrichment or whose
offer-enriched snapshot is older than 23 hours, followed by live new-offer
pricing for up to 100 priority catalog ASINs. These passes omit
rating, stock, and history payloads. The schedule runs every 30 minutes, so the
freshness pass drains a backlog quickly and then maintains the 24-hour target
without starving richer offer enrichment.
On Saturday and Sunday in Pacific time it protects 150 tokens for a lightweight
Send to Amazon refresh of 150 ASINs. On weekdays the reserve is zero and the
catalog cycle can use the full token pool. The adaptive offer-enrichment budget
uses the production-observed estimate of 10 tokens per ASIN.
Cycle progress is recorded so System Health can show progress through a full
eligible-catalog pass. It is the only scheduled Keepa API caller. The
manual/on-demand `fba-pricing` group remains available from the Send to Amazon
screen for occasional FBA prep pricing refreshes.
