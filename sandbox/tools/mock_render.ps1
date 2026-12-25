# Draws a menu mock in the game's look: mock_render.ps1 <spec.json> <out.png>
# The spec: {"bg": "<screenshot 688x528>", "blur": [x0,y0,x1,y1] (800x600 units, the region whose old
# texts are blurred away), "items": [{"t": "text", "x":, "y":, "s": size, "c": "white|orange|yellow|green|grey",
# "al": "l|c|r", "txt": "..."}, {"t": "arrows", "x":, "y":, "w": half width, "s":}, {"t": "line", ...}]}
# Coordinates in the game's 800x600 units (x from the left, y the text's top), drawn at 688x528.
param([string]$spec, [string]$out)
Add-Type -AssemblyName System.Drawing
$j = Get-Content -Raw -Encoding UTF8 $spec | ConvertFrom-Json
$k = 688.0 / 800.0
$bg = [System.Drawing.Image]::FromFile((Resolve-Path $j.bg))
$bmp = New-Object System.Drawing.Bitmap 688, 528
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = 'AntiAlias'; $g.TextRenderingHint = 'AntiAlias'; $g.InterpolationMode = 'HighQualityBicubic'
$g.DrawImage($bg, 0, 0, 688, 528)
foreach ($r in $j.blur) {
  $x0 = [int]($r[0] * $k); $y0 = [int]($r[1] * $k); $w = [int](($r[2] - $r[0]) * $k); $h = [int](($r[3] - $r[1]) * $k)
  $small = New-Object System.Drawing.Bitmap ([int]($w / 24) + 1), ([int]($h / 24) + 1)
  $gs = [System.Drawing.Graphics]::FromImage($small); $gs.InterpolationMode = 'HighQualityBicubic'
  $gs.DrawImage($bg, (New-Object System.Drawing.Rectangle 0, 0, $small.Width, $small.Height), (New-Object System.Drawing.Rectangle $x0, $y0, $w, $h), 'Pixel')
  $g.DrawImage($small, (New-Object System.Drawing.Rectangle $x0, $y0, $w, $h), (New-Object System.Drawing.Rectangle 0, 0, $small.Width, $small.Height), 'Pixel')
  $g.FillRectangle((New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(70, 0, 0, 30))), $x0, $y0, $w, $h)
}
$cols = @{ white = [System.Drawing.Color]::FromArgb(255, 255, 255); orange = [System.Drawing.Color]::FromArgb(255, 160, 0)
           yellow = [System.Drawing.Color]::FromArgb(255, 220, 40); green = [System.Drawing.Color]::FromArgb(150, 220, 60)
           grey = [System.Drawing.Color]::FromArgb(170, 170, 170) }
$ff = New-Object System.Drawing.FontFamily $(if ($j.font) { $j.font } else { 'Arial Black' })
function Draw-Text($it) {
  $em = [float]$it.s * $k
  $path = New-Object System.Drawing.Drawing2D.GraphicsPath
  $fmt = New-Object System.Drawing.StringFormat
  $fmt.Alignment = @{ l = 'Near'; c = 'Center'; r = 'Far' }[$(if ($it.al) { $it.al } else { 'c' })]
  $x = [float]$it.x * $k; $y = [float]$it.y * $k
  $path.AddString($it.txt, $ff, 0, $em, (New-Object System.Drawing.PointF $x, $y), $fmt)
  $pen = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(230, 20, 10, 0)), ([Math]::Max(2.0, $em / 6))
  $pen.LineJoin = 'Round'
  $g.DrawPath($pen, $path)
  $c = $cols[$(if ($it.c) { $it.c } else { 'white' })]
  $g.FillPath((New-Object System.Drawing.SolidBrush $c), $path)
}
function Draw-Arrow([float]$cx, [float]$cy, [float]$h, [float]$dir) {
  $pts = [System.Drawing.PointF[]]@((New-Object System.Drawing.PointF ($cx - $dir * $h * 0.5), $cy),
        (New-Object System.Drawing.PointF ($cx + $dir * $h * 0.5), ($cy - $h * 0.6)),
        (New-Object System.Drawing.PointF ($cx + $dir * $h * 0.5), ($cy + $h * 0.6)))
  $g.DrawPolygon((New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(230, 20, 10, 0)), 2), $pts)
  $g.FillPolygon((New-Object System.Drawing.SolidBrush $cols.orange), $pts)
}
foreach ($it in $j.items) {
  switch ($it.t) {
    'text' { Draw-Text $it }
    'arrows' { $h = [float]$it.s * $k * 0.8; $cy = ([float]$it.y + [float]$it.s * 0.62) * $k
               Draw-Arrow (([float]$it.x - [float]$it.w) * $k) $cy $h 1; Draw-Arrow (([float]$it.x + [float]$it.w) * $k) $cy $h (-1.0) }
    'line' { $g.DrawLine((New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(200, 255, 200, 80)), 2), [float]$it.x0 * $k, [float]$it.y * $k, [float]$it.x1 * $k, [float]$it.y * $k) }
  }
}
$bmp.Save($out, [System.Drawing.Imaging.ImageFormat]::Png)
