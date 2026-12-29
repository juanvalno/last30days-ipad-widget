$ErrorActionPreference = "Stop"

$repoDir = Split-Path -Parent $PSScriptRoot
$siteDir = Join-Path $repoDir "site"
$tmpDir = Join-Path $env:TEMP "last30days-gh-pages-deploy"

$env:PATH = "C:\Program Files\Go\bin;$env:LOCALAPPDATA\Programs\Python\Python312\Scripts;$env:USERPROFILE\go\bin;$env:USERPROFILE\.local\bin;" + $env:PATH
$env:LAST30DAYS_SCRIPT = "$env:USERPROFILE\.gemini\config\plugins\last30days\skills\last30days\scripts\last30days.py"
$env:FROM_BROWSER = "off"
$env:LAST30DAYS_NO_STAR_PROMPT = "1"

$python = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
if (-not (Test-Path $python)) { $python = "python" }

Write-Host "Building multi-topic last30days feeds..."
& $python (Join-Path $PSScriptRoot "build_feed.py")
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

if (Test-Path $tmpDir) { Remove-Item $tmpDir -Recurse -Force }
New-Item -ItemType Directory -Path $tmpDir -Force | Out-Null
Copy-Item -Path (Join-Path $siteDir "*") -Destination $tmpDir -Recurse -Force
New-Item -ItemType File -Path (Join-Path $tmpDir ".nojekyll") -Force | Out-Null

git -C $tmpDir init -b gh-pages | Out-Null
git -C $tmpDir add .
git -C $tmpDir commit -m ("Update news feed " + (Get-Date -Format "yyyy-MM-dd HH:mm")) | Out-Null
git -C $tmpDir remote add origin "https://github.com/juanvalno/last30days-ipad-widget.git"
git -C $tmpDir push -u origin gh-pages --force
Remove-Item $tmpDir -Recurse -Force -ErrorAction SilentlyContinue

Write-Host "Published to https://juanvalno.github.io/last30days-ipad-widget/"
