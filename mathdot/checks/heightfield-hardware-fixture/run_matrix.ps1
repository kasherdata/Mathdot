param(
    [Parameter(Mandatory=$true)][string]$Engine,
    [Parameter(Mandatory=$true)][string]$Output,
    [ValidateSet("vulkan","d3d12")][string]$Driver="vulkan",
    [string[]]$Cases=@("wave1","wave4","pit2"),
    [int]$Grid=24,
    [int]$Frames=240,
    [int]$Warmup=120,
    [switch]$CloseVisuals
)
$ErrorActionPreference="Stop"
if($Grid -lt 1 -or $Grid -gt 64){throw "Grid range 1..64"}
$Project=$PSScriptRoot
New-Item -ItemType Directory -Force -Path $Output | Out-Null
$Output=(Resolve-Path $Output).Path
$Engine=(Resolve-Path $Engine).Path
function Invoke-Run([string]$Case,[string]$Tier,[string]$Scene,[string]$Shadow,[string]$Tag,[bool]$Screens) {
    $run=Join-Path $Output "$Driver-$Case-$Scene-s$Shadow-$Tag-$Tier"
    if(Test-Path $run){throw "Existing run: $run (avoid overwriting evidence)"}
    New-Item -ItemType Directory -Path $run | Out-Null
    $sc=if($Screens){"1"}else{"0"}
    $argv=@("--path",$Project,"--rendering-method","forward_plus","--rendering-driver",$Driver,"--resolution","1280x720","--script","benchmark.gd","--","--case=$Case","--tier=$Tier","--scene=$Scene","--shadows=$Shadow","--grid=$Grid","--frames=$Frames","--warmup=$Warmup","--screens=$sc","--out=$run")
    & $Engine @argv 2>&1 | Tee-Object -FilePath (Join-Path $run "engine.log")
    if($LASTEXITCODE -ne 0 -or !(Test-Path (Join-Path $run "frames.json"))){throw "Failed run: $run"}
    $r=Get-Content (Join-Path $run "frames.json") -Raw | ConvertFrom-Json
    if($r.driver -ne $Driver -or $r.method -ne "forward_plus" -or !$r.gpu_timing_available){throw "Missing or different renderer/GPU timing; inspect $run"}
}
foreach($c in $Cases){
    foreach($shadow in @("0","1")){
        $q=0
        foreach($tier in @("full","native","adaptive","adaptive","native","full")){
            Invoke-Run $c $tier "dense" $shadow ("r"+$q) $false
            $q++
        }
    }
    if($CloseVisuals){
        foreach($tier in @("full","native","adaptive","normal","pom")){
            # Plane/POM shadows deliberately off: proxy cannot reproduce geometric occlusion.
            Invoke-Run $c $tier "close" "0" "visual" $true
        }
        foreach($tier in @("full","native","adaptive")){
            Invoke-Run $c $tier "close" "1" "visual" $true
        }
    }
}
