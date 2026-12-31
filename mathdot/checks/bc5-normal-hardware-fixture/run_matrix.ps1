param([Parameter(Mandatory=$true)][string]$Engine,[string]$Driver="vulkan",[string]$Out="$PSScriptRoot/results-$Driver",[switch]$TryBetsy,[switch]$Scenes)
$ErrorActionPreference="Stop"
if ($Driver -notin @("vulkan","d3d12")) { throw "Unsupported driver" }
$Engine=(Resolve-Path $Engine).Path
New-Item -ItemType Directory -Force -Path $Out|Out-Null
$Out=(Resolve-Path $Out).Path
$common=@("--path",$PSScriptRoot,"--rendering-method","forward_plus","--rendering-driver",$Driver,"--resolution","960x540")
$cases=@("wood_floor","fabric_leather_01","denim_fabric","rock_04")
$tiers=@("source.rg8","godot_cpu.bc5","exhaustive.bc5")
$extra=@()
if ($TryBetsy) {
  & $Engine @common --verbose -s native.gd -- --gpu-betsy 2>&1 | Tee-Object -FilePath "$Out/betsy.log"
  if ($LASTEXITCODE -ne 0) {throw "Betsy requested compression failed"}
  $lines=Get-Content "$Out/betsy.log"
  # Actual source log is emitted only after successful GPU compression. Request flag or the presence of bytes alone is not proof.
  $receipts=@($lines | Where-Object {$_ -match 'Betsy: Encoding a 128x128 image with 7 mipmaps as .+ took [0-9]+ ms'})
  if ($receipts.Count -eq 4) {
    $tiers+= "betsy_requested.bc5"; $extra=@("--betsy-verified=1")
  } else {
    Write-Warning "No four explicit actual Betsy receipts, possible CPU fallback; excluding requested comparator."
  }
}
foreach ($case in $cases) {
  & $Engine @common -s rd_probe.gd -- "--case=$case" "--out=$Out/rd/$case" @extra
  if ($LASTEXITCODE -ne 0) {throw "RD failure $case"}
  python "$PSScriptRoot/analyze.py" --gpu-dir "$Out/rd/$case" | Out-File "$Out/rd/$case/analysis.txt"
  if ($LASTEXITCODE -ne 0) {throw "Analysis failure $case"}
}
if ($Scenes) {
  foreach ($case in $cases) {
    foreach ($filter in @("linear","aniso")) {
      foreach ($rough in @(".25",".6")) {
        foreach ($grid in @(1,24)) {
          # ABBA pairs for primary native/exhaustive, source reference and optional Betsy separately.
          $order=@("godot_cpu.bc5","exhaustive.bc5","exhaustive.bc5","godot_cpu.bc5","source.rg8")
          if ($extra.Count -gt 0) {$order+="betsy_requested.bc5"}
          $idx=0
          foreach ($tier in $order) {
            $dest="$Out/scenes/$case-$filter-r$rough-g$grid-$idx-$tier";$idx++
            & $Engine @common -s scene.gd -- "--case=$case" "--tier=$tier" "--filter=$filter" "--roughness=$rough" "--grid=$grid" "--out=$dest" --screens=1 @extra
            if ($LASTEXITCODE -ne 0){throw "Scene failure $dest"}
          }
        }
      }
    }
  }
}
