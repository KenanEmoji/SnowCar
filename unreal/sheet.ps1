# usage: sheet.ps1 out.png columns name ... Puts pictures of Saved\pics side by side for checking.
param([string]$Out, [int]$Columns, [Parameter(ValueFromRemainingArguments)][string[]]$Names)
Add-Type -AssemblyName System.Drawing; $w = [int](1920 / $Columns); $h = [int]($w * 9 / 16); $b = New-Object Drawing.Bitmap 1920, ([int]([math]::Ceiling($Names.Count / $Columns) * $h)); $g = [Drawing.Graphics]::FromImage($b); $g.InterpolationMode = 'HighQualityBicubic'; $font = New-Object Drawing.Font 'Arial', 15
for ($k = 0; $k -lt $Names.Count; $k++) { $f = "D:\SnowCarUE\Saved\pics\$($Names[$k]).png"; $x = ($k % $Columns) * $w; $y = [math]::Floor($k / $Columns) * $h; if (Test-Path $f) { $i = [Drawing.Image]::FromFile($f); $g.DrawImage($i, $x, $y, $w - 4, $h - 4); $i.Dispose() }; $g.DrawString($Names[$k], $font, [Drawing.Brushes]::Yellow, $x + 4, $y + 2) }
$b.Save($Out)
