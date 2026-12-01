# Rasterize the polygon/polyline SVG subset through Windows WPF.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationCore
Add-Type -AssemblyName WindowsBase
$folder = Join-Path $PSScriptRoot '../out/revision-2'
[xml]$svg = Get-Content -Raw (Join-Path $folder 'maple-leaf-pointer.svg')
$visual = [Windows.Media.DrawingVisual]::new()
$context = $visual.RenderOpen()
$context.PushTransform([Windows.Media.ScaleTransform]::new(4,4))
$converter = [Windows.Media.BrushConverter]::new()
foreach ($element in $svg.DocumentElement.ChildNodes) {
    $geometry = [Windows.Media.StreamGeometry]::new()
    $path = $geometry.Open()
    $points = [Windows.Media.PointCollection]::new()
    foreach ($pair in ($element.GetAttribute('points') -split ' ')) {
        $points.Add([Windows.Point]::Parse($pair))
    }
    $filled = $element.LocalName -eq 'polygon'
    if ($element.LocalName -notin ('polygon','polyline')) { throw 'Unsupported geometry' }
    $path.BeginFigure($points[0], $filled, $filled)
    $points.RemoveAt(0)
    $path.PolyLineTo($points, $true, $false)
    $path.Close()
    if ($filled) {
        $context.DrawGeometry($converter.ConvertFromString($element.GetAttribute('fill')), $null, $geometry)
    } else {
        $pen = [Windows.Media.Pen]::new($converter.ConvertFromString($element.GetAttribute('stroke')), 1)
        $pen.LineJoin = [Windows.Media.PenLineJoin]::Round
        $context.DrawGeometry($null, $pen, $geometry)
    }
}
$context.Pop()
$context.Close()
$watch = [Diagnostics.Stopwatch]::StartNew()
for ($i = 0; $i -lt 100; $i++) {
    $bitmap = [Windows.Media.Imaging.RenderTargetBitmap]::new(192,192,96,96,[Windows.Media.PixelFormats]::Pbgra32)
    $bitmap.Render($visual)
}
$watch.Stop()
$encoder = [Windows.Media.Imaging.PngBitmapEncoder]::new()
$encoder.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($bitmap))
$file = [IO.File]::Create((Join-Path $folder 'maple-wpf-192.png'))
try { $encoder.Save($file) } finally { $file.Dispose() }
@{ wpf_cached_geometry_ms_per_render_100 = $watch.Elapsed.TotalMilliseconds / 100 } |
    ConvertTo-Json | Set-Content -Encoding UTF8 (Join-Path $folder 'wpf-timing.json')
