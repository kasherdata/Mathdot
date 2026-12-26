# Builds the Windows editor with unit tests. Usage: build.ps1 [-Jobs 4] [-Scons path\to\scons.exe]
# Leaves out Direct3D 12, ANGLE and screen reader support, which need extra downloads.
param([int]$Jobs = [Math]::Max(1, [Environment]::ProcessorCount / 2), [string]$Scons = 'scons')
[Diagnostics.Process]::GetCurrentProcess().PriorityClass = 'BelowNormal'
Push-Location (Split-Path $PSScriptRoot)
try {
	& $Scons platform=windows arch=x86_64 target=editor tests=yes scu_build=yes d3d12=no accesskit=no angle=no winrt=no progress=no "-j$Jobs"
} finally {
	Pop-Location
}
exit $LASTEXITCODE
