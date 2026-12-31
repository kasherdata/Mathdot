# Builds the frame generation plugin. Needs Visual Studio with C++ and AMD's FidelityFX kit (FSR SDK 2.4).
param([Parameter(Mandatory)][string]$Kit, [string]$Out = "") # Kit: ...\Kits\FidelityFX
if (-not $Out) { $Out = "$PSScriptRoot\..\bin" }
$Engine = "$PSScriptRoot\..\..\..\..\..\..\drivers\d3d12" # where swap_chain_provider_d3d12.h is
$ErrorActionPreference = "Stop"
$vs = Get-ChildItem "C:\Program Files\Microsoft Visual Studio\*\*\VC\Auxiliary\Build\vcvars64.bat" | Select-Object -Last 1
$work = Join-Path $env:TEMP "frame_generation_build"
New-Item -ItemType Directory -Force $work, $Out | Out-Null
$line = "`"$($vs.FullName)`" >nul && cd /d `"$work`" && cl /nologo /LD /O2 /MT /EHsc /std:c++17 /W3 /D_WINDOWS /DNOMINMAX /I`"$PSScriptRoot`" /I`"$Kit`" /I`"$Engine`" `"$PSScriptRoot\frame_generation.cpp`" /Fe:`"$Out\frame_generation.dll`" /link /NOIMPLIB /NOEXP"
cmd /c $line
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
# AMD's own files, unchanged, and the license that has to go with them.
Copy-Item "$Kit\signedbin\amd_fidelityfx_loader_dx12.dll", "$Kit\signedbin\amd_fidelityfx_framegeneration_dx12.dll" $Out
Copy-Item "$Kit\docs\license.md" (Join-Path $Out "AMD_LICENSE.md")
