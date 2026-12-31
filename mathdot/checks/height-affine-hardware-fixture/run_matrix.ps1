param(
 [Parameter(Mandatory=$true)][string]$Engine,
 [Parameter(Mandatory=$true)][string]$Output,
 [ValidateSet("vulkan","d3d12")][string]$Driver="vulkan",
 [string[]]$Cases=@("rock","wood","clamp"),
 [switch]$RDBench,[switch]$Scene,[switch]$Visuals,
 [int]$Grid=24,[int]$Frames=240,[int]$Warmup=120
)
$ErrorActionPreference="Stop";$Engine=(Resolve-Path $Engine).Path;$Project=$PSScriptRoot
New-Item -ItemType Directory -Force -Path $Output|Out-Null;$Output=(Resolve-Path $Output).Path
function New-Run($Name){
 $d=Join-Path $Output "$Driver-$Name";if(Test-Path $d){throw "Run exists: $d"};New-Item -ItemType Directory -Path $d|Out-Null;return $d
}
foreach($c in $Cases){
 $d=New-Run "$c-rd"
 $b=if($RDBench -and $c -ne "clamp"){"1"}else{"0"}
 & $Engine --path $Project --rendering-method forward_plus --rendering-driver $Driver --resolution 1280x720 --script rd_probe.gd -- "--case=$c" "--bench=$b" "--out=$d" 2>&1|Tee-Object -FilePath (Join-Path $d "engine.log")
 if($LASTEXITCODE -ne 0 -or !(Test-Path (Join-Path $d "receipt.json")) -or !(Test-Path (Join-Path $d "probe.bin"))){throw "RD failure: $d"}
 $r=Get-Content (Join-Path $d "receipt.json") -Raw|ConvertFrom-Json
 if($r.driver -ne $Driver -or $r.method -ne "forward_plus" -or $r.count -ne 34133){throw "Different backend or incomplete output: $d"}
 if($c -eq "clamp"){continue}
 if($Scene){
  foreach($op in @("height","normal","pom","aniso")){
   $i=0
   foreach($tier in @("native","affine","affine","native")){
    $e=New-Run "$c-$op-dense-$i-$tier"
    & $Engine --path $Project --rendering-method forward_plus --rendering-driver $Driver --resolution 1280x720 --script scene.gd -- "--case=$c" "--tier=$tier" "--operation=$op" "--grid=$Grid" "--frames=$Frames" "--warmup=$Warmup" "--out=$e" 2>&1|Tee-Object -FilePath (Join-Path $e "engine.log")
    if($LASTEXITCODE -ne 0 -or !(Test-Path (Join-Path $e "frames.json"))){throw "Scene failure: $e"}
    $r=Get-Content (Join-Path $e "frames.json") -Raw|ConvertFrom-Json
    if($r.driver -ne $Driver -or $r.method -ne "forward_plus" -or !$r.gpu_timing_available){throw "Wrong backend or GPU timestamp invalid: $e"}
    $i++
   }
  }
 }
 if($Visuals){
  foreach($tier in @("native","affine","decoded","bc4","opt","bc5","fallback")){
   $e=New-Run "$c-pom-close-$tier"
   & $Engine --path $Project --rendering-method forward_plus --rendering-driver $Driver --resolution 1280x720 --script scene.gd -- "--case=$c" "--tier=$tier" --operation=pom --grid=1 "--frames=$Frames" "--warmup=$Warmup" --screens=1 "--out=$e" 2>&1|Tee-Object -FilePath (Join-Path $e "engine.log")
   if($LASTEXITCODE -ne 0 -or !(Test-Path (Join-Path $e "grazing.png"))){throw "Visual failure: $e"}
  }
 }
}
