# Royal Electronics email ingestion

MBOP polls only `tim@midnightbe.com` for messages from `sales@royalelec.com` and
`gp@royalelec.com`. It reads `.xlsx`, `.xls`, and `.csv` attachments or HTTPS
download links whose host is explicitly configured. It never sends mail.
Normal polling selects only the newest full catalog from current messages, ranked
by supplier filename date and then message time. Holiday greetings and sale-only
sheets are not catalogs. A newer failed workbook never falls back to an older list;
a failed latest validation is eligible for one retry under a new parser version.
Royal's Dec. 23 and 24 layouts rearranged the order quantity and availability:
the parser maps recognized header aliases independent of column positions
and searches the first eight rows of approved full-catalog tabs. A duplicate
Qty header is only accepted when literal same-row subtotal formulas prove which
quantity is the order input; missing, contradictory and ambiguous data fields
are rejected. The parser retains full-list context and source date verification. For linked files with opaque filenames the
title date is anchored to the received timestamp, and conflicting dates fail.

The job validates the file with the existing Royal parser, records a message
checkpoint and SHA-256, imports through `wholesale_apply_import`, queues only new
or stale identities for Amazon matching, and requests cached evaluation for
already matched products. Failures retry with bounded backoff. Permanent failures
appear in the MBOP notification bell and Wholesale **Import history**.

## One-time Microsoft setup

1. Create a Microsoft Entra application for this integration.
2. Add Microsoft Graph **Application** permission `Mail.Read` and grant admin
   consent. Do not add `Mail.Send`, delegated permissions, or broader write
   permissions.
3. Restrict the app to `tim@midnightbe.com` with Exchange Online application
   access policy (or the current Exchange Application RBAC equivalent), then run
   `Test-ApplicationAccessPolicy` for that mailbox and for an unrelated mailbox.
4. Create a client secret and put the tenant ID, client ID, and client secret in
   AWS Secrets Manager. The scheduler task exposes them as
   `ROYAL_GRAPH_TENANT_ID`, `ROYAL_GRAPH_CLIENT_ID`, and
   `ROYAL_GRAPH_CLIENT_SECRET`.
5. Set `ROYAL_GRAPH_MAILBOX=tim@midnightbe.com`. Set
   `ROYAL_DOWNLOAD_ALLOWED_DOMAINS` to a comma-separated allowlist of the Royal
   download host names observed in a real supplier message. On Dec. 25 a real
Royal newsletter link was confirmed to redirect from
`jorcgzlab.cc.rs6.net` to `files.constantcontact.com`; only explicitly labeled
catalog links should be downloaded. The Royal sender domain and these exact
observed third-party hosts can be configured without authorizing arbitrary
Constant Contact or tracking domains. Redirects are checked
   against the same list and URLs are never stored.

Suggested Exchange Online policy sequence (run by the Microsoft 365 admin after
creating a mail-enabled security group containing only the MBOP mailbox):

```powershell
Connect-ExchangeOnline
New-ApplicationAccessPolicy -AppId <entra-client-id> -PolicyScopeGroupId <scope-group-address> -AccessRight RestrictAccess -Description "MBOP Royal price-list reader"
Test-ApplicationAccessPolicy -Identity tim@midnightbe.com -AppId <entra-client-id>
Test-ApplicationAccessPolicy -Identity <unrelated-mailbox> -AppId <entra-client-id>
```

The first test must return `Granted`; the unrelated mailbox test must return
`Denied`.

## Database and deployment

Apply `supabase/migrations/20261004033000_mbop_royal_email_ingestion.sql` through
the canonical MBOP migration workflow. Build and deploy the scheduler and web
images, then configure the EventBridge schedule:

```powershell
.\scripts\aws-login.ps1
supabase migration list
supabase db push
.\scripts\deploy-scheduler.ps1 -EnableRoyalEmail -RoyalDownloadAllowedDomains "royalelec.com,jorcgzlab.cc.rs6.net,files.constantcontact.com" -TaskRoleArn arn:aws:iam::297464765814:role/mbop-scheduler-task-role
.\scripts\configure-royal-wholesale-schedule.ps1 -TaskDefinitionArn <new-task-definition-arn>
.\scripts\deploy-web.ps1
.\scripts\aws-web-status.ps1
```

The schedule runs `python run_all_syncs.py --group wholesale-email-ingestion`
every 15 minutes. That group has a Supabase distributed lock, so overlapping
schedule invocations cannot mutate the wholesale workflow concurrently.

The group shares matching capacity across active import runs, reuses fresh
identity matches, hydrates previously unseen selected ASINs through a bounded
missing-only Keepa lookup, fills missing exact Product Fees price points, and
evaluates requested opportunities. Import History reports matching and
evaluation progress. `--reprocess-effective-date` replays a retained source
through a newer parser as an append-only same-date revision; an exact retry of
that parser version remains idempotent.

## Controlled validation

Forward or place one known Royal message in the scoped inbox. Run one ECS task
with the wholesale group, then verify:

- the email checkpoint contains sender, received time, source type, SHA-256,
  effective date, and import ID;
- `/wholesale` shows the import and its row count;
- replaying the same task records no duplicate observations;
- a deliberately invalid test file produces one deduplicated notification;
- the scheduler remains successful on the following idle run.

Never paste a signed download URL, Graph token, client secret, or attachment body
into logs or database fields.

### December 25, 2026 recovery

The supplier's Dec. 24 attachment had a repeated Qty header, with the first Qty
being order entry and the other being available stock. Dec. 23 rearranged the
same data with the Exclusive unit-price label. The flexible parser (royal-v5)
recognizes known aliases, finds the header within eight rows, validates full-list
context and requires same-row subtotal formula evidence for repeated Qty labels.
It never evaluates spreadsheet formulas or treats the order quantity as stock.
The latest Dec. 24 workbook dry-run accepted 1,087 new-condition products, excluded
one used row, and reported zero invalid rows (20 identifier warnings); Dec. 23
was tested only, never imported. 30 focused parser and email ingestion tests passed.

Production recovery executed with the normal distributed-lock Royal group through
the existing AWS roles and network. At 11:19:30 a.m. Pacific on Dec. 25 the
Dec. 24 catalog completed, creating 1,087 observations, 33 new supplier identities
and 1,054 existing-identity observations; zero validation errors. The initial
Royal-only v4 overlay used latest scheduler revision 210 as its base and emitted
revision 211. Its group exited 0. The flexible v5 parser then dry-ran successfully
against both actual attachments and was deployed as a one-file overlay on 211;
only the existing `mbop-wholesale-email-ingestion` schedule was retargeted to 212,
still enabled at rate(15 minutes). Other scheduler targets were unchanged, and the
completed Dec. 24 import was preserved rather than replayed. The configured
third-party link hosts are the exact Royal campaign redirect and file host
verified from a real supplier email with a header-only request; the older linked
promo itself was not downloaded or imported. No IAM, credentials or quotas changed.

Future full-scheduler builds should incorporate this source revision and preserve
the Royal link allowlist shown above. If using `-EnableRoyalEmail`, specify the
verified domains explicitly; do not clear the allowlist or broaden it to all
Constant Contact or arbitrary file-sharing domains. The normal Royal 15-minute
checks process up to 50 targeted matches and 100 pending evaluations per run,
subject to existing API budgets. Never force repeated opportunistic runs to
drain the backlog at the expense of the regular quotas.

The follow-on selected-eligibility correction described in
[Wholesale Phase 2](WHOLESALE_PHASE2.md) superseded 212 with revision 213 on the
same Royal schedule. The flexible parser and successful import remain intact.
