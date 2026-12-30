# usage: package.ps1 [-Config Development|Shipping]. Builds the stand-alone game into D:\SnowCarUE\Build\Windows, test versions into Build\Test. The car physics plugin is not part of Unreal's ready-made
# game file, so one link step needs Microsoft's compiler: -Sdk is a folder in Unreal's AutoSDK layout.
param([string]$Config = 'Shipping', [string]$Ue = 'D:\UE_5.9', [string]$Project = 'D:\SnowCarUE\SnowCar.uproject', [switch]$NoCook, [string]$Sdk = 'D:\ChaosTable\Tools\AutoSDK')
$env:UE_SDKS_ROOT = $Sdk; $env:TEMP = 'D:\SnowCarUE\Saved\Temp'; $env:TMP = $env:TEMP; New-Item -ItemType Directory -Force $env:TEMP | Out-Null
${env:UE-LocalDataCachePath} = [Environment]::GetEnvironmentVariable('UE-LocalDataCachePath', 'User')
. "$PSScriptRoot\turn.ps1"; if (-not (Enter-Turn 5 900)) { exit 1 }
$log = "D:\SnowCarUE\Saved\package-$Config.log"; $t = Get-Date
$a = @('BuildCookRun', "-project=`"$Project`"", '-noP4', '-utf8output', '-platform=Win64', "-clientconfig=$Config", '-build', '-nocompileeditor', '-nocompileuat', "-unrealexe=$Ue\Engine\Binaries\Win64\UnrealEditor-Cmd.exe", '-ubtargs="-NoUBA -MaxParallelActions=4 -WaitMutex"', '-installed', '-stage', '-pak', '-iostore', '-compressed', '-archive', "-archivedirectory=D:\SnowCarUE\Build$(if ($Config -ne 'Shipping') { '\Test' })", '-nodebuginfo', '-unattended',
  '-additionalcookeroptions="-cookprocesscount=1 -ini:Engine:[DevOptions.Shaders]:PercentageUnusedShaderCompilingThreads=75,[DevOptions.Shaders]:ShaderCompilerCoreCountThreshold=2"')
$a += if ($NoCook) { '-skipcook' } else { '-cook' }
$p = Start-Process "$Ue\Engine\Build\BatchFiles\RunUAT.bat" -ArgumentList $a -PassThru -WindowStyle Hidden -RedirectStandardOutput $log -RedirectStandardError "$log.err"; $null = $p.Handle; $low = 99.0
while (-not $p.HasExited) { Start-Sleep 3; if (Test-Path $TurnLock) { (Get-Item $TurnLock).LastWriteTime = Get-Date }; $f = (Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory / 1MB; $low = [math]::Min($low, $f); if ($f -lt 0.5) { "stopped: low memory"; taskkill /PID $p.Id /T /F | Out-Null } }
Exit-Turn; "exit $($p.ExitCode) after $([int]((Get-Date) - $t).TotalMinutes) min, lowest free memory $([math]::Round($low, 1)) GB"
Select-String $log -Pattern 'Error:|ERROR|BUILD SUCCESSFUL|BUILD FAILED|Cook: .*(Warning|Error)|AutomationTool exiting' | Select-Object -Last 25 | ForEach-Object { $_.Line.Substring(0, [math]::Min(300, $_.Line.Length)) }
