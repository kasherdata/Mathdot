# Builds the two Windows programs that a finished game is exported with. Usage: templates.ps1 [-Jobs 4] [-Scons path\to\scons.exe]
# Then choose them in Godot under Project > Export > Custom Template.
# Direct3D 12 needs one download: godot-nir-static-x86_64-msvc-release.zip from github.com/godotengine/godot-nir-static, in the version that
# misc/scripts/install_d3d12_sdk_windows.py names. Unpack it to some\folder\mesa-x86_64-msvc and pass -MesaLibs some\folder\mesa. Without it, only Vulkan is built.
# -Mingw some\folder\llvm-mingw-...-ucrt-x86_64 builds with Clang instead of Microsoft's compiler, as a small download from github.com/mstorsjo/llvm-mingw.
# Scripts run faster in such a build, because Godot's script engine has a faster path that only Clang and GCC can use. Its Direct3D 12 library is
# godot-nir-static-x86_64-llvm-release.zip, unpacked to some\folder\mesa-x86_64-llvm. The programs then end in .llvm.exe.
param([int]$Jobs = [Math]::Max(1, [Environment]::ProcessorCount / 2), [string]$Scons = 'scons', [string]$MesaLibs = '', [string]$Mingw = '')
[Diagnostics.Process]::GetCurrentProcess().PriorityClass = 'BelowNormal'
$graphics = if ($MesaLibs) { "d3d12=yes", "mesa_libs=$MesaLibs" } else { , "d3d12=no" }
$compiler = if ($Mingw) { "use_mingw=yes", "use_llvm=yes", "mingw_prefix=$Mingw", "lto=thin" } else { , "use_mingw=no" }
Push-Location (Split-Path $PSScriptRoot)
try {
	foreach ($target in 'template_release', 'template_debug') {
		& $Scons platform=windows arch=x86_64 "target=$target" scu_build=yes @graphics @compiler accesskit=no angle=no winrt=no progress=no "-j$Jobs"
		if ($LASTEXITCODE) { break }
	}
} finally {
	Pop-Location
}
exit $LASTEXITCODE
