param(
  [string]$Profile = "mbop-admin",
  [string]$Region = "us-west-2",
  [string]$Cluster = "mbop-cluster1",
  [string]$Service = "mbop-web-service",
  [string]$RepositoryUri = "297464765814.dkr.ecr.us-west-2.amazonaws.com/mbop-web",
  [string]$ContainerName = "mbop-web",
  [string]$ZfiPurchaseTaskDefinition = "",
  [string]$SchedulerTaskDefinition = "",
  [string]$SourcingTaskDefinition = "",
  [string]$MfReturnsTaskDefinition = "",
  [string]$InventoryPlanningTaskDefinition = "",
  [string]$DockerConfig = "",
  [switch]$SkipRegistryLogin,
  [switch]$AllowDirty,
  [switch]$NoWait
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

function Set-ContainerEnv($Container, [string]$Name, [string]$Value) {
  if (-not $Container.environment) {
    $Container | Add-Member -NotePropertyName environment -NotePropertyValue @()
  }

  $existing = $Container.environment | Where-Object { $_.name -eq $Name } | Select-Object -First 1
  if ($existing) {
    $existing.value = $Value
    return
  }

  $Container.environment += [pscustomobject]@{
    name = $Name
    value = $Value
  }
}

$repoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$webRoot = Join-Path $repoRoot "web"
Set-Location $repoRoot

$gitSha = (git rev-parse --short=12 HEAD).Trim()
$gitStatus = (git status --short | Out-String).Trim()
if ($gitStatus -and -not $AllowDirty) {
  throw "Working tree is dirty. Commit or stash changes before deploying, or rerun with -AllowDirty."
}

$timestamp = Get-Date -Format "yyyyMMddHHmmss"
$dirtySuffix = if ($gitStatus) { "-dirty-$timestamp" } else { "" }
$tag = "web-$gitSha$dirtySuffix"
$localImage = "mbop-web:$tag"
$remoteTaggedImage = "${RepositoryUri}:$tag"

Write-Host "Deploying MBOP web" -ForegroundColor Cyan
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
docker @dockerConfigArgs build `
  --build-arg MBOP_BUILD_SHA=$gitSha `
  -t $localImage `
  $webRoot
if ($LASTEXITCODE -ne 0) { throw "Docker build failed." }

Write-Host "Pushing Docker image to ECR..." -ForegroundColor Cyan
docker @dockerConfigArgs tag $localImage $remoteTaggedImage
if ($LASTEXITCODE -ne 0) { throw "Docker tag failed." }
docker @dockerConfigArgs push $remoteTaggedImage
if ($LASTEXITCODE -ne 0) { throw "Docker push failed." }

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

$serviceResponse = aws ecs describe-services `
  --profile $Profile `
  --region $Region `
  --cluster $Cluster `
  --services $Service `
  --output json | ConvertFrom-Json

$currentTaskDefinitionArn = $serviceResponse.services[0].taskDefinition
if (-not $currentTaskDefinitionArn) {
  throw "Could not resolve current task definition for service '$Service'."
}

$taskDefinition = aws ecs describe-task-definition `
  --profile $Profile `
  --region $Region `
  --task-definition $currentTaskDefinitionArn `
  --output json | ConvertFrom-Json

$newTaskDefinition = $taskDefinition.taskDefinition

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
  $newTaskDefinition.PSObject.Properties.Remove($property)
}

$container = $newTaskDefinition.containerDefinitions |
  Where-Object { $_.name -eq $ContainerName } |
  Select-Object -First 1

if (-not $container) {
  throw "Could not find container '$ContainerName' in task definition '$currentTaskDefinitionArn'."
}

$container.image = $pinnedImage
Set-ContainerEnv $container "CLOUD_DEPLOYMENT" "true"
Set-ContainerEnv $container "LOCAL_SYNC_ENABLED" "false"
Set-ContainerEnv $container "MBOP_BUILD_SHA" $gitSha
Set-ContainerEnv $container "NEXT_PUBLIC_MBOP_BUILD_SHA" $gitSha
if ($SourcingTaskDefinition) {
  if ($SourcingTaskDefinition -notmatch '^mbop-scheduler-task:[0-9]+$') {
    throw "SourcingTaskDefinition must be an immutable mbop-scheduler-task:<revision>."
  }
  Set-ContainerEnv $container "MBOP_SCHEDULER_TASK_DEFINITION" $SourcingTaskDefinition
}
if ($SchedulerTaskDefinition) {
  if ($SchedulerTaskDefinition -notmatch '^mbop-scheduler-task:[0-9]+$') {
    throw "SchedulerTaskDefinition must be an immutable mbop-scheduler-task:<revision>."
  }
  Set-ContainerEnv $container "MBOP_SCHEDULER_TASK_DEFINITION" $SchedulerTaskDefinition
  Set-ContainerEnv $container "MBOP_RECEIPT_TASK_DEFINITION" $SchedulerTaskDefinition
}
if ($ZfiPurchaseTaskDefinition) {
  if ($ZfiPurchaseTaskDefinition -notmatch '^mbop-scheduler-task:[0-9]+$') {
    throw "ZfiPurchaseTaskDefinition must be an immutable mbop-scheduler-task:<revision>."
  }
  Set-ContainerEnv $container "MBOP_ZFI_PURCHASE_TASK_DEFINITION" $ZfiPurchaseTaskDefinition
}
if ($MfReturnsTaskDefinition) {
  if ($MfReturnsTaskDefinition -notmatch '^mbop-scheduler-task:[0-9]+$') {
    throw "MfReturnsTaskDefinition must be an immutable mbop-scheduler-task:<revision>."
  }
  Set-ContainerEnv $container "MBOP_MF_RETURNS_TASK_DEFINITION" $MfReturnsTaskDefinition
}

if ($InventoryPlanningTaskDefinition) {
  if ($InventoryPlanningTaskDefinition -notmatch '^mbop-scheduler-task:[0-9]+$') {
    throw "InventoryPlanningTaskDefinition must be an immutable mbop-scheduler-task:<revision>."
  }
  Set-ContainerEnv $container "MBOP_INVENTORY_PLANNING_TASK_DEFINITION" $InventoryPlanningTaskDefinition
}

$taskFile = Join-Path ([System.IO.Path]::GetTempPath()) "mbop-web-task-$gitSha.json"
$newTaskDefinition | ConvertTo-Json -Depth 100 | Set-Content -LiteralPath $taskFile -Encoding ascii

Write-Host "Registering new ECS task definition..." -ForegroundColor Cyan
$registered = aws ecs register-task-definition `
  --profile $Profile `
  --region $Region `
  --cli-input-json "file://$taskFile" `
  --output json | ConvertFrom-Json

$newTaskDefinitionArn = $registered.taskDefinition.taskDefinitionArn
Write-Host "New task definition: $newTaskDefinitionArn" -ForegroundColor Green

Write-Host "Updating ECS service..." -ForegroundColor Cyan
aws ecs update-service `
  --profile $Profile `
  --region $Region `
  --cluster $Cluster `
  --service $Service `
  --task-definition $newTaskDefinitionArn `
  --output json | Out-Null

if ($NoWait) {
  Write-Host "Skipping ECS stability wait because -NoWait was supplied." -ForegroundColor Yellow
  Write-Host "Check rollout later with: .\scripts\aws-web-status.ps1" -ForegroundColor Yellow
} else {
  Write-Host "Waiting for ECS service to stabilize..." -ForegroundColor Cyan
  aws ecs wait services-stable `
    --profile $Profile `
    --region $Region `
    --cluster $Cluster `
    --services $Service
}

Write-Host ""
Write-Host "Deploy complete." -ForegroundColor Green
Write-Host "Live app: https://mbop.midnightblueenterprises.com"
Write-Host "Deployed SHA: $gitSha"
if ($NoWait) {
  Write-Host "Rollout may still be in progress." -ForegroundColor Yellow
}
