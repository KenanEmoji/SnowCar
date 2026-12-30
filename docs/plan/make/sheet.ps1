# One contact sheet of the plan's pictures, for checking. usage: sheet.ps1 out.png name name ...
param([string]$Out, [Parameter(ValueFromRemainingArguments)][string[]]$Names)
Add-Type -AssemblyName System.Drawing; $n = $Names.Count; $c = [math]::Min(3, $n); $b = New-Object Drawing.Bitmap ($c * 640), ([math]::Ceiling($n / $c) * 330); $g = [Drawing.Graphics]::FromImage($b); $g.InterpolationMode = 'HighQualityBicubic'
for ($k = 0; $k -lt $n; $k++) { $i = [Drawing.Image]::FromFile("$PSScriptRoot\..\img\$($Names[$k]).jpg"); $g.DrawImage($i, ($k % $c) * 640, [math]::Floor($k / $c) * 330, 636, 326); $i.Dispose() }
$b.Save($Out)
