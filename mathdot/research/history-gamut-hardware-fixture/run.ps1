param(
 [Parameter(Mandatory=$true)][string]$Engine,
 [Parameter(Mandatory=$true)][string]$Output,
 [ValidateSet("vulkan","d3d12")][string]$Driver="d3d12",
 [string]$Python="python",
 [switch]$Full
)
$ErrorActionPreference="Stop"
$PSNativeCommandUseErrorActionPreference=$false
$Here=Split-Path -Parent $MyInvocation.MyCommand.Path
$Engine=[IO.Path]::GetFullPath($Engine)
$Output=[IO.Path]::GetFullPath($Output)
if(-not(Test-Path -LiteralPath $Engine)){throw "Engine executable missing"}
$Job=Join-Path $Output $Driver
$Data=Join-Path $Output "inputs"
$Logs=Join-Path $Job "logs"
New-Item -ItemType Directory -Force -Path $Job,$Data,$Logs|Out-Null
$Scenes=if($Full){@("palette","tint","multi","noise","static","tint_static","thin","hidden_third","palette_shift")}else{@("palette","tint","multi","thin","hidden_third")}
$Modes=if($Full){@(0,1,2,3,4,5,6,7,9,10,11,12,13)}else{@(0,1,2,4,5,7,10,11,12,13)}
Push-Location $Here
try{
 & $Python prepare.py --out $Data --scenes $Scenes 2>&1|Tee-Object -FilePath (Join-Path $Logs "prepare.txt")
 if($LASTEXITCODE -ne 0){throw "Data preparation failed"}
 & $Engine --headless --audio-driver Dummy --path $Here --script res://rd_runner.gd --check-only 2>&1|Tee-Object -FilePath (Join-Path $Logs "parse.txt")
 if($LASTEXITCODE -ne 0 -or (Select-String -Path (Join-Path $Logs "parse.txt") -Pattern 'Parse Error|SCRIPT ERROR|Can.t load script')){throw "Parse refused; no hardware run"}
 $Status=[System.Collections.Generic.List[object]]::new()
 function RunCase([string]$Kind,[int]$Mode,[string]$Scene){
  $Tag="$Kind-$Scene-mode$Mode"
  $Log=Join-Path $Logs ($Tag+".txt")
  & $Engine --path $Here --rendering-method forward_plus --rendering-driver $Driver --audio-driver Dummy --script res://rd_runner.gd -- "kind=$Kind" "mode=$Mode" "scene=$Scene" "input=$Data" "out=$Job" 2>&1 | Tee-Object -FilePath $Log
  $Exit=$LASTEXITCODE
  $Flags=@(Select-String -Path $Log -Pattern 'ERROR:|SCRIPT ERROR:|Validation Error|Assertion failed|unavailable|invalid RID').Count
  $Status.Add([pscustomobject]@{Case=$Tag;Exit=$Exit;Flagged=$Flags;Log=$Log})
  $Status|ConvertTo-Json -Depth 4|Set-Content -Encoding UTF8 (Join-Path $Job "statuses.json")
  if($Exit -ne 0 -or $Flags -gt 0){throw "Refused $Tag; inspect logs, no silent fallback"}
 }
 foreach($m in $Modes){RunCase "packet" $m "palette-p0"}
 # Diagnostic raw variance (not candidate): any NaN is reported by scorer, not hidden.
 RunCase "packet" 8 "palette-p0"
 $Tags=@()
 foreach($s in $Scenes){foreach($p in @(0,7)){
  $Tag="$s-p$p";$Tags+=$Tag
  foreach($m in $Modes){RunCase "frame" $m $Tag}
 }}
 foreach($m in $Modes){RunCase "bench" $m "multi-p0"}
 & $Python score.py --input $Data --out $Job --modes $Modes --scenes $Tags 2>&1|Tee-Object -FilePath (Join-Path $Logs "score.txt")
 if($LASTEXITCODE -ne 0){throw "Scoring failed"}
 Copy-Item (Join-Path $Job 'score.json') (Join-Path $Job 'main-score.json') -Force
 # Read raw author diagnostic separately only; frame output not expected for mode8.
 & $Python score.py --input $Data --out $Job --modes 8 2>&1|Tee-Object -FilePath (Join-Path $Logs "raw-author-diagnostic.txt")
 if($LASTEXITCODE -ne 0){throw 'Raw diagnostic scoring failed'}
 Move-Item (Join-Path $Job 'score.json') (Join-Path $Job 'raw-author-score.json') -Force
 Copy-Item (Join-Path $Job 'main-score.json') (Join-Path $Job 'score.json') -Force
 Write-Host "Read logs, score.json and comparison sheets. No automatic engine merge."
}finally{Pop-Location}
