# MBOP AWS Operations Runbook

## Docker credential-helper failure during deployment

If ECR login fails with `error storing credentials` / `The stub received bad
data`, the deployment script supports an explicit temporary `-DockerConfig`
directory. Docker may still auto-select a native credential store at login;
for that case use `-SkipRegistryLogin` only with an explicitly prepared,
short-lived ECR auth file in that directory. Never print the token or commit
the auth file, and remove it in a `finally` block. Normal deployment keeps the
default login behavior. Build, tag and push failures now stop deployment.
Omit scheduler override arguments when preserving independent sourcing,
receipt and ZFI pins. See the [December 24 receipt](RELEASE_2026-12-24_REMAINING_WORKFLOWS.md).

Last updated: 2026-12-24 (sourcing coverage and listing-option recovery)

## Sourcing stopped early or restored listings are absent

1. Inspect `scheduler_runs`, `scheduler_run_jobs`, the exact ECS task/log stream
   and the correlated `sourcing_runs` receipt. A stale `running` database row
   does not establish a live ECS task. Never start overlapping catalog workers
   or clear an unexpired lease without verifying its owning task.
2. Compare actual discovery completion timestamps in the Pacific calendar day
   with current catalog coverage. Cycle totals can include previous days.
   Use chunk receipts/cycle metrics during execution and terminal receipts for
   final counts; evaluation rows are not actionable opportunities.
3. Read current provider quota and policy. Browse has a configured 250-call
   essential-operations reserve. Raw remaining quota is not all available to
   sourcing; Trading is a separate resource. Retain normal database/IO guards.
4. Completed discovery with retained listing reviews may close as
   `completed_with_exceptions` and continue into a fresh coverage cycle. Worker210
   includes missing-retry recovery, fully resolved paused-parent reconciliation,
   and the fix preventing a redundant outer pass after coverage is exhausted.
   A genuinely blocked `unresolved_listing_work` stop exits nonzero.
5. Never run historical ASIN-level duplicate cleanup to reduce the queue. All
   distinct qualifying listings belong in ASIN groups. Only repeated
   ASIN/listing/variation evaluations are collapsed for display.
6. To reconsider historical automatic compaction, use the bounded
   `integrations/restore_sourcing_listing_options.py --run-id <EXACT_RUN_ID>`
   preview first. `--apply` uses the normal guarded evaluator/writer. Protected
   or stale skips must remain skipped; do not bulk-set historical rows to open.
7. If a restored option disappears, inspect its exact opportunity/listing action
   history. Purchased/Offer Made moves it to Purchased Pending Match, including
   offers that have not become purchases. A `Previously Presented` badge alone
   does not prove any dismissal or prior batch membership.

The December 24 checkpoint is web269/worker210; verify live AWS before acting.
See [release evidence and limits](../sourcing_all_listing_options_2026-12-24.md),
[paused-discovery recovery](../sourcing_paused_discovery_recovery_2026-12-22.md),
[launcher recovery](../sourcing_daily_launcher_recovery_2026-12-23.md) and
[resolved-parent recovery](../sourcing_resolved_parent_recovery_2026-12-24.md).

## Sourcing session or interrupted-save recovery

If Sourcing reports sign-in needed, an unavailable HTML page, or a connection
failure, use **Reload / sign in** (or reload `/sourcing`) and complete the normal
sign-in flow if prompted. Do not repeatedly submit a save to recover a session.

After **the change may have saved** or **save is not confirmed**, reload and
inspect that opportunity and its history before deciding whether to retry.
Single and bulk review POSTs are never replayed automatically. A bulk request
sequence stops at the failure, but earlier rows may already have saved; inspect
those rows before resubmitting a selection.

Resource/version GETs retry once for transport/body interruption; authentication
and structured API errors are not retried. A freshness warning retains the last
loaded rows, which must not be assumed current. Successful freshness checks clear
the warning; a real version change invalidates the view. An established cache's
first background failure is suppressed, while repeated/initial failures warn.
If reload/sign-in does not recover, inspect web service status and errors using
the procedures below; this message alone does not justify rerunning sourcing.

See [architecture](../MBOP_Sourcing_Workspace_Architecture.md) and
[web189 release evidence](RELEASE_2026-10-23_SOURCING_RECOVERY.md). Tests simulate
expired-session and lost-save failures. Production verification covered normal
authenticated reads/reload; it did not expire cookies or submit test saves.
Documentation-only updates do not require rebuilding/redeploying the web image.

## AWS CLI Preflight

Before inspecting or changing live AWS resources, verify the local AWS CLI
session is still valid:

```powershell
aws sts get-caller-identity --profile mbop-admin
```

If this returns `NoCredentials`, an SSO/login prompt, or an expired-token error,
run the repo login helper before proceeding:

```powershell
.\scripts\aws-login.ps1
```

Use `.\scripts\aws-login.ps1 -RootFallback` only for account recovery,
billing, or other break-glass root-account work.

## Deploy Web Updates

For the day-to-day solo developer workflow, prefer the wrapper scripts in
`scripts/` and the short guide in `docs/aws/MBOP_SOLO_DEV_WORKFLOW.md`.

For web changes, a local build is only a compile/type check. It does not prove
production behavior because MBOP runs behind ALB/Cognito on ECS/Fargate. When a
change must be verified in production, deploy with `.\scripts\deploy-web.ps1`,
confirm service stability with `.\scripts\aws-web-status.ps1`, then verify in
the browser at `https://mbop.midnightblueenterprises.com`. For small
iterations, `.\scripts\deploy-web.ps1 -NoWait` starts the ECS rollout without
blocking on the stability wait; always run `.\scripts\aws-web-status.ps1`
before considering the production rollout complete.

1. Build the web image from `web/`.
2. Push it to the ECR repository used by `mbop-web-task`.
3. Resolve the pushed image digest and register a new `mbop-web-task` revision pinned to that digest.
4. Keep `CLOUD_DEPLOYMENT=true` and `LOCAL_SYNC_ENABLED=false`.
5. Preserve required secrets such as `SUPABASE_SERVICE_ROLE_KEY`,
   `MBOP_ADMIN_API_TOKEN`, and, while the webhook is enabled,
   `EASYPOST_WEBHOOK_TOKEN` / `EASYPOST_WEBHOOK_SECRET`.
6. Keep the web task execution role set to
   `arn:aws:iam::297464765814:role/mbop-web-task-execution-role`.
7. Update `mbop-web-service` to the new task revision.
8. Wait for the ECS service to stabilize, then verify target health and `https://mbop.midnightblueenterprises.com`.

```powershell
aws ecs update-service --region us-west-2 --cluster mbop-cluster1 --service mbop-web-service --task-definition mbop-web-task:<revision>
```

The live service intentionally uses only two public subnets:

```text
us-west-2a: subnet-0acbbc29cdf301200
us-west-2b: subnet-07558cd00060ff69d
```

Keep the ALB and ECS service on the same two public subnets unless a future
availability decision accepts the extra public IPv4 cost of more AZs.

## Deploy Scheduler Image

Build from the repo root:

```powershell
docker build -f Dockerfile.scheduler -t mbop-scheduler:<tag> .
```

Push to ECR, then register `mbop-scheduler-task` with:

```text
Container: mbop-scheduler
CPU: 512
Memory: 1024
Log group: /ecs/mbop-scheduler
```

Before changing schedule cadence, run `--list` smoke tests in ECS.

Current scheduler ECR repository:

```text
297464765814.dkr.ecr.us-west-2.amazonaws.com/mbop-scheduler
```

Push example:

```powershell
aws ecr get-login-password --region us-west-2 | docker login --username AWS --password-stdin 297464765814.dkr.ecr.us-west-2.amazonaws.com
docker tag mbop-scheduler:<tag> 297464765814.dkr.ecr.us-west-2.amazonaws.com/mbop-scheduler:<tag>
docker push 297464765814.dkr.ecr.us-west-2.amazonaws.com/mbop-scheduler:<tag>
```

Current ZFI-enabled schedules use digest-pinned `mbop-scheduler-task:4`. Some
legacy schedules still use `mbop-scheduler-task:1`, which is tag-based on
`mbop-scheduler:latest`; pushing `:latest` is therefore a production-affecting
change for those scheduled jobs. Prefer registering a new task definition
revision pinned to a digest when changing scheduler code; at minimum, run ECS
`--list` smoke tests and verify `/ecs/mbop-scheduler` logs before relying on
the new image.

## One-Off ECS Scheduler Task

Use the same VPC/subnet/security group pattern as `mbop-web-service`. Because there is no NAT Gateway, verify whether the task needs a public IP for outbound calls.

Command override example:

```json
["python", "run_all_syncs.py", "--group", "purchase-ingestion", "--list"]
```

After `--list` succeeds for every group, a safe real smoke test is:

```json
["python", "run_all_syncs.py", "--group", "purchase-ingestion"]
```

## On-Demand Sourcing From Web

The Sourcing page `Run Sourcing` button starts an ECS Fargate task in cloud
mode instead of local Python. The web API creates the `sourcing_runs` row and
launches:

```text
python integrations/run_sourcing_workflow.py --run-id <id> --run-type recent_sales|full_listings
```

Default target:

- Cluster: `mbop-cluster1`
- Task definition: `mbop-scheduler-task`
- Container: `mbop-scheduler`
- Subnets: `subnet-0acbbc29cdf301200`, `subnet-07558cd00060ff69d`
- Security group: `sg-0b05e7760083c5e31`
- CPU/memory override: `1024 / 4096`

Required web task role permissions:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "ecs:RunTask",
      "Resource": "arn:aws:ecs:us-west-2:297464765814:task-definition/mbop-scheduler-task:*"
    },
    {
      "Effect": "Allow",
      "Action": "ecs:TagResource",
      "Resource": "arn:aws:ecs:us-west-2:297464765814:task/mbop-cluster1/*"
    },
    {
      "Effect": "Allow",
      "Action": "iam:PassRole",
      "Resource": [
        "arn:aws:iam::297464765814:role/ecsTaskExecutionRole",
        "arn:aws:iam::297464765814:role/mbop-scheduler-task-role"
      ],
      "Condition": {
        "StringEquals": {
          "iam:PassedToService": "ecs-tasks.amazonaws.com"
        }
      }
    }
  ]
}
```

## Check Logs

Web logs: verify the current log group from `mbop-web-task:<revision>`.

Scheduler logs:

```powershell
aws logs tail /ecs/mbop-scheduler --region us-west-2 --since 2h --follow
```

Check recent failed ECS tasks:

```powershell
aws ecs list-tasks --region us-west-2 --cluster mbop-cluster1 --desired-status STOPPED
aws ecs describe-tasks --region us-west-2 --cluster mbop-cluster1 --tasks <task-arn>
```

## EasyPost Webhook

Production webhook:

```text
https://mbop.midnightblueenterprises.com/api/easypost/webhook
```

Operational notes:

- The ALB listener has a priority-10 unauthenticated path rule for
  `/api/easypost/webhook`.
- The route is POST-only; unauthenticated GET should return `405`.
- The EasyPost outbound header token and HMAC secret are stored in
  `/mbop/prod/easypost/webhook-token`.
- The route accepts EasyPost HMAC V2 headers, EasyPost raw-body
  `X-Hmac-Signature`, or the configured static outbound header
  `X-MBOP-Webhook-Token`.
- If EasyPost disables the webhook for repeated failures, first confirm the
  EasyPost webhook custom header still matches `/mbop/prod/easypost/webhook-token`,
  then run a smoke POST through the production domain before re-enabling it in
  EasyPost.
- If the secret name or ARN changes, register a new `mbop-web-task` revision and
  redeploy the web service.
- Keep scheduled EasyPost polling until real EasyPost-originated
  `tracker.updated` webhook deliveries have been observed updating Supabase
  shipment rows. Public route and smoke tests are complete; real carrier event
  delivery is the remaining proof point.

## Mutation Security

State-changing MBOP API routes require one of:

- Internal automation header `x-mbop-admin-token` or `Authorization: Bearer`
  matching `MBOP_ADMIN_API_TOKEN`.
- Same-origin browser request with `x-mbop-csrf: 1` and ALB Cognito identity
  headers.

Do not expose `MBOP_ADMIN_API_TOKEN` to browser code. The frontend sends only
the non-secret CSRF marker.

## Logout

The shared app shell links to `/api/logout`. Cognito app-client logout URLs must
include:

```text
https://mbop.midnightblueenterprises.com/
```

If logout redirects fail, verify the Cognito app client callback/logout URL
lists and the hosted UI domain recorded in `MBOP_AWS_DEPLOYMENT.md`.

## MBOP Google Login Allowlist

MBOP production auth is Google OAuth through Cognito and ALB authentication.
Google OAuth test users are not the authoritative MBOP access-control layer.
Access is enforced by the Cognito pre-signup Lambda
`mbop-cognito-pre-signup-allowlist`, which reads a comma-separated
`MBOP_ALLOWED_EMAILS` environment variable.

To replace the allowlist:

```powershell
.\scripts\update-cognito-allowlist.ps1 `
  -AllowedEmail "tim.znamenacek@gmail.com","person@example.com"
```

Always include every account that should keep access. The script updates the
Lambda environment and reattaches the Cognito pre-signup trigger.

To verify current Cognito users:

```powershell
aws cognito-idp list-users `
  --profile mbop-admin `
  --region us-west-2 `
  --user-pool-id us-west-2_IBxxtQ9xL
```

To remove an already-created user, disable or delete that Cognito user. The
pre-signup Lambda blocks new unlisted users, but it does not retroactively
remove existing sessions or existing Cognito users.

## CloudFront WAF Removal

The static homepage CloudFront distribution currently has AWS WAF web ACL
`CreatedByCloudFront-55bad07c` attached. This WAF protects only the static
homepage distribution `E2KKKB5MJ8CV3N`; MBOP app/API/webhook traffic routes to
the ALB at `mbop.midnightblueenterprises.com`, not through CloudFront.

The S3 homepage bucket is already public-read through S3 static website hosting,
with no OAC/OAI. Removing WAF does not materially increase risk to MBOP app data.
It only removes WAF filtering for public static homepage requests.

Direct API removal failed with:

```text
Distributions with a pricing plan subscription must have a web ACL resource.
```

The CloudFront console shows this distribution on the CloudFront security
protections Free plan (`$0/month`) with Core protections enabled. The word
"subscription" in the API error refers to the CloudFront security protections
plan state, not to the paid Business plan. Advanced DDoS protection is not
enabled. The console also says included WAF protections are available at no
additional charge, and Cost Explorer month-to-date does not show an AWS WAF
line item for these CloudFront included protections.

Keep these included protections enabled unless AWS later shows WAF charges or
the homepage intentionally no longer needs CloudFront security
metrics/filtering. If removal becomes necessary:

1. In the CloudFront console, open distribution `E2KKKB5MJ8CV3N`.
2. Open the Security / WAF protections area.
3. Use **Manage protections** to disable Core protections / AWS WAF protection
   for the distribution. The distribution can remain on the Free plan.
4. Disassociate web ACL `CreatedByCloudFront-55bad07c`.
5. Delete the web ACL after confirming it is no longer associated with any
   distribution.
6. Verify `www.midnightblueenterprises.com` serves the homepage and
   `mbop.midnightblueenterprises.com` still resolves to the ALB.

Expected savings are `$0/month` while the distribution remains on the
CloudFront Free plan with included Core protections. If a future bill shows a
separate AWS WAF line item, removing the web ACL would avoid roughly the
generic WAF baseline cost for one web ACL plus managed rule/request charges.

## Disable Schedules

Disable an EventBridge schedule before broad maintenance, Supabase IO incidents, or external API credential repair:

```powershell
aws scheduler update-schedule --region us-west-2 --name <schedule-name> --state DISABLED <existing-schedule-fields>
```

The AWS CLI requires the existing schedule fields when updating. In the console, open EventBridge Scheduler, select the schedule, and disable it.

## Rotate Google OAuth Secret

1. Create a new Google OAuth client secret in Google Cloud.
2. Update the Cognito Google IdP secret.
3. Test Cognito hosted UI login through the ALB-authenticated MBOP domain.
4. Delete the old Google secret after the new login path works.
5. Update docs only with rotation date/status, never with secret values.

## Rotate API Secrets

1. Create or update the value in AWS Secrets Manager.
2. Register a new ECS task definition revision if the secret ARN/name changed.
3. Restart affected ECS service or wait for the next scheduled task if only the value changed.
4. Run the smallest safe smoke test, preferably a `--list` or auth-only script.

## Rotate Amazon SP-API LWA Client Secret

Amazon requires LWA client secret rotation every 180 days. MBOP uses the
`Midnight Blue Operations Platform` application:

```text
amzn1.sp.solution.ca3b5022-fb9c-4112-8ce1-2affbabf8b31
```

If Amazon sends a rotation notice for another application, such as
`replen tracker2` / `amzn1.sp.solution.443c0a17-6bac-42bb-9bfe-408f59c02895`,
do not rotate MBOP credentials from that app unless production
`AMAZON_SP_API_CLIENT_ID` has been verified to belong to it.

Manual rotation is the preferred emergency path unless MBOP has already built
the SQS-based Application Management API workflow.

Programmatic rotation support exists for MBOP, but it still needs one Amazon
Developer Console registration step before the first use. The AWS SQS queue is:

```text
arn:aws:sqs:us-west-2:297464765814:mbop-amazon-lwa-rotation
```

Register that ARN in Developer Console / Notification Preferences /
`Application Client New Secret` for the MBOP application. Amazon documents that
the queue policy must allow AWS account `437568002678` to call
`sqs:GetQueueAttributes` and `sqs:SendMessage`; MBOP's setup helper applies
that policy:

```powershell
.\scripts\setup-amazon-lwa-rotation-queue.ps1
```

After the queue ARN is registered in Amazon, run:

```powershell
.\.venv\Scripts\python.exe integrations\amazon_rotate_lwa_secret.py --confirm
```

The script calls Amazon's grantless Application Management API, waits for the
new secret on SQS, updates `.env.local`, updates
`/mbop/prod/amazon-spapi/client-secret`, deletes the consumed SQS message, and
runs the auth smoke test. Calling rotation starts the seven-day old-secret
overlap.

1. In Seller Central, open Apps and Services / Develop Apps:

   ```text
   https://sellercentral.amazon.com/sellingpartner/developerconsole
   ```

2. Find application `Midnight Blue Operations Platform` /
   `amzn1.sp.solution.ca3b5022-fb9c-4112-8ce1-2affbabf8b31`.
3. In the LWA credentials column, choose the expiration alert / View.
4. Choose Rotate Secret and copy the new client secret into the password vault.
5. Update local `.env.local`, AWS Secrets Manager, and run an auth smoke test
   with the helper script:

   ```powershell
   .\scripts\update-amazon-lwa-client-secret.ps1
   ```

   The script prompts for the new secret without echoing it, updates
   `AMAZON_SP_API_CLIENT_SECRET` in `.env.local`, writes the production secret
   through AWS Secrets Manager, deletes its temporary secret file, and runs
   `integrations\amazon_test_connection.py --auth-only`.
6. Because the secret name/ARN remains the same, a new scheduler task definition
   is not required. Running tasks keep their existing environment, but future
   scheduler tasks will receive the new secret from Secrets Manager.
7. Run the smallest production scheduler smoke test that uses Amazon SP-API,
   such as `fba-inventory-daily --list` if only command wiring is needed, or a
   bounded one-off Amazon test task if credential validation must happen inside
   ECS.
8. Delete or revoke the old stored client secret after the seven-day overlap
    has passed and the new secret has been verified in production.

Do not commit the old or new LWA client secret. Do not print it in logs, shell
history, screenshots, or docs.

## Investigate Failed Scheduler Jobs

1. Check System Health for the latest `scheduler_runs` and `scheduler_run_jobs` record.
2. Check `/ecs/mbop-scheduler` for the failed task stream.
3. Confirm whether the failure is missing secret, external API auth, rate limit, Supabase connectivity, or code error.
4. If Supabase returns connection failures or 522/ECONNREFUSED, pause schedules and run only a tiny read before resuming.
5. For Keepa failures, check token balance and avoid overlapping Keepa jobs.
6. For Amazon SP-API failures, identify endpoint family and quota/retry messages.
7. For EasyPost failures, check webhook delivery, route auth, carrier responses,
   and 429 backoff logs.

## Retired Local Windows Tasks

AWS EventBridge Scheduler supersedes local Windows Task Scheduler jobs. The
latest local check found no matching `Amazon eBay Ops*` or `MBOP*` scheduled
tasks. If old tasks reappear on the workstation, remove them from an
Administrator PowerShell:

```powershell
Unregister-ScheduledTask -TaskName 'Amazon eBay Ops Sync AM' -Confirm:$false
Unregister-ScheduledTask -TaskName 'Amazon eBay Ops Sync PM' -Confirm:$false
```

Do not recreate local scheduled tasks unless explicitly designing a local
disaster-recovery fallback.

## Cost Checks

Use AWS Cost Explorer after enough data is available. Monitor:

- ALB
- Fargate web task
- Fargate scheduled tasks
- CloudWatch Logs
- Public IPv4
- CloudFront/S3 homepage
- AWS WAF only if Cost Explorer shows a separate line item for CloudFront
  security protections

Expected current AWS cost after scheduler migration, two-subnet ALB/ECS
networking, and duplicate-secret cleanup: roughly `$65-$72/month` while
CloudFront included WAF protections remain free. Expected total MBOP hosting
with Supabase: roughly `$90-$97/month`. Recheck Cost Explorer after the next
full billing cycle and only revisit WAF removal if an AWS WAF line item appears.
