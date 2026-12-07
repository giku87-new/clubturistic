# Auto‑setup script for Flask endpoint, pytest, and Ori codex harness
# Enforce free OpenRouter model
$env:ORI_MODEL = "openrouter/free"
if ($env:ORI_MODEL -ne "openrouter/free") { Write-Error "ORI_MODEL must be 'openrouter/free' – aborting."; exit 1 }

# 1️⃣ Ensure Python is installed
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host "Python not found – downloading installer..."
    $installer = "$env:TEMP\python-installer.exe"
    Invoke-WebRequest -Uri "https://www.python.org/ftp/python/3.12.5/python-3.12.5-amd64.exe" -OutFile $installer
    Write-Host "Running silent installer..."
    Start-Process -FilePath $installer -ArgumentList "/quiet InstallAllUsers=1 PrependPath=1 Include_test=0" -Wait
} else {
    Write-Host "Python already installed: $(python --version)"
}

# 2️⃣ Upgrade pip and install required packages
python -m pip install --upgrade pip
pip install flask pytest requests

# 3️⃣ Export OpenRouter API key from local .openrouter_key file if not already set
if (-not $env:OPENROUTER_API_KEY -and (Test-Path ".openrouter_key")) {
    $env:OPENROUTER_API_KEY = (Get-Content ".openrouter_key" -Raw).Trim()
}

# 4️⃣ Set up Ori harness for the Codex agent (free router)
& "$env:USERPROFILE\.local\bin\ori.exe" harness setup codex --model openrouter/free

# 5️⃣ Create tasks.yaml if it does not exist
$tasksPath = Join-Path (Get-Location) "tasks.yaml"
if (-not (Test-Path $tasksPath)) {
    @"
- id: 001
  description: >-
    Add a Flask endpoint `/hello` that returns JSON {"msg":"Hello, world!"}
  type: code_gen
- id: 002
  description: >-
    Write a pytest for the `/hello` endpoint covering a successful response.
  type: test_write
"@ | Set-Content -Path $tasksPath -Encoding utf8
    Write-Host "Created tasks.yaml"
} else {
    Write-Host "tasks.yaml already exists"
}

# 6️⃣ Run the Codex agent with the tasks prompt (skip if files already exist)
$helloPath = "hello_flask.py"
$testPath = "test_hello.py"
if (-not (Test-Path $helloPath) -or -not (Test-Path $testPath)) {
    $prompt = Get-Content -Path $tasksPath -Raw
    & "$env:USERPROFILE\.local\bin\ori.exe" codex -p $prompt --model openrouter/free
} else {
    Write-Host "Flask app and pytest already exist – skipping Codex generation."
}

# 7️⃣ Start Flask server in background
Write-Host "Starting Flask server..."
$flaskProc = Start-Process -FilePath python -ArgumentList "hello_flask.py" -PassThru
# Give the server a moment to start
Start-Sleep -Seconds 5

# 8️⃣ Run pytest (using python -m pytest to avoid PATH issues)
Write-Host "Running pytest..."
python -m pytest test_hello.py

# 9️⃣ Stop Flask server
Write-Host "Stopping Flask server..."
if ($flaskProc -and !$flaskProc.HasExited) { Stop-Process -Id $flaskProc.Id }

Write-Host "✅ All steps completed successfully"
