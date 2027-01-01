# Builds the small plugin between Mathdot and AMD's FSR 4, and fetches AMD's two signed files into bin.
# Needs Visual Studio with C++, and the internet for AMD's FSR SDK 2.4.0 (only the files named here are fetched).
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$from = "https://raw.githubusercontent.com/GPUOpen-LibrariesAndSDKs/FidelityFX-SDK/v2.4.0/Kits/FidelityFX"
$bin = Join-Path $PSScriptRoot "bin"
$work = Join-Path $env:TEMP "mathdot_upscaler_build"
function Get-Part($path, $to) {
	New-Item -ItemType Directory -Force (Split-Path $to) | Out-Null
	if (-not (Test-Path $to)) { Invoke-WebRequest -UseBasicParsing "$from/$path" -OutFile $to }
}
foreach ($h in "api/include/ffx_api.h", "api/include/ffx_api_types.h", "api/include/ffx_api_loader.h", "api/include/dx12/ffx_api_dx12.h", "upscalers/include/ffx_upscale.h") {
	Get-Part $h (Join-Path $work "kit/$h")
}
# What these two files have to be, so that nothing else ever gets in.
$sums = @{
	"amd_fidelityfx_loader_dx12.dll" = "e2191d3c0828be45eb8affd4e3ec0378f2293adc345b772a7170edcf3b021ecb"
	"amd_fidelityfx_upscaler_dx12.dll" = "aad4fccccb29084a655f9a4f9f613bd22c8c03fb4a0f8840148cc6543b4ccace"
}
foreach ($name in $sums.Keys) {
	$to = Join-Path $bin $name
	Get-Part "signedbin/$name" $to
	if ((Get-FileHash $to -Algorithm SHA256).Hash -ne $sums[$name]) { Remove-Item $to; throw "$name is not the file expected" }
}
$vs = Get-ChildItem "C:\Program Files\Microsoft Visual Studio\*\*\VC\Auxiliary\Build\vcvars64.bat" | Select-Object -Last 1
$line = "`"$($vs.FullName)`" >nul && cd /d `"$work`" && cl /nologo /LD /O2 /MT /EHsc /std:c++17 /W3 /D_WINDOWS /DNOMINMAX /I`"$PSScriptRoot\src`" /I`"$work\kit`" `"$PSScriptRoot\src\upscaler_bridge.cpp`" /Fe:`"$bin\mathdot_upscaler.dll`" /link /NOIMPLIB /NOEXP"
cmd /c $line
exit $LASTEXITCODE
