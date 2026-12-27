param(
  [string]$Profile = "mbop-admin",
  [string]$Region = "us-west-2",
  [string]$RepositoryUri = "297464765814.dkr.ecr.us-west-2.amazonaws.com/mbop-scheduler",
  [string]$TaskDefinitionFamily = "mbop-scheduler-task",
  [string]$ContainerName = "mbop-scheduler",
  [string]$TaskRoleArn = "",
  [string]$BaseTaskDefinition = "",
  [string]$ScheduleNamePrefix = "mbop-",
  [switch]$EnableRoyalEmail,
  [string]$RoyalDownloadAllowedDomains = "",
  [string]$RoyalGraphTenantSecretId = "/mbop/prod/royal-graph-tenant-id",
  [string]$RoyalGraphClientSecretId = "/mbop/prod/royal-graph-client-id",
  [string]$RoyalGraphCredentialSecretId = "/mbop/prod/royal-graph-client-secret",
  [switch]$EnablePhase3,
  [switch]$EnableTradingEnrichment,
  [string]$FlipmineGoogleSheetId = "",
  [string]$DockerConfig = "",
  [switch]$SkipRegistryLogin,
  [switch]$AllowDirty
)

$ErrorActionPreference = "Stop"

# Optional isolated credentials for hosts whose desktop credential helper fails.
$dockerConfigArgs = @()
$dockerLoginCommand = "docker"
if ($DockerConfig) {
  $DockerConfig = (Resolve-Path -LiteralPath $DockerConfig).Path
  if ($DockerConfig -match '["&|<>^%!]') { throw "DockerConfig contains unsupported shell characters." }
  $dockerConfigArgs = @("--config", $DockerConfig)
  $dockerLoginCommand = "docker --config `"$DockerConfig`""
}

function Remove-TaskDefinitionRuntimeFields($TaskDefinition) {
  foreach ($property in @(
    "taskDefinitionArn",
    "revision",
    "status",
    "requiresAttributes",
    "compatibilities",
    "registeredAt",
    "registeredBy",
    "deregisteredAt"
  )) {
    $TaskDefinition.PSObject.Properties.Remove($property)
  }
}

$repoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $repoRoot

$gitSha = (git rev-parse --short=12 HEAD).Trim()
$gitStatus = (git status --short | Out-String).Trim()
if ($gitStatus -and -not $AllowDirty) {
  throw "Working tree is dirty. Commit or stash changes before deploying, or rerun with -AllowDirty."
}

$timestamp = Get-Date -Format "yyyyMMddHHmmss"
$dirtySuffix = if ($gitStatus) { "-dirty-$timestamp" } else { "" }
$tag = "scheduler-$gitSha$dirtySuffix"
$localImage = "mbop-scheduler:$tag"
$remoteTaggedImage = "${RepositoryUri}:$tag"

Write-Host "Deploying MBOP scheduler" -ForegroundColor Cyan
Write-Host "Git SHA: $gitSha"
Write-Host "Tag:     $tag"
Write-Host "Profile: $Profile"
Write-Host ""

aws sts get-caller-identity --profile $Profile --output json | Out-Null

Write-Host "Logging Docker into ECR..." -ForegroundColor Cyan
$registryHost = $RepositoryUri.Split("/")[0]
if ($SkipRegistryLogin) {
  if (-not $DockerConfig) { throw "SkipRegistryLogin requires an explicit DockerConfig with registry credentials." }
} else {
cmd.exe /c "aws ecr get-login-password --profile `"$Profile`" --region `"$Region`" | $dockerLoginCommand login --username AWS --password-stdin $registryHost"
if ($LASTEXITCODE -ne 0) {
  throw "Docker login to ECR failed."
}
}

Write-Host "Building Docker image..." -ForegroundColor Cyan
docker @dockerConfigArgs build -f Dockerfile.scheduler -t $localImage .
if ($LASTEXITCODE -ne 0) { throw "Scheduler image build failed." }

Write-Host "Pushing Docker image to ECR..." -ForegroundColor Cyan
docker @dockerConfigArgs tag $localImage $remoteTaggedImage
if ($LASTEXITCODE -ne 0) { throw "Scheduler image tag failed." }
docker @dockerConfigArgs push $remoteTaggedImage
if ($LASTEXITCODE -ne 0) { throw "Scheduler image push failed." }

$repositoryName = ($RepositoryUri.Split("/") | Select-Object -Last 1)
$imageDigest = (aws ecr describe-images `
  --profile $Profile `
  --region $Region `
  --repository-name $repositoryName `
  --image-ids imageTag=$tag `
  --query "imageDetails[0].imageDigest" `
  --output text).Trim()

if (-not $imageDigest -or $imageDigest -eq "None") {
  throw "Could not resolve ECR image digest for tag '$tag'."
}

$pinnedImage = "$RepositoryUri@$imageDigest"
Write-Host "Pinned image: $pinnedImage" -ForegroundColor Green

if (-not $BaseTaskDefinition) { $BaseTaskDefinition = $TaskDefinitionFamily }
$taskDefinition = aws ecs describe-task-definition `
  --profile $Profile `
  --region $Region `
  --task-definition $BaseTaskDefinition `
  --output json | ConvertFrom-Json

$newTaskDefinition = $taskDefinition.taskDefinition
Remove-TaskDefinitionRuntimeFields $newTaskDefinition
if ($TaskRoleArn) {
  if ($newTaskDefinition.PSObject.Properties.Name -contains "taskRoleArn") {
    $newTaskDefinition.taskRoleArn = $TaskRoleArn
  } else {
    $newTaskDefinition | Add-Member -NotePropertyName taskRoleArn -NotePropertyValue $TaskRoleArn
  }
}

$container = $newTaskDefinition.containerDefinitions |
  Where-Object { $_.name -eq $ContainerName } |
  Select-Object -First 1

if (-not $container) {
  throw "Could not find container '$ContainerName' in task definition '$TaskDefinitionFamily'."
}

$container.image = $pinnedImage
if ($EnableTradingEnrichment) {
  $container.environment = @($container.environment | Where-Object { $_.name -ne 'MBOP_EBAY_TRADING_ENRICHMENT' }) + @(
    [pscustomobject]@{ name = 'MBOP_EBAY_TRADING_ENRICHMENT'; value = 'true' }
  )
}
if ($FlipmineGoogleSheetId) {
  $container.environment = @($container.environment | Where-Object { $_.name -ne "FLIPMINE_GOOGLE_SHEET_ID" }) + @(
    [pscustomobject]@{ name = "FLIPMINE_GOOGLE_SHEET_ID"; value = $FlipmineGoogleSheetId }
  )
}
if ($EnablePhase3) {
  $container.environment = @($container.environment | Where-Object { $_.name -ne "MBOP_SOURCING_PHASE3" }) + @(
    [pscustomobject]@{ name = "MBOP_SOURCING_PHASE3"; value = "1" }
  )
}
if ($EnableRoyalEmail) {
  if (-not ($container.PSObject.Properties.Name -contains "secrets")) {
    $container | Add-Member -NotePropertyName secrets -NotePropertyValue @()
  }
  $secretMap = @{
    ROYAL_GRAPH_TENANT_ID = $RoyalGraphTenantSecretId
    ROYAL_GRAPH_CLIENT_ID = $RoyalGraphClientSecretId
    ROYAL_GRAPH_CLIENT_SECRET = $RoyalGraphCredentialSecretId
  }
  foreach ($entry in $secretMap.GetEnumerator()) {
    $arn = (aws secretsmanager describe-secret --profile $Profile --region $Region --secret-id $entry.Value --query ARN --output text).Trim()
    if (-not $arn -or $arn -eq "None") { throw "Missing Royal Graph secret: $($entry.Value)" }
    $container.secrets = @($container.secrets | Where-Object { $_.name -ne $entry.Key }) + @(
      [pscustomobject]@{ name = $entry.Key; valueFrom = $arn }
    )
  }
  $container.environment = @($container.environment | Where-Object { $_.name -notin @("ROYAL_GRAPH_MAILBOX", "ROYAL_DOWNLOAD_ALLOWED_DOMAINS") }) + @(
    [pscustomobject]@{ name = "ROYAL_GRAPH_MAILBOX"; value = "tim@midnightbe.com" },
    [pscustomobject]@{ name = "ROYAL_DOWNLOAD_ALLOWED_DOMAINS"; value = $RoyalDownloadAllowedDomains }
  )
}

$taskFile = Join-Path ([System.IO.Path]::GetTempPath()) "mbop-scheduler-task-$tag.json"
$newTaskDefinition | ConvertTo-Json -Depth 100 | Set-Content -LiteralPath $taskFile -Encoding ascii

Write-Host "Registering new ECS task definition..." -ForegroundColor Cyan
$registered = aws ecs register-task-definition `
  --profile $Profile `
  --region $Region `
  --cli-input-json "file://$taskFile" `
  --output json | ConvertFrom-Json

$newTaskDefinitionArn = $registered.taskDefinition.taskDefinitionArn

Write-Host "Updating EventBridge schedules to the new scheduler revision..." -ForegroundColor Cyan
& (Join-Path $PSScriptRoot "update-scheduler-schedules.ps1") `
  -Profile $Profile `
  -Region $Region `
  -TaskDefinitionArn $newTaskDefinitionArn `
  -ScheduleNamePrefix $ScheduleNamePrefix
if ($LASTEXITCODE -ne 0) {
  throw "EventBridge schedule revision update failed."
}

Write-Host ""
Write-Host "Scheduler deploy complete." -ForegroundColor Green
Write-Host "Task definition: $newTaskDefinitionArn"
Write-Host "Image:           $pinnedImage"
