# Starts the hidden editor used by ue.sh. -Rhi gives it the graphics card (needed to compile and preview materials).
# -Sound turns sound on for recording, muted in the Windows mixer.
param([switch]$Rhi, [switch]$Sound, [double]$MinCommitGB = 0.8, [int]$Idle = 5400, [string]$Ue = 'D:\UE_5.9', [string]$Project = 'D:\SnowCarUE\SnowCar.uproject')
${env:UE-LocalDataCachePath} = [Environment]::GetEnvironmentVariable('UE-LocalDataCachePath', 'User') # this shell may be older than the setting
$box = 'D:\SnowCarUE\Saved\steps'; New-Item -ItemType Directory -Force $box | Out-Null; Get-ChildItem $box -File | Remove-Item -Force
$own = 'D:\SnowCarUE\Saved\hidden\GameUserSettings.ini'; if (-not (Test-Path $own)) { New-Item -ItemType Directory -Force (Split-Path $own) | Out-Null; Set-Content $own (@('[ScalabilityGroups]', 'sg.ResolutionQuality=70') + ('ViewDistance', 'AntiAliasing', 'Shadow', 'GlobalIllumination', 'Reflection', 'PostProcess', 'Texture', 'Effects', 'Foliage', 'Shading' | ForEach-Object { "sg.${_}Quality=2" }) + @('', '[/Script/Engine.GameUserSettings]', 'bUseVSync=False', 'FrameRateLimit=0.000000', 'Version=5')) }
$py = (Join-Path $PSScriptRoot 'py\server.py').Replace('\', '/')
$a = @("`"$Project`"", '/Engine/Maps/Entry', '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,BlueprintToolsets,EditorToolset,PhysicsToolsets,SlateInspectorToolset,SequencerScripting',
  '-ini:Engine:[DevOptions.Shaders]:NumUnusedShaderCompilingThreads=13,[DevOptions.Shaders]:PercentageUnusedShaderCompilingThreads=82,[DevOptions.Shaders]:ShaderCompilerCoreCountThreshold=2,[SystemSettings]:r.PSOPrecaching=0,[SystemSettings]:r.Nanite.Streaming.StreamingPoolSize=256,[SystemSettings]:r.Streaming.PoolSize=600', '-unattended', '-nosplash', '-nop4', '-NoLiveCoding', "-ExecCmds=`"py $py`"", '-abslog=D:\SnowCarUE\Saved\server.log',
  "-GameUserSettingsINI=$own") # its own graphics settings: lighter on memory, and tests leave the player's choices alone
if (-not $Sound) { $a += '-NoSound' }
$a += if ($Rhi) { '-RenderOffscreen' } else { '-nullrhi' }
. "$PSScriptRoot\turn.ps1"; if (-not (Enter-Turn $(if ($Rhi) { 5 } else { 4 }))) { exit 1 }
$p = Start-Process "$Ue\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" -ArgumentList $a -PassThru -WindowStyle Hidden; $null = $p.Handle
$start = Get-Date; "started $($p.Id)"; $peak = 0
if ($Sound) { & "$PSScriptRoot\mute.ps1" $p.Id; Set-Content "$box\muted" $LASTEXITCODE }
while (-not $p.HasExited) {
  Start-Sleep 2; if (Test-Path $TurnLock) { (Get-Item $TurnLock).LastWriteTime = Get-Date }; $free = (Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory / 1MB; $p.Refresh()
  if (-not $p.HasExited) { $peak = [math]::Max($peak, $p.PrivateMemorySize64 / 1GB) }
  if ($free -lt $MinCommitGB) { 'stopped: low memory'; Set-Content "$box\stopped" "the hidden editor was stopped: only $([math]::Round($free,1)) GB of memory left"; $p.Kill() } elseif (((Get-Date) - $start).TotalSeconds -gt $Idle) { 'stopped: time limit'; $p.Kill() } elseif (Test-Path "$box\quit") { 'stopped on request'; $p.Kill() }
}
"exit $($p.ExitCode), peak $([math]::Round($peak,1)) GB"
[void]$p.WaitForExit(8000); Get-CimInstance Win32_Process -Filter "Name='UnrealEditor-Cmd.exe'" | Where-Object { $_.ProcessId -eq $p.Id } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction Ignore }; Exit-Turn
