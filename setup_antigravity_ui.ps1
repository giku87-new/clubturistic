# ------------------------------------------------------------
# Antigravity – one‑click setup (UI plugin + wrapper verification)
# ------------------------------------------------------------

# 1️⃣ Kill any running Antigravity process (quietly)
Get-Process -Name Antigravity -ErrorAction SilentlyContinue | Stop-Process -Force

# 2️⃣ Install the UI plugin from the marketplace (correct identifier)
& "$env:USERPROFILE\.gemini\bin\agy.exe" plugins install "antigravity-ui@marketplace"

# 3️⃣ Enable the UI plugin (install leaves it disabled)
& "$env:USERPROFILE\.gemini\bin\agy.exe" plugins enable antigravity-ui

# 4️⃣ Verify UI plugin is installed & enabled
$plugins = & "$env:USERPROFILE\.gemini\bin\agy.exe" plugins list --json | ConvertFrom-Json
$ui = $plugins | Where-Object { $_.name -eq "antigravity-ui" }
Write-Host "`n=== Antigravity UI plugin status ==="
$ui | Format-Table -AutoSize

# 5️⃣ Show wrapper configuration (should point to auto_coordinator_v4)
$wrapperPath = "$env:USERPROFILE\.gemini\antigravity\config\wrapper_config.json"
Write-Host "`n=== wrapper_config.json content ==="
Get-Content $wrapperPath -Raw | Write-Host

# 6️⃣ (Optional) Launch Antigravity UI – comment out if you prefer manual start
# & "$env:USERPROFILE\.gemini\bin\agy.exe"
