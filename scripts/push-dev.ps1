param(
    [string]$TargetRef = "HEAD",
    [switch]$AutoConfirm
)

$ErrorActionPreference = "Stop"

git rev-parse --is-inside-work-tree | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw "Not inside a Git repository."
}

$targetSha = (git rev-parse --verify "$TargetRef^{commit}" 2>$null).Trim()
if ($LASTEXITCODE -ne 0 -or -not $targetSha) {
    throw "Could not resolve TargetRef '$TargetRef' to a commit."
}

git merge-base --is-ancestor $targetSha dev
if ($LASTEXITCODE -ne 0) {
    throw "Target commit '$targetSha' is not on the local 'dev' branch. Merge your feature branch into 'dev' (--no-ff) before pushing."
}

git fetch origin dev --quiet
if ($LASTEXITCODE -ne 0) {
    throw "Failed to fetch origin/dev."
}

git merge-base --is-ancestor origin/dev $targetSha
if ($LASTEXITCODE -ne 0) {
    throw "origin/dev is not an ancestor of '$targetSha'. Pull or rebase safely before pushing."
}

$queuedCommits = git log --oneline "origin/dev..$targetSha"
if (-not $queuedCommits) {
    Write-Host "Nothing to push: '$targetSha' is already on origin/dev."
    exit 0
}

Write-Host "Commits to push to origin/dev (target: $targetSha):" -ForegroundColor Cyan
$queuedCommits | ForEach-Object { Write-Host "  $_" }

if (-not $AutoConfirm) {
    $answer = Read-Host "Push this target commit to origin/dev? [y/N]"
    if ($answer -notin @("y", "Y", "yes", "YES")) {
        Write-Host "Push cancelled."
        exit 0
    }
}

git push origin "${targetSha}:refs/heads/dev"
if ($LASTEXITCODE -ne 0) {
    throw "Push to origin/dev failed."
}

Write-Host "Pushed $targetSha to origin/dev." -ForegroundColor Green
