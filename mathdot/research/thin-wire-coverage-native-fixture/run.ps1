param(
 [Parameter(Mandatory=$true)][string]$Engine,
 [Parameter(Mandatory=$true)][string]$Output,
 [ValidateSet("vulkan","d3d12")][string]$Driver="d3d12",
 [switch]$Full
)
$ErrorActionPreference="Stop"
$PSNativeCommandUseErrorActionPreference=$false
$Here=Split-Path -Parent $MyInvocation.MyCommand.Path
$Engine=[IO.Path]::GetFullPath($Engine)
$Output=[IO.Path]::GetFullPath($Output)
if(-not (Test-Path -LiteralPath $Engine)){throw "Mathdot editor executable not found"}
$Job=Join-Path $Output $Driver
$Native=Join-Path $Job "native";$RD=Join-Path $Job "rd";$Logs=Join-Path $Job "logs"
New-Item -ItemType Directory -Force -Path $Native,$RD,$Logs | Out-Null
$Statuses=[System.Collections.Generic.List[object]]::new()
function ParseScript([string]$Script){
 $Log=Join-Path $Logs ("parse-"+$Script+".txt")
 & $Engine --headless --audio-driver Dummy --path $Here --script ("res://"+$Script) --check-only 2>&1 | Tee-Object -FilePath $Log
 $Code=$LASTEXITCODE
 if($Code -ne 0 -or (Select-String -Path $Log -Pattern "Parse Error|SCRIPT ERROR|Can.t load script")){throw "Parse refused $Script; see $Log. No hardware run."}
}
ParseScript "native_runner.gd"
ParseScript "rd_runner.gd"
function RunCase([string]$Lane,[string]$Mode,[string]$Test,[int]$Samples,[string]$Kind="wire",[int]$Frames=2,[int]$Reverse=0,[int]$BC3=0,[double]$Size=33.6){
 $Dir=if($Lane -eq "rd"){$RD}else{$Native}
 $Script=if($Lane -eq "rd"){"rd_runner.gd"}else{"native_runner.gd"}
 $Tag="$Lane-$Kind-$Mode-$Test-s$Samples-r$Reverse-bc$BC3-size$Size"
 $Log=Join-Path $Logs ($Tag+".txt")
 Write-Host "Case $Tag ($Driver)"
 & $Engine --path $Here --rendering-method forward_plus --rendering-driver $Driver --audio-driver Dummy --script ("res://"+$Script) -- "kind=$Kind" "mode=$Mode" "test=$Test" "samples=$Samples" "size=$Size" "frames=$Frames" "reverse=$Reverse" "bc3=$BC3" "out=$Dir" 2>&1 | Tee-Object -FilePath $Log
 $Code=$LASTEXITCODE
 # Some engine errors can have exit0. Inspect every captured log; do not interpret exit0 as validation.
 $Flags=Select-String -Path $Log -Pattern 'ERROR:|SCRIPT ERROR:|Validation Error|Shader compilation failed|requires current Mathdot|refused|unavailable'
 $Statuses.Add([pscustomobject]@{Case=$Tag;Exit=$Code;FlaggedLogLines=@($Flags).Count;Log=$Log})
 $Statuses | ConvertTo-Json -Depth 4 | Set-Content -Encoding UTF8 (Join-Path $Job "statuses.json")
}
$F=if($Full){16}else{2}
# Small swatches diagnose exact sample count and alpha-to-one before trusting scenes.
foreach($n in @(4,8)){
 foreach($m in @("explicit_nearest","explicit_dither","hw_noblend","hw_blend","hw_one")){
  RunCase "rd" $m "swatch" $n
 }
 foreach($m in @("coverage_plain","coverage_one","coverage_one_round")){
  RunCase "native" $m "constant" $n
 }
}
# Separate same-phase negative, independent-layer control, exact order reversal.
foreach($m in @("explicit_dither","explicit_same_phase")){
 foreach($rev in @(0,1)){RunCase "rd" $m "overlap_constant" 8 "wire" 1 $rev}
}
RunCase "native" "reference" "single" 1 "wire" $F
foreach($m in @("native","area","coverage_one","coverage_one_round")){
 RunCase "native" $m "single" 8 "wire" $F
}
foreach($m in @("hard_native","hard_area","explicit_dither","hw_noblend","hw_one")){
 RunCase "rd" $m "wire" 8 "wire" $F
}
foreach($m in @("native","area")){
 RunCase "native" $m "single" 8 "wire" 2 0 1
}
foreach($m in @("hard_native","hard_area")){
 RunCase "rd" $m "wire" 8 "wire" 2 0 1
}
# Shadow and depth semantics, do not treat a pretty color-only panel as a pass.
foreach($m in @("native","area","coverage_one","coverage_one_prepass")){
 RunCase "native" $m "shadow_clear" 8 "wire" 1
 RunCase "native" $m "shadow" 8 "wire" 1
}
foreach($rev in @(0,1)){
 RunCase "native" "coverage_one" "overlap" 8 "wire" 2 $rev
 RunCase "rd" "explicit_dither" "overlap" 8 "wire" 2 $rev
}
RunCase "rd" "explicit_dither" "shadow_proxy" 8 "wire" 2
if($Full){
 foreach($k in @("wire_shift","twigs","leaf","leaf_03")){
  RunCase "native" "reference" "single" 1 $k $F
  foreach($n in @(4,8)){
   foreach($m in @("native","area","coverage_one_round")){RunCase "native" $m "single" $n $k $F}
   foreach($m in @("hard_native","hard_area","explicit_nearest","explicit_dither")){RunCase "rd" $m "wire" $n $k $F}
  }
 }
 foreach($rev in @(0,1)){
  RunCase "native" "coverage_one_opaque_depth" "overlap" 8 "wire" 4 $rev
  RunCase "native" "coverage_one_prepass" "overlap" 8 "wire" 4 $rev
  RunCase "rd" "hw_no_depth" "overlap" 8 "wire" 4 $rev
  RunCase "native" "reference" "overlap" 1 "wire" 4 $rev
 }
 RunCase "native" "coverage_one_manual" "single" 8 "wire" $F
 RunCase "native" "reference" "shadow" 1 "wire" 1
}
Write-Host "Captures staged. Review statuses.json & all logs; optional Python: python score.py --rd <rd_dir> --native <native_dir>."
