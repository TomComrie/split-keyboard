# Renders layouts/*.json + layouts/features.json to docs/layout.svg (top-down view).
# Usage: powershell -ExecutionPolicy Bypass -File tools/render-layout.ps1 [-NoComponents]
param([switch]$NoComponents)

$ErrorActionPreference = 'Stop'
[System.Threading.Thread]::CurrentThread.CurrentCulture = [System.Globalization.CultureInfo]::InvariantCulture

$root = Split-Path -Parent $PSScriptRoot
$U = 50              # px per key unit
$M = 30              # margin px
$rightOffset = 10.9  # right half x offset in units
$topUnits = 2.8      # space above y=0 for faders
$feat = Get-Content -Raw -Encoding UTF8 (Join-Path $root 'layouts/features.json') | ConvertFrom-Json
$mirrorX = [double]$feat.mirrorX

function Fmt($v) { [math]::Round([double]$v, 2) }

function Get-Fill($label) {
    if ($label -match '^M\d$') { return @('#e8a33d', '#3a2500') }
    if ($label -match '^(F\d+|Esc)$') { return @('#5a6b7d', '#ffffff') }
    if ($label -match '^([←-↓]|Ins|Home|End|PgUp|PgDn)$') { return @('#3d8fe8', '#ffffff') }
    if ($label -match '^(Lower|Raise)$') { return @('#8a5cd6', '#ffffff') }
    if ($label -match '^(Space|Enter|Bksp|Del|\\)$') { return @('#4fa36b', '#ffffff') }
    if ($label -match '^(Shift|Ctrl|Alt|Gui|Tab|Caps)$') { return @('#3c4652', '#ffffff') }
    return @('#eef1f4', '#1d232a')
}

# Rotate point (px,py) clockwise (screen coords) by deg about (cx,cy)
function Rot($px, $py, $deg, $cx, $cy) {
    $t = $deg * [math]::PI / 180
    $dx = $px - $cx; $dy = $py - $cy
    return ,@(($cx + $dx * [math]::Cos($t) - $dy * [math]::Sin($t)), ($cy + $dx * [math]::Sin($t) + $dy * [math]::Cos($t)))
}

function Get-Keys($path) {
    $data = Get-Content -Raw -Encoding UTF8 $path | ConvertFrom-Json
    $keys = @(); $r = 0
    foreach ($row in $data) {
        if ($row -isnot [array]) { continue }
        $p = $row[0]
        if ($null -ne $p.r) { $r = [double]$p.r }
        $k = [ordered]@{
            r = $r; rx = [double]$p.rx; ry = [double]$p.ry
            x = [double]$p.rx + $(if ($null -ne $p.x) { [double]$p.x } else { 0 })
            y = [double]$p.ry + $(if ($null -ne $p.y) { [double]$p.y } else { 0 })
            w = $(if ($null -ne $p.w) { [double]$p.w } else { 1 })
            h = $(if ($null -ne $p.h) { [double]$p.h } else { 1 })
            label = $row[1]
        }
        $keys += [pscustomobject]$k
    }
    return $keys
}

function Get-Features($isRight) {
    $out = @()
    foreach ($f in $feat.features) {
        if ($isRight -and -not $f.mirror) { continue }
        $c = $f.PSObject.Copy()
        if ($isRight) {
            if ($null -ne $c.cx) { $c.cx = $mirrorX - $c.cx } else { $c.x = $mirrorX - $c.x - $c.w }
        }
        $out += $c
    }
    return $out
}

function Get-Components($isRight) {
    $out = @()
    foreach ($c in $feat.components) {
        if ($isRight -and -not $c.mirror) { continue }
        $d = $c.PSObject.Copy()
        if ($isRight) { $d.x = $mirrorX - $d.x - $d.w }
        $out += $d
    }
    return $out
}

# Convex hull (monotone chain) of [x,y] points
function Get-Hull($pts) {
    $s = $pts | Sort-Object { $_[0] }, { $_[1] }
    function cross($o, $a, $b) { ($a[0] - $o[0]) * ($b[1] - $o[1]) - ($a[1] - $o[1]) * ($b[0] - $o[0]) }
    $lower = New-Object System.Collections.ArrayList
    foreach ($p in $s) { while ($lower.Count -ge 2 -and (cross $lower[$lower.Count-2] $lower[$lower.Count-1] $p) -le 0) { $lower.RemoveAt($lower.Count-1) }; [void]$lower.Add($p) }
    $upper = New-Object System.Collections.ArrayList
    for ($i = $s.Count - 1; $i -ge 0; $i--) { $p = $s[$i]; while ($upper.Count -ge 2 -and (cross $upper[$upper.Count-2] $upper[$upper.Count-1] $p) -le 0) { $upper.RemoveAt($upper.Count-1) }; [void]$upper.Add($p) }
    $lower.RemoveAt($lower.Count-1); $upper.RemoveAt($upper.Count-1)
    return @($lower) + @($upper)
}

function Render-Half($keyPath, $isRight, $offsetUnits, $title, [ref]$legend) {
    $sb = New-Object System.Text.StringBuilder
    $ox = $M + $offsetUnits * $U
    $oy = $M + 30 + $topUnits * $U
    $X = { param($v) Fmt ($ox + $v * $U) }
    $Y = { param($v) Fmt ($oy + $v * $U) }
    $keys = Get-Keys $keyPath
    $features = Get-Features $isRight

    # Case outline: hull of key corners and features, padded
    $pts = @(); $pad = 0.3
    foreach ($k in $keys) {
        foreach ($c in @(@($k.x, $k.y), @(($k.x + $k.w), $k.y), @($k.x, ($k.y + $k.h)), @(($k.x + $k.w), ($k.y + $k.h)))) {
            $q = Rot $c[0] $c[1] $k.r $k.rx $k.ry
            foreach ($a in 0, 90, 180, 270) { $t = $a * [math]::PI / 180; $pts += ,@(($q[0] + $pad * [math]::Cos($t)), ($q[1] + $pad * [math]::Sin($t))) }
        }
    }
    foreach ($f in $features) {
        if ($null -ne $f.cx) { for ($a = 0; $a -lt 360; $a += 30) { $t = $a * [math]::PI / 180; $pts += ,@(($f.cx + ($f.r + $pad) * [math]::Cos($t)), ($f.cy + ($f.r + $pad) * [math]::Sin($t))) } }
        else { $pts += ,@(($f.x - $pad), ($f.y - $pad)); $pts += ,@(($f.x + $f.w + $pad), ($f.y - $pad)); $pts += ,@(($f.x - $pad), ($f.y + $f.h + $pad)); $pts += ,@(($f.x + $f.w + $pad), ($f.y + $f.h + $pad)) }
    }
    foreach ($c in (Get-Components $isRight)) {
        $pts += ,@(($c.x - 0.15), ($c.y - 0.15)); $pts += ,@(($c.x + $c.w + 0.15), ($c.y - 0.15))
        $pts += ,@(($c.x - 0.15), ($c.y + $c.h + 0.15)); $pts += ,@(($c.x + $c.w + 0.15), ($c.y + $c.h + 0.15))
    }
    $hull = Get-Hull $pts
    $poly = ($hull | ForEach-Object { "$(& $X $_[0]),$(& $Y $_[1])" }) -join ' '
    [void]$sb.AppendLine("<polygon points='$poly' fill='#d9dee4' stroke='#8a96a3' stroke-width='1.5' stroke-linejoin='round'/>")
    $minX = ($hull | ForEach-Object { $_[0] } | Measure-Object -Minimum).Minimum
    $maxX = ($hull | ForEach-Object { $_[0] } | Measure-Object -Maximum).Maximum
    [void]$sb.AppendLine("<text x='$(& $X (($minX + $maxX) / 2))' y='$($M + 14)' font-size='20' font-weight='700' text-anchor='middle' fill='#1d232a'>$title</text>")

    # Components (under the PCB) drawn first, dashed
    if (-not $NoComponents) {
        foreach ($c in (Get-Components $isRight)) {
            $n = [array]::IndexOf($legend.Value, $c.label) + 1
            if ($n -eq 0) { $legend.Value += $c.label; $n = $legend.Value.Count }
            $fill = $(if ($c.id -eq 'battery') { '#f6d7a7' } elseif ($c.id -eq 'magnet') { '#b9c0c8' } else { '#f3b6b6' })
            [void]$sb.AppendLine("<rect x='$(& $X $c.x)' y='$(& $Y $c.y)' width='$(Fmt ($c.w*$U))' height='$(Fmt ($c.h*$U))' rx='3' fill='$fill' fill-opacity='0.85' stroke='#a33' stroke-dasharray='4 3' stroke-width='1'/>")
            [void]$sb.AppendLine("<text x='$(& $X ($c.x + $c.w/2))' y='$(Fmt ((& $Y ($c.y + $c.h/2)) + 4))' font-size='11' font-weight='700' text-anchor='middle' fill='#7a1f1f'>$n</text>")
        }
    }

    # Features on the top face
    foreach ($f in $features) {
        switch ($f.type) {
            'fader' {
                [void]$sb.AppendLine("<rect x='$(& $X $f.x)' y='$(& $Y $f.y)' width='$(Fmt ($f.w*$U))' height='$(Fmt ($f.h*$U))' rx='5' fill='#2b3138'/>")
                $mid = $f.y + $f.h / 2
                [void]$sb.AppendLine("<line x1='$(& $X ($f.x+0.6))' y1='$(& $Y $mid)' x2='$(& $X ($f.x+$f.w-0.6))' y2='$(& $Y $mid)' stroke='#6b7682' stroke-width='3' stroke-linecap='round'/>")
                [void]$sb.AppendLine("<rect x='$(& $X ($f.x+$f.w*0.55))' y='$(& $Y ($f.y+0.12))' width='$(Fmt (0.45*$U))' height='$(Fmt (($f.h-0.24)*$U))' rx='3' fill='#e8eaed'/>")
                [void]$sb.AppendLine("<text x='$(& $X ($f.x+0.3))' y='$(Fmt ((& $Y $mid)+4))' font-size='11' fill='#c9d1d9'>$($f.label)</text>")
            }
            'toggles' {
                [void]$sb.AppendLine("<rect x='$(& $X $f.x)' y='$(& $Y $f.y)' width='$(Fmt ($f.w*$U))' height='$(Fmt ($f.h*$U))' rx='5' fill='#2b3138'/>")
                for ($i = 0; $i -lt $f.count; $i++) {
                    $cy = $f.y + ($i + 0.5) * $f.h / $f.count
                    [void]$sb.AppendLine("<rect x='$(& $X ($f.x+0.18))' y='$(& $Y ($cy-0.42))' width='$(Fmt (0.64*$U))' height='$(Fmt (0.84*$U))' rx='4' fill='#d33b3b'/>")
                    [void]$sb.AppendLine("<circle cx='$(& $X ($f.x+0.5))' cy='$(& $Y ($cy+0.2))' r='4' fill='#7a1f1f'/>")
                }
            }
            'screen' {
                if ($null -ne $f.w) {
                    [void]$sb.AppendLine("<rect x='$(& $X ($f.x-0.08))' y='$(& $Y ($f.y-0.08))' width='$(Fmt (($f.w+0.16)*$U))' height='$(Fmt (($f.h+0.16)*$U))' rx='8' fill='#3a4048'/>")
                    [void]$sb.AppendLine("<rect x='$(& $X $f.x)' y='$(& $Y $f.y)' width='$(Fmt ($f.w*$U))' height='$(Fmt ($f.h*$U))' rx='5' fill='#0f1720'/>")
                    [void]$sb.AppendLine("<text x='$(& $X ($f.x+$f.w/2))' y='$(Fmt ((& $Y ($f.y+$f.h/2))+4))' font-size='12' text-anchor='middle' fill='#7fd1ff'>$($f.label)</text>")
                    break
                }
                [void]$sb.AppendLine("<circle cx='$(& $X $f.cx)' cy='$(& $Y $f.cy)' r='$(Fmt (($f.r+0.08)*$U))' fill='#3a4048'/>")
                [void]$sb.AppendLine("<circle cx='$(& $X $f.cx)' cy='$(& $Y $f.cy)' r='$(Fmt ($f.r*$U))' fill='#0f1720'/>")
                [void]$sb.AppendLine("<text x='$(& $X $f.cx)' y='$(Fmt ((& $Y $f.cy)+4))' font-size='12' text-anchor='middle' fill='#7fd1ff'>$($f.label)</text>")
            }
            'encoder' {
                [void]$sb.AppendLine("<circle cx='$(& $X $f.cx)' cy='$(& $Y $f.cy)' r='$(Fmt ($f.r*$U))' fill='#4a525c' stroke='#2b3138' stroke-width='2'/>")
                [void]$sb.AppendLine("<text x='$(& $X $f.cx)' y='$(Fmt ((& $Y $f.cy)+4))' font-size='11' text-anchor='middle' fill='#ffffff'>$($f.label)</text>")
            }
        }
    }

    # Keys
    foreach ($k in $keys) {
        $parts = $k.label -split "`n"
        $main = [System.Security.SecurityElement]::Escape($parts[0])
        $fill = Get-Fill $parts[0]
        $px = $ox + $k.x * $U; $py = $oy + $k.y * $U
        $fs = $(if ($parts[0].Length -gt 3) { 11 } else { 15 })
        [void]$sb.AppendLine("<g transform='rotate($($k.r) $(& $X $k.rx) $(& $Y $k.ry))'>")
        [void]$sb.AppendLine("  <rect x='$(Fmt ($px+3))' y='$(Fmt ($py+3))' width='$(Fmt ($k.w*$U-6))' height='$(Fmt ($k.h*$U-6))' rx='6' fill='$($fill[0])' stroke='#1d232a' stroke-opacity='0.35'/>")
        [void]$sb.AppendLine("  <text x='$(Fmt ($px+$k.w*$U/2))' y='$(Fmt ($py+$k.h*$U/2+5))' font-size='$fs' font-weight='600' text-anchor='middle' fill='$($fill[1])'>$main</text>")
        [void]$sb.AppendLine("  <text x='$(Fmt ($px+$k.w*$U-7))' y='$(Fmt ($py+$k.h*$U-7))' font-size='8' text-anchor='end' fill='$($fill[1])' fill-opacity='0.55'>$($parts[3])</text>")
        [void]$sb.AppendLine("</g>")
    }
    return $sb.ToString()
}

$legend = @()
$leftSvg = Render-Half (Join-Path $root 'layouts/layout-left.json') $false 0.4 'LEFT' ([ref]$legend)
$rightSvg = Render-Half (Join-Path $root 'layouts/layout-right.json') $true $rightOffset 'RIGHT' ([ref]$legend)

$width = [int]($M * 2 + ($rightOffset + 12.2) * $U)
$bodyH = [int]($M + 30 + ($topUnits + 8.8) * $U)
$legendRows = [math]::Ceiling($legend.Count / 3)
$height = $bodyH + 50 + $(if ($NoComponents) { 0 } else { $legendRows * 18 + 10 })

$lg = New-Object System.Text.StringBuilder
$ly = $bodyH + 10
$swatches = @(@('#eef1f4','Alphanumeric'), @('#3c4652','Modifier'), @('#5a6b7d','Function'), @('#e8a33d','Macro'), @('#4fa36b','Thumb'), @('#8a5cd6','Layer'), @('#3d8fe8','Arrow / nav'))
$sx = $M
foreach ($s in $swatches) {
    [void]$lg.AppendLine("<rect x='$sx' y='$($ly)' width='14' height='14' rx='3' fill='$($s[0])' stroke='#999'/><text x='$($sx+20)' y='$($ly+12)' font-size='12' fill='#1d232a'>$($s[1])</text>")
    $sx += 30 + $s[1].Length * 7
}
[void]$lg.AppendLine("<text x='$($width-$M)' y='$($ly+12)' font-size='12' text-anchor='end' fill='#1d232a' fill-opacity='0.6'>Small numbers on keys: matrix row,col</text>")
if (-not $NoComponents) {
    $ly += 34
    [void]$lg.AppendLine("<text x='$M' y='$ly' font-size='12' font-weight='700' fill='#7a1f1f'>Dashed red: components inside the case (under the PCB)</text>")
    for ($i = 0; $i -lt $legend.Count; $i++) {
        $col = $i % 3; $row = [math]::Floor($i / 3)
        $tx = $M + $col * (($width - 2 * $M) / 3); $ty = $ly + 18 + $row * 18
        [void]$lg.AppendLine("<text x='$tx' y='$ty' font-size='12' fill='#1d232a'><tspan font-weight='700' fill='#7a1f1f'>$($i+1)</tspan>  $([System.Security.SecurityElement]::Escape($legend[$i]))</text>")
    }
}

$svg = @"
<svg xmlns='http://www.w3.org/2000/svg' width='$width' height='$height' viewBox='0 0 $width $height' font-family='Segoe UI, Helvetica, Arial, sans-serif'>
<rect width='100%' height='100%' fill='#ffffff'/>
$leftSvg
$rightSvg
$($lg.ToString())
</svg>
"@
$out = Join-Path $root 'docs/layout.svg'
[System.IO.File]::WriteAllText($out, $svg, (New-Object System.Text.UTF8Encoding($false)))
"wrote $out ($width x $height)"
