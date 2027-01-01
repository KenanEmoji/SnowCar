# -Built runs the packaged game instead of the project. It starts in the valley behind the wheel, -Map TestGround on the test ground, -Map menu with the start screen. -Csv n records n frames for gpu.mjs.
# usage: game.ps1 [-Sound] [-Seconds n] [-Exec "console,commands"]. Plays the project without the editor, offscreen, and reports hangs, memory and frame rate.
param([switch]$Sound, [int]$Seconds = 45, [string]$Exec = '', [int]$W = 2560, [int]$H = 1440, [string]$Name = 'game', [double]$MinCommitGB = 0.8, [int]$Csv = 0, [string]$Extra = '', [switch]$Built, [string]$Map = '')
if (-not $Map) { $Map = 'SnowValley' } # -Map menu: as the player starts it, with the start screen
${env:UE-LocalDataCachePath} = [Environment]::GetEnvironmentVariable('UE-LocalDataCachePath', 'User')
$log = "D:\SnowCarUE\Saved\$Name.log"; Remove-Item $log -ErrorAction SilentlyContinue
$a = @('"D:\SnowCarUE\SnowCar.uproject"', '-game', '-RenderOffscreen', "-ResX=$W", "-ResY=$H", '-ForceRes', '-windowed', '-unattended', '-nosplash', "-abslog=$log",
  '-ini:Engine:[DevOptions.Shaders]:PercentageUnusedShaderCompilingThreads=82,[Core.System]:HangDuration=6.0,[Core.System]:HangsAreFatal=False')
if ($Csv) { $a += "-csvCaptureFrames=$Csv"; $Exec = "r.GPUCsvStatsEnabled 1,$Exec".TrimEnd(',') }; if ($Extra) { $a += $Extra }
if (-not $Sound) { $a += '-NoSound' }; if ($Exec) { $a += "-ExecCmds=`"$Exec`"" }
$exe = 'D:\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
if ($Built) { $exe = (Get-ChildItem 'D:\SnowCarUE\Build\Test\Windows\SnowCar\Binaries\Win64\SnowCar*.exe' | Select-Object -First 1).FullName; $a = $a | Where-Object { $_ -notlike '*uproject*' -and $_ -ne '-game' }; if ($Map -ne 'menu') { $a = @("/Game/SnowCar/Maps/${Map}?go") + $a } }
. "$PSScriptRoot\turn.ps1"; if (-not (Enter-Turn $(if ($Built) { 3 } else { 6 }))) { exit 1 }
$p = Start-Process $exe -ArgumentList $a -PassThru -WindowStyle Hidden; $null = $p.Handle; $t = Get-Date
# Windows saves power on programs without a visible window: slow cores, low clock. A game on the screen never gets that, so it is switched off here too.
Add-Type -Name Qos -Namespace Sc -MemberDefinition '[DllImport("kernel32.dll", SetLastError = true)] public static extern bool SetProcessInformation(IntPtr h, int kind, uint[] state, int size);'
if (-not [Sc.Qos]::SetProcessInformation($p.Handle, 4, [uint32[]](1, 1, 0), 12)) { 'power saving could not be switched off' }
if ($Sound) { & "$PSScriptRoot\mute.ps1" $p.Id 40 }
$seen = $null; $m = @(); $end = 'time'
while (-not $p.HasExited) {
  Start-Sleep -Milliseconds 1000; $p.Refresh(); if ($p.HasExited) { $end = "exited $($p.ExitCode)"; break }
  if (-not (Test-Path $log)) { continue }
  if (-not $seen -and (Select-String $log -Pattern 'Load map complete /Game/SnowCar' -Quiet -ErrorAction Ignore)) { $seen = Get-Date }
  if ($Csv -and (Select-String $log -Pattern 'Capture Ended' -Quiet -ErrorAction Ignore)) { $end = 'capture done'; Start-Sleep 2; break }
  if ($seen) { $m += [math]::Round($p.PrivateMemorySize64 / 1GB, 1); if (((Get-Date) - $seen).TotalSeconds -gt $Seconds) { break } }
  if ((Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory / 1MB -lt $MinCommitGB) { $end = 'low memory'; break }
  if (((Get-Date) - $t).TotalSeconds -gt $Seconds + 90) { $end = 'never loaded'; break }
}
if (-not $p.HasExited) { $p.Kill(); [void]$p.WaitForExit(8000) }; Exit-Turn
"$Name ended: $end. Memory GB each second: $($m -join ' ')"
Select-String $log -Pattern 'Hang detected|\[Callstack\]|Fatal|Ensure|heartbeat|Runaway' | Select-Object -First 45 | ForEach-Object { $l = $_.Line -replace '^\[[^\]]+\]\[[^\]]+\]', ''; $l.Substring(0, [math]::Min(170, $l.Length)) }
