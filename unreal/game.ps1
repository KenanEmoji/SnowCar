# usage: game.ps1 [-Sound] [-Seconds n] [-Exec "console,commands"]. Plays the project without the editor, offscreen, and reports hangs, memory and frame rate.
param([switch]$Sound, [int]$Seconds = 45, [string]$Exec = '', [int]$W = 1920, [int]$H = 1080, [string]$Name = 'game', [double]$MinCommitGB = 1.5)
$log = "D:\SnowCarUE\Saved\$Name.log"; Remove-Item $log -ErrorAction SilentlyContinue
$a = @('"D:\SnowCarUE\SnowCar.uproject"', '-game', '-RenderOffscreen', "-ResX=$W", "-ResY=$H", '-ForceRes', '-windowed', '-unattended', '-nosplash', "-abslog=$log",
  '-ini:Engine:[DevOptions.Shaders]:PercentageUnusedShaderCompilingThreads=82,[Core.System]:HangDuration=6.0,[Core.System]:HangsAreFatal=False')
if (-not $Sound) { $a += '-NoSound' }; if ($Exec) { $a += "-ExecCmds=`"$Exec`"" }
$p = Start-Process 'D:\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' -ArgumentList $a -PassThru -WindowStyle Hidden; $null = $p.Handle; $t = Get-Date
if ($Sound) { & "$PSScriptRoot\mute.ps1" $p.Id 40 }
$seen = $null; $m = @(); $end = 'time'
while (-not $p.HasExited) {
  Start-Sleep -Milliseconds 1000; $p.Refresh(); if ($p.HasExited) { $end = "exited $($p.ExitCode)"; break }
  if (-not $seen -and (Select-String $log -Pattern 'Load map complete /Game/SnowCar' -Quiet -ErrorAction SilentlyContinue)) { $seen = Get-Date }
  if ($seen) { $m += [math]::Round($p.PrivateMemorySize64 / 1GB, 1); if (((Get-Date) - $seen).TotalSeconds -gt $Seconds) { break } }
  if ((Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory / 1MB -lt $MinCommitGB) { $end = 'low memory'; break }
  if (((Get-Date) - $t).TotalSeconds -gt $Seconds + 90) { $end = 'never loaded'; break }
}
if (-not $p.HasExited) { $p.Kill() }
"$Name ended: $end. Memory GB each second: $($m -join ' ')"
Select-String $log -Pattern 'Hang detected|\[Callstack\]|Fatal|Ensure|heartbeat|Runaway' | Select-Object -First 45 | ForEach-Object { $l = $_.Line -replace '^\[[^\]]+\]\[[^\]]+\]', ''; $l.Substring(0, [math]::Min(170, $l.Length)) }
