# Builds the Windows editor with unit tests. Usage: build.ps1 [-Jobs 4] [-Scons path\to\scons.exe]
# Leaves out ANGLE and screen reader support, which need extra downloads.
# Direct3D 12 needs one download: godot-nir-static-x86_64-msvc-release.zip from github.com/godotengine/godot-nir-static, in the version that
# misc/scripts/install_d3d12_sdk_windows.py names. Unpack it to some\folder\mesa-x86_64-msvc and pass -MesaLibs some\folder\mesa. Without it, only Vulkan is built.
param([int]$Jobs = [Math]::Max(1, [Environment]::ProcessorCount / 2), [string]$Scons = 'scons', [string]$MesaLibs = '')
[Diagnostics.Process]::GetCurrentProcess().PriorityClass = 'BelowNormal'
$graphics = if ($MesaLibs) { "d3d12=yes", "mesa_libs=$MesaLibs" } else { , "d3d12=no" }
Push-Location (Split-Path $PSScriptRoot)
try {
	& $Scons platform=windows arch=x86_64 target=editor tests=yes scu_build=yes @graphics accesskit=no angle=no winrt=no progress=no "-j$Jobs"
} finally {
	Pop-Location
}
exit $LASTEXITCODE
