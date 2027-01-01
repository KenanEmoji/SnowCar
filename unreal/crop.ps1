param([string]$In,[string]$Out,[int]$X,[int]$Y,[int]$W,[int]$H)
Add-Type -AssemblyName System.Drawing; $i=[Drawing.Image]::FromFile($In); $b=New-Object Drawing.Bitmap $W,$H; $g=[Drawing.Graphics]::FromImage($b); $g.DrawImage($i,(New-Object Drawing.Rectangle 0,0,$W,$H),(New-Object Drawing.Rectangle $X,$Y,$W,$H),'Pixel'); $b.Save($Out); "$($i.Width)x$($i.Height)"
