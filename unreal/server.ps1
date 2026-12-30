# Starts the hidden editor used by ue.sh. -Rhi gives it the graphics card (needed to compile and preview materials).
param([switch]$Rhi, [double]$MinCommitGB = 0.8, [int]$Idle = 5400, [string]$Ue = 'D:\UE_5.9', [string]$Project = 'D:\SnowCarUE\SnowCar.uproject')
$box = 'D:\SnowCarUE\Saved\steps'; New-Item -ItemType Directory -Force $box | Out-Null; Get-ChildItem $box -File | Remove-Item -Force
$py = (Join-Path $PSScriptRoot 'py\server.py').Replace('\', '/')
$a = @("`"$Project`"", '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,BlueprintToolsets,EditorToolset,PhysicsToolsets',
  '-ini:Engine:[DevOptions.Shaders]:NumUnusedShaderCompilingThreads=13,[DevOptions.Shaders]:PercentageUnusedShaderCompilingThreads=82,[DevOptions.Shaders]:ShaderCompilerCoreCountThreshold=2', '-unattended', '-nosplash', '-nop4', '-NoLiveCoding', '-NoSound', "-ExecCmds=`"py $py`"", '-abslog=D:\SnowCarUE\Saved\server.log')
$a += if ($Rhi) { '-RenderOffscreen' } else { '-nullrhi' }
$p = Start-Process "$Ue\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" -ArgumentList $a -PassThru -WindowStyle Hidden; $null = $p.Handle
$start = Get-Date; "started $($p.Id)"; $peak = 0
while (-not $p.HasExited) {
  Start-Sleep 2; $free = (Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory / 1MB; $p.Refresh()
  if (-not $p.HasExited) { $peak = [math]::Max($peak, $p.PrivateMemorySize64 / 1GB) }
  if ($free -lt $MinCommitGB) { 'stopped: low memory'; $p.Kill() } elseif (((Get-Date) - $start).TotalSeconds -gt $Idle) { 'stopped: time limit'; $p.Kill() } elseif (Test-Path "$box\quit") { 'stopped on request'; $p.Kill() }
}
"exit $($p.ExitCode), peak $([math]::Round($peak,1)) GB"
