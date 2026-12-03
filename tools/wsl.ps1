<#
.SYNOPSIS
  Run a command inside the WSL2 distro used for Laptux development, with the
  repository root as the working directory.

.DESCRIPTION
  Laptux is a Linux application. On Windows hosts the code is edited from
  Windows (for example by Claude Code started from Orca), but every Linux
  command - tests, lint, typecheck, package builds, the demo GUI - runs inside
  WSL2 through this wrapper. The path is computed from this script's location,
  so it works in every git worktree.

  Compatible with Windows PowerShell 5.1 and PowerShell 7.

.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 make test

.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 uname -s

.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1
  (no arguments: opens an interactive shell in the repository)

.NOTES
  Override the distro with the LAPTUX_WSL_DISTRO environment variable.
  The distro is always named explicitly because the machine may also have a
  "docker-desktop" distro.

  The script deliberately has no param() block: with one, PowerShell treats
  Linux flags such as -c, -e, -o, -p or -v as (abbreviated) PowerShell
  parameters, so `python3 -c ...` fails and `pytest -v` loses its flag.
  $args passes every argument through verbatim.
#>

$Command = @($args)

$Distro = if ($env:LAPTUX_WSL_DISTRO) { $env:LAPTUX_WSL_DISTRO } else { 'Ubuntu-26.04' }

# Repository root = parent of the folder that holds this script.
$RepoRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path

# Translate the Windows path into a Linux path inside the distro
# (for example C:/Users/me/projects/laptux -> /mnt/c/Users/me/projects/laptux).
$LinuxRoot = & wsl.exe -d $Distro --exec wslpath -a ($RepoRoot -replace '\\', '/')
if ($LASTEXITCODE -ne 0 -or -not $LinuxRoot) {
    [Console]::Error.WriteLine("laptux: cannot reach WSL distro '$Distro'. Check 'wsl -l -v'.")
    exit 1
}
$LinuxRoot = ([string]($LinuxRoot | Select-Object -First 1)).Trim()

if (-not $Command -or $Command.Count -eq 0) {
    & wsl.exe -d $Distro --cd $LinuxRoot
} else {
    & wsl.exe -d $Distro --cd $LinuxRoot --exec @Command
}
exit $LASTEXITCODE
