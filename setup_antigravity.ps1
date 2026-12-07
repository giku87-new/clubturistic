## PowerShell script to configure Antigravity
# ------------------------------------------------------------
# 1. Kill any running Antigravity process
Get-Process -Name Antigravity -ErrorAction SilentlyContinue | Stop-Process -Force

# 2. Install the Antigravity UI plugin from the marketplace
& "$env:USERPROFILE\.gemini\bin\agy.exe" plugins install "antigravity-plugins-official/plugin/antigravity-ui@marketplace"

# 3. Enable the UI plugin (install puts it disabled by default)
& "$env:USERPROFILE\.gemini\bin\agy.exe" plugins enable antigravity-ui

# 4. Verify installation (JSON output filtered for the UI plugin)
$plugins = & "$env:USERPROFILE\.gemini\bin\agy.exe" plugins list --json | ConvertFrom-Json
$uiPlugin = $plugins | Where-Object { $_.name -eq "antigravity-ui" }
Write-Host "\n=== Antigravity UI plugin status ==="
$uiPlugin | Format-Table -AutoSize

# 5. Show wrapper configuration (should point to auto_coordinator_v4)
$wrapperConfigPath = "$env:USERPROFILE\.gemini\antigravity\config\wrapper_config.json"
Write-Host "\n=== wrapper_config.json content ==="
Get-Content $wrapperConfigPath -Raw | Write-Host

# 6. (Optional) Launch Antigravity UI – comment out if you prefer to start manually
# & "$env:USERPROFILE\.gemini\bin\agy.exe"

# End of script
