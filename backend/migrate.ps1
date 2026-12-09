param(
    [Parameter(Mandatory = $true)]
    [ValidateNotNullOrEmpty()]
    [string]$Message
)

$ErrorActionPreference = "Stop"
$repositoryRoot = Split-Path -Parent $PSScriptRoot
$versionsDirectory = Join-Path $PSScriptRoot "migrations\versions"
$existingRevisions = @(
    Get-ChildItem -Path $versionsDirectory -Filter "*.py" |
        ForEach-Object { $_.Name }
)

Push-Location $repositoryRoot
try {
    & docker compose run --rm --entrypoint python backend -m alembic revision --autogenerate -m $Message
    if ($LASTEXITCODE -ne 0) {
        throw "Alembic revision generation failed."
    }

    $newRevisions = @(
        Get-ChildItem -Path $versionsDirectory -Filter "*.py" |
            Where-Object { $existingRevisions -notcontains $_.Name }
    )
    if ($newRevisions.Count -ne 1) {
        throw "Expected one new migration, found $($newRevisions.Count). Inspect migrations\versions before continuing."
    }

    Write-Host "Review the generated migration: $($newRevisions[0].FullName)"
    $confirmation = Read-Host "Type APPLY after reviewing the migration to upgrade the database"
    if ($confirmation -cne "APPLY") {
        Write-Host "Migration generated but not applied."
        return
    }

    & docker compose run --rm --entrypoint python backend -m alembic upgrade head
    if ($LASTEXITCODE -ne 0) {
        throw "Alembic upgrade failed."
    }

    & docker compose run --rm --entrypoint python backend -m alembic current
    if ($LASTEXITCODE -ne 0) {
        throw "Alembic current verification failed."
    }
}
finally {
    Pop-Location
}
