# Builds the two Windows programs that a finished game is exported with. Usage: templates.ps1 [-Jobs 4] [-Scons path\to\scons.exe]
# Then choose them in Godot under Project > Export > Custom Template.
param([int]$Jobs = [Math]::Max(1, [Environment]::ProcessorCount / 2), [string]$Scons = 'scons')
[Diagnostics.Process]::GetCurrentProcess().PriorityClass = 'BelowNormal'
Push-Location (Split-Path $PSScriptRoot)
try {
	foreach ($target in 'template_release', 'template_debug') {
		& $Scons platform=windows arch=x86_64 "target=$target" scu_build=yes d3d12=no accesskit=no angle=no winrt=no progress=no "-j$Jobs"
		if ($LASTEXITCODE) { break }
	}
} finally {
	Pop-Location
}
exit $LASTEXITCODE
