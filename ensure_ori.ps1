# Ensure OpenRouter credentials and free‑model enforcement
# ------------------------------------------------------------
# 1. Load the API key from an environment variable or a hidden local file.
#    The hidden file .openrouter_key should contain only the raw key (no quotes).
#    Keep it secret – it is NOT checked into version control.

$keyFile = "$PSScriptRoot\.openrouter_key"
if (-not $env:OPENROUTER_API_KEY) {
    if (Test-Path $keyFile) {
        $env:OPENROUTER_API_KEY = Get-Content -Raw $keyFile -ErrorAction Stop
        Write-Host "[ensure_ori] Loaded API key from $keyFile"
    } else {
        Write-Error "[ensure_ori] OPENROUTER_API_KEY not set and $keyFile not found. Create the file with your key or export the variable manually."
        exit 1
    }
}

# 2. Enforce free‑model usage via ORI_MODEL.
$env:ORI_MODEL = "openrouter/free"
Write-Host "[ensure_ori] ORI_MODEL set to $env:ORI_MODEL"

# 3. Run ori auth – this will encrypt the key for the current Windows user.
$oriPath = "$env:USERPROFILE\.local\bin\ori.exe"
if (-not (Test-Path $oriPath)) {
    Write-Error "[ensure_ori] ori executable not found at $oriPath"
    exit 1
}

Write-Host "[ensure_ori] Authenticating with OpenRouter…"
& $oriPath auth
if ($LASTEXITCODE -ne 0) {
    Write-Error "[ensure_ori] ori auth failed (exit code $LASTEXITCODE)"
    exit $LASTEXITCODE
}

# 4. Verify authentication.
Write-Host "[ensure_ori] Verifying authentication…"
& $oriPath whoami
if ($LASTEXITCODE -ne 0) {
    Write-Error "[ensure_ori] Authentication verification failed."
    exit $LASTEXITCODE
}

Write-Host "[ensure_ori] All checks passed. Ready to run Ori commands."
