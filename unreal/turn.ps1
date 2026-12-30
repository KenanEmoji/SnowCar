# Take turns with other Unreal runs on this PC: 16 GB holds one editor. Dot-source, then Enter-Turn <GB needed> and Exit-Turn.
$TurnLock = 'D:\UnrealCache\ue.lock'
function Enter-Turn([double]$Need = 6, [int]$Wait = 900) {
  $t = Get-Date
  while (((Get-Date) - $t).TotalSeconds -lt $Wait) {
    $l = Get-Item $TurnLock -ErrorAction Ignore; $taken = $l -and ((Get-Date) - $l.LastWriteTime).TotalMinutes -lt 10 -and (Get-Content $TurnLock -Raw) -notmatch 'SnowCar'
    $other = Get-CimInstance Win32_Process -Filter "Name='UnrealEditor-Cmd.exe' or Name='cl.exe' or Name='link.exe' or (Name='dotnet.exe' and CommandLine like '%UnrealBuildTool%')" | Where-Object { $_.CommandLine -notmatch 'SnowCarUE' }
    $free = (Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory / 1MB
    if (-not $taken -and -not $other -and $free -gt $Need) { Set-Content $TurnLock 'SnowCar'; "my turn after $([int]((Get-Date) - $t).TotalSeconds) s, $([math]::Round($free, 1)) GB free" | Write-Host; return $true }
    Start-Sleep 2
  }
  "no turn: other Unreal $([bool]$other), lock $([bool]$taken), $([math]::Round($free, 1)) GB free" | Write-Host; return $false
}
function Exit-Turn { if ((Test-Path $TurnLock) -and (Get-Content $TurnLock -Raw) -match 'SnowCar') { Remove-Item $TurnLock -Force } }
