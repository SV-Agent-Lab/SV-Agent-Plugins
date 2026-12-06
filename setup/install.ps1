# SV-Agent one-click setup bootstrap for Windows (for machines that have no Python yet).
# ASCII only on purpose: Windows PowerShell 5.1 reads BOM-less .ps1 files in the ANSI code page.
#
# 1. Downloads uv 0.13.13 (pinned, SHA-256 checked against the official GitHub release digest) into <Root>\tools\uv-0.13.13
# 2. Runs setup\install.py with a uv-managed Python 3.13 (uv downloads it if needed)
#
# Usage:
#   powershell -ExecutionPolicy Bypass -File setup\install.ps1 -Plan
#   powershell -ExecutionPolicy Bypass -File setup\install.ps1 -Yes [-Root D:\sv-agent] [-Signature name] [-Gpu auto|cuda|cpu]
param(
  [string]$Root = (Join-Path $env:USERPROFILE ".sv-agent"),
  [switch]$Plan,
  [switch]$Yes,
  [string]$Signature = "",
  [string]$Gpu = "auto",
  [string]$Only = ""
)
$ErrorActionPreference = "Stop"
$UvVersion = "0.13.13"
$UvUrl = "https://github.com/astral-sh/uv/releases/download/$UvVersion/uv-x86_64-pc-windows-msvc.zip"
$UvSha = "b656d0fee47bfac6d2656743c74131b248aaadcfa7359fa0b0c05b07d8ed576a"
$UvDir = Join-Path $Root "tools\uv-$UvVersion"
$Uv = Join-Path $UvDir "uv.exe"

if (-not (Test-Path $Uv)) {
  New-Item -ItemType Directory -Force -Path $UvDir | Out-Null
  $Zip = Join-Path $UvDir "uv.zip.part"
  Write-Host "Downloading uv $UvVersion from GitHub ..."
  [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
  Invoke-WebRequest -UseBasicParsing -Uri $UvUrl -OutFile $Zip
  $Got = (Get-FileHash -Algorithm SHA256 -Path $Zip).Hash.ToLower()
  if ($Got -ne $UvSha) {
    Rename-Item -Path $Zip -NewName "uv.zip.bad-checksum"
    throw "uv download checksum mismatch: $Got (expected $UvSha). Nothing was installed."
  }
  $Final = Join-Path $UvDir "uv.zip"
  Move-Item -Path $Zip -Destination $Final -Force
  Expand-Archive -Path $Final -DestinationPath $UvDir -Force
  Remove-Item -Path $Final
  if (-not (Test-Path $Uv)) {
    $Found = Get-ChildItem -Path $UvDir -Recurse -Filter "uv.exe" | Select-Object -First 1
    if ($null -eq $Found) { throw "uv.exe not found after unzip in $UvDir" }
    $Uv = $Found.FullName
  }
}

$Here = Split-Path -Parent $MyInvocation.MyCommand.Path
$Installer = Join-Path $Here "install.py"
if (-not $env:UV_CACHE_DIR) { $env:UV_CACHE_DIR = Join-Path $Root "cache\uv" }
$env:SV_AGENT_UV = $Uv
$env:PYTHONIOENCODING = "utf-8"

$Args2 = @("run", "--no-project", "--python", "3.13", $Installer, "--root", $Root, "--gpu", $Gpu)
if ($Plan) { $Args2 += "--plan" }
if ($Yes) { $Args2 += "--yes" }
if ($Signature -ne "") { $Args2 += @("--signature", $Signature) }
if ($Only -ne "") { $Args2 += @("--only", $Only) }
& $Uv @Args2
exit $LASTEXITCODE
