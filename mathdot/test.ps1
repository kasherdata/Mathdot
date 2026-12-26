# Runs unit tests. Usage: test.ps1 [-Filter '*[Fork]*']   (no filter = Godot's whole suite, in parallel parts)
param([string]$Filter = '')
$root = Split-Path $PSScriptRoot
$work = Join-Path ([IO.Path]::GetTempPath()) 'mathdot-tests'
$exe = Get-ChildItem (Join-Path $root 'bin') -Filter 'godot.windows.editor*.console.exe' | Select-Object -First 1
if (-not $exe) { throw 'Build the editor first, with build.ps1.' }
Set-Location $root
if ($Filter) {
	& $exe.FullName --headless --test "--test-case=$Filter"
	exit $LASTEXITCODE
}
# Scene tests share global state, so each part is its own process.
$parts = @(
	@('--test-case=*[SceneTree]*'),
	@('--test-case-exclude=*[SceneTree]*,*[Fork]*'),
	@('--test-case=*[Fork]*')
)
New-Item -ItemType Directory -Force $work | Out-Null
$saved = $env:LOCALAPPDATA, $env:TEMP, $env:TMP
$jobs = for ($i = 0; $i -lt $parts.Count; $i++) {
	$log = Join-Path $work "$i.log"
	# Every run empties Godot's test folder, so parts need a cache folder each.
	$cache = Join-Path $work "cache-$i"
	New-Item -ItemType Directory -Force $cache | Out-Null
	$env:LOCALAPPDATA = $cache; $env:TEMP = $cache; $env:TMP = $cache
	$p = Start-Process -FilePath $exe.FullName -ArgumentList (@('--headless', '--test') + ($parts[$i] | ForEach-Object { '"' + $_ + '"' })) -NoNewWindow -PassThru -RedirectStandardOutput $log -RedirectStandardError "$log.err"
	$null = $p.Handle # Keeps the exit code readable.
	@{ Process = $p; Log = $log }
}
$env:LOCALAPPDATA, $env:TEMP, $env:TMP = $saved
$failed = 0
foreach ($job in $jobs) {
	$job.Process.WaitForExit()
	"--- $($job.Log) exit $($job.Process.ExitCode)"
	Get-Content $job.Log -Tail 4
	# A run that never started also exits with 0, so look for the summary.
	if ($job.Process.ExitCode -ne 0 -or -not (Select-String -Quiet -SimpleMatch 'Status: SUCCESS' $job.Log)) { $failed = 1; '^^^ FAILED' }
}
exit $failed
