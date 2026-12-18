<#
  Romania Geodesy Skills installer (Windows).
  Links every skill into the agents' skill folders (directory junctions, no copies),
  downloads the official ROMGEO grid outside the repository and sets ROMGEO_GRID.

  powershell -ExecutionPolicy Bypass -File .\install.ps1 [-CreateVenv | -Python <python.exe>] [-SkipGrid]
  powershell -ExecutionPolicy Bypass -File .\install.ps1 -Uninstall

  -CreateVenv  creates %LOCALAPPDATA%\romgeo\.venv (uses uv if present, else py -3)
#>
param([string]$Python = "", [switch]$CreateVenv, [switch]$SkipGrid, [switch]$Uninstall)

$ErrorActionPreference = "Stop"
$repo   = Split-Path -Parent $MyInvocation.MyCommand.Path
$skills = Get-ChildItem (Join-Path $repo "skills") -Directory
$targets = @(
  "$env:USERPROFILE\.claude\skills",              # Claude Code
  "$env:USERPROFILE\.agents\skills",              # shared Agent Skills folder
  "$env:USERPROFILE\.codex\skills",               # Codex
  "$env:USERPROFILE\.gemini\antigravity\skills"   # Antigravity
)

foreach ($t in $targets) {
  if (-not (Test-Path (Split-Path $t -Parent))) { Write-Host "skip (agent not installed): $t"; continue }
  New-Item -ItemType Directory -Force $t | Out-Null
  foreach ($s in $skills) {
    $link = Join-Path $t $s.Name
    if (Test-Path $link) {
      $item = Get-Item $link -Force
      if ($item.LinkType -eq "Junction") { $item.Delete() }
      else { Write-Warning "exists and is not a junction, left untouched: $link"; continue }
    }
    if (-not $Uninstall) { New-Item -ItemType Junction -Path $link -Target $s.FullName | Out-Null }
  }
  Write-Host ("{0} {1} skills: {2}" -f $(if ($Uninstall) {"removed"} else {"linked"}), $skills.Count, $t)
}
if ($Uninstall) { return }

$gdir = "$env:LOCALAPPDATA\romgeo"
$grid = Join-Path $gdir "rom_grid3d_25.09.spg"
if (-not $SkipGrid) {
  New-Item -ItemType Directory -Force $gdir | Out-Null
  if (-not (Test-Path $grid)) {
    Invoke-WebRequest -UseBasicParsing -OutFile $grid `
      -Uri "https://github.com/cartografie-ro/romgeo-grid/raw/main/grids/25.09/rom_grid3d_25.09.spg"
  }
  [Environment]::SetEnvironmentVariable("ROMGEO_GRID", $grid, "User")
  Write-Host "ROMGEO grid: $grid (user variable ROMGEO_GRID set; restart terminals/agents)"
}

$uv = Get-Command uv -ErrorAction SilentlyContinue
if ($CreateVenv) {
  $venv = "$gdir\.venv"
  if (-not (Test-Path "$venv\Scripts\python.exe")) {
    if ($uv) { & uv venv $venv --python 3.12 } else { & py -3 -m venv $venv }
  }
  $Python = "$venv\Scripts\python.exe"
}
if ($Python) {
  $pkgs = @("romgeo", "numba", "numpy", "pyproj", "shapely", "pyshp", "pyyaml", "pytest")
  if ($uv) { & uv pip install --python $Python @pkgs } else { & $Python -m pip install --upgrade @pkgs }
  $env:ROMGEO_GRID = $grid
  & $Python (Join-Path $repo "skills\ro-coordinates-datums\scripts\ro_transform.py") --selftest
  Write-Host "Python for the skill scripts: $Python"
}
