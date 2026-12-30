# usage: run.ps1 <script.py> [-Rhi] [-Max seconds]. Runs one Python step in the Unreal project without a window.
# Stops only its own process when memory runs out, so the rest of the computer keeps working.
param([string]$Script, [switch]$Rhi, [int]$Max = 900, [double]$MinCommitGB = 0.8, [string]$Ue = 'D:\UE_5.9', [string]$Project = 'D:\SnowCarUE\SnowCar.uproject')
${env:UE-LocalDataCachePath} = [Environment]::GetEnvironmentVariable('UE-LocalDataCachePath', 'User') # this shell may be older than the setting
$log = "D:\SnowCarUE\Saved\step-$([IO.Path]::GetFileNameWithoutExtension($Script)).log"
New-Item -ItemType Directory -Force (Split-Path $log) | Out-Null
$py = (Join-Path $PSScriptRoot "py\$Script").Replace('\', '/')
$a = @("`"$Project`"", '-run=pythonscript', "-script=`"$py`"", '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,BlueprintToolsets,EditorToolset,PhysicsToolsets,SlateInspectorToolset',
  '-ini:Engine:[DevOptions.Shaders]:NumUnusedShaderCompilingThreads=13,[DevOptions.Shaders]:PercentageUnusedShaderCompilingThreads=82,[DevOptions.Shaders]:ShaderCompilerCoreCountThreshold=2', '-unattended', '-nosplash', '-nop4', '-NoLiveCoding', '-NoSound', "-abslog=`"$log`"")
$a += if ($Rhi) { '-AllowCommandletRendering' } else { '-nullrhi' }
$t = Get-Date
$p = Start-Process "$Ue\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" -ArgumentList $a -PassThru -WindowStyle Hidden
$null = $p.Handle; $low = 99.0; $peak = 0; $why = ''
while (-not $p.HasExited) {
  Start-Sleep -Milliseconds 1500
  $free = (Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory / 1MB; $low = [math]::Min($low, $free)
  try { $p.Refresh(); $peak = [math]::Max($peak, $p.PrivateMemorySize64 / 1GB) } catch {}
  if ($free -lt $MinCommitGB) { $why = 'low memory'; $p.Kill(); break }
  if (((Get-Date) - $t).TotalSeconds -gt $Max) { $why = 'time limit'; $p.Kill(); break }
}
$p.WaitForExit()
"exit $($p.ExitCode) $why  $([int]((Get-Date) - $t).TotalSeconds) s, peak $([math]::Round($peak,1)) GB, lowest free commit $([math]::Round($low,1)) GB"
Select-String -Path $log -Pattern 'LogPython|Error:|Fatal' | Select-Object -Last 60 | ForEach-Object { $_.Line -replace '^\[[^\]]+\]\[[^\]]+\]', '' }
