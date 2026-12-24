param(
    [string]$ProjectRoot = (Split-Path $PSScriptRoot -Parent),
    [string]$PreviewDirectory = (Join-Path $env:TEMP 'daa-slide-redesign/final'),
    [switch]$RenderOnly,
    [switch]$RepairOnly
)

# Native PowerPoint redesign. All text, tables, diagrams and charts stay editable.
# Design reference: SlidesCarnival, Blue Connections (palette and whitespace only).
# https://www.slidescarnival.com/template/cordelia-free-presentation-template/216/
# No third-party template artwork is copied.
$ErrorActionPreference = 'Stop'
$C = @{
    Navy = '11263E'; Ink = '183149'; Muted = '62758A'; Paper = 'F7F9FC'
    White = 'FFFFFF'; Blue = '3675C5'; Teal = '008B83'; Coral = 'D47256'
    Line = 'DFE6EE'; PaleBlue = 'EAF1FC'; PaleTeal = 'E5F4F0'; Soft = 'AFC5DD'
}
$Font = 'Arial'
function Color([string]$hex) {
    return [Convert]::ToInt32($hex.Substring(0,2),16) + 256*[Convert]::ToInt32($hex.Substring(2,2),16) + 65536*[Convert]::ToInt32($hex.Substring(4,2),16)
}
function Rect($s, $x, $y, $w, $h, $fill, $line = $null, $radius = $false) {
    $type = 1
    if ($radius) { $type = 5 }
    $o = $s.Shapes.AddShape($type, $x, $y, $w, $h)
    $o.Fill.ForeColor.RGB = (Color $fill)
    $o.Line.Visible = 0
    if ($line) { $o.Line.Visible = -1; $o.Line.ForeColor.RGB = (Color $line); $o.Line.Weight = 0.8 }
    return $o
}
function Text($s, [string]$value, $x, $y, $w, $h, $size = 20, $color = $C.Ink, $bold = $false, $align = 1, $role = '') {
    $o = $s.Shapes.AddTextbox(1, $x, $y, $w, $h)
    if ($role) { $o.Name = $role }
    $tf = $o.TextFrame
    $tf.MarginLeft = 0; $tf.MarginRight = 0; $tf.MarginTop = 0; $tf.MarginBottom = 0
    $tf.WordWrap = -1; $tf.AutoSize = 0
    $r = $tf.TextRange
    $r.Text = $value.Replace('`r',"`r"); $r.Font.Name = $Font; $r.Font.Size = $size
    $r.Font.Color.RGB = (Color $color); $r.Font.Bold = [int]$bold * -1
    $r.ParagraphFormat.Alignment = $align
    $r.ParagraphFormat.Bullet.Visible = 0
    $r.ParagraphFormat.SpaceBefore = 0; $r.ParagraphFormat.SpaceAfter = 0
    $r.ParagraphFormat.LineRuleWithin = -1; $r.ParagraphFormat.SpaceWithin = 1
    $o.TextFrame2.AutoSize = 0
    $o.Left=$x; $o.Top=$y; $o.Width=$w; $o.Height=$h
    return $o
}
function Rule($s, $x, $y, $w, $color = $C.Line) { [void](Rect $s $x $y $w 0.8 $color) }
function Notes($s, [string[]]$cues, [string[]]$sources) {
    $box = $s.NotesPage.Shapes.Placeholders.Item(2)
    $box.TextFrame.TextRange.Text = "Notes`r" + ($cues -join "`r") + "`r`r`rSources`r" + ($sources -join "`r")
    $r = $box.TextFrame.TextRange
    $r.Font.Name = $Font; $r.Font.Size = 12
    for ($p=1; $p -le $r.Paragraphs().Count; $p++) {
        $para = $r.Paragraphs($p,1)
        if ($para.Text.Trim() -in @('Notes','Sources')) { $para.Font.Bold = -1; $para.ParagraphFormat.Bullet.Visible = 0 }
        elseif ($para.Text.Trim()) { $para.ParagraphFormat.Bullet.Visible = -1 }
    }
}
function Page([string]$title, [string]$subtitle, [string]$presenter, [string]$source) {
    $s = $script:Deck.Slides.Add($script:Deck.Slides.Count+1,12)
    $s.FollowMasterBackground = 0; $s.Background.Fill.ForeColor.RGB = (Color $C.Paper)
    [void](Text $s $title 48 35 864 52 32 $C.Ink $true 1 'Title')
    [void](Text $s $subtitle 49 94 860 30 16 $C.Muted $false 1 'Subtitle')
    [void](Text $s $presenter 48 485 864 17 10 $C.Muted)
    [void](Text $s $source 48 506 815 17 9 $C.Muted $false 1 'Source')
    return $s
}
function NativeTable($s, $headers, $rows, $x, $y, $w, $h, $widths, $fontSize=18) {
    $shape = $s.Shapes.AddTable($rows.Count+1,$headers.Count,$x,$y,$w,$h)
    $table=$shape.Table
    for ($j=1; $j -le $headers.Count; $j++) { $table.Columns.Item($j).Width=$widths[$j-1] }
    for ($i=1; $i -le $rows.Count+1; $i++) {
        for ($j=1; $j -le $headers.Count; $j++) {
            $cell=$table.Cell($i,$j).Shape
            $cell.TextFrame.MarginLeft=12; $cell.TextFrame.MarginRight=10
            $cell.TextFrame.MarginTop=8; $cell.TextFrame.MarginBottom=7
            $cell.TextFrame.VerticalAnchor=3
            $tr=$cell.TextFrame.TextRange
            $tr.Font.Name=$Font; $tr.Font.Size=$fontSize
            if ($i -eq 1) {
                $tr.Text=[string]$headers[$j-1]; $tr.Font.Bold=-1; $tr.Font.Color.RGB=(Color $C.White)
                $cell.Fill.ForeColor.RGB=(Color $C.Navy)
            } else {
                $tr.Text=[string]$rows[$i-2][$j-1]; $tr.Font.Bold=0; $tr.Font.Color.RGB=(Color $C.Ink)
                $cell.Fill.ForeColor.RGB=(Color $C.White)
            }
            if ($j -gt 1) { $tr.ParagraphFormat.Alignment=3 }
            foreach ($edge in @(1,2,3,4)) { $table.Cell($i,$j).Borders.Item($edge).ForeColor.RGB=(Color $C.Line); $table.Cell($i,$j).Borders.Item($edge).Weight=0.5 }
        }
    }
    return $shape
}
function Chart($s, $categories, $series, $x, $y, $w, $h, $axisMax, $source, [int]$chartType=57) {
    # xlBarClustered = 57, with a real, editable embedded Excel workbook.
    $shape=$s.Shapes.AddChart($chartType,$x,$y,$w,$h)
    $ch=$shape.Chart
    $ch.ChartData.Activate()
    $wb=$ch.ChartData.Workbook
    $wb.Application.DisplayAlerts=$false
    $ws=$wb.Worksheets.Item(1)
    $ws.Cells.Clear() | Out-Null
    $ws.Cells.Item(1,1).Value2='Input condition'
    for($i=0;$i -lt $categories.Count;$i++) { $ws.Cells.Item($i+2,1).Value2=[string]$categories[$i] }
    for($j=0;$j -lt $series.Count;$j++) {
        $ws.Cells.Item(1,$j+2).Value2=[string]$series[$j].Name
        for($i=0;$i -lt $categories.Count;$i++) { $ws.Cells.Item($i+2,$j+2).Value2=[double]$series[$j].Values[$i] }
    }
    $lastCol=[char](65+$series.Count)
    $lastRow=$categories.Count+1
    $ch.SetSourceData("='Sheet1'!`$A`$1:`$$lastCol`$$lastRow",2)
    $ws.Cells.Item($lastRow+3,1).Value2="Source: $source"
    $ws.UsedRange.Font.Name=$Font; $ws.UsedRange.Font.Size=12
    $ch.HasTitle=$false
    $ch.ChartArea.Format.Fill.ForeColor.RGB=(Color $C.Paper)
    $ch.ChartArea.Format.Line.Visible=0
    $ch.PlotArea.Format.Fill.ForeColor.RGB=(Color $C.Paper)
    $ch.PlotArea.Format.Line.Visible=0
    $ch.ChartArea.Font.Name=$Font; $ch.ChartArea.Font.Size=12
    $ch.HasLegend=($series.Count -gt 1)
    if($series.Count -gt 1) { $ch.Legend.Position=-4107; $ch.Legend.Font.Size=12; $ch.Legend.Font.Name=$Font }
    $valueAxis=$ch.Axes(2)
    $valueAxis.MinimumScale=0; $valueAxis.MaximumScale=$axisMax
    $valueAxis.TickLabels.Font.Name=$Font; $valueAxis.TickLabels.Font.Size=11
    $valueAxis.TickLabels.Font.Color=(Color $C.Muted)
    $valueAxis.Format.Line.Visible=0
    $valueAxis.HasMajorGridlines=$true
    $valueAxis.MajorGridlines.Format.Line.ForeColor.RGB=(Color $C.Line)
    $valueAxis.HasTitle=$false
    $categoryAxis=$ch.Axes(1)
    $categoryAxis.TickLabels.Font.Name=$Font; $categoryAxis.TickLabels.Font.Size=14
    $categoryAxis.TickLabels.Font.Color=(Color $C.Ink)
    $categoryAxis.Format.Line.Visible=0
    $categoryAxis.ReversePlotOrder=$true
    $valueAxis.Crosses=4
    for($j=1;$j -le $series.Count;$j++) {
        $ss=$ch.SeriesCollection($j)
        $ss.Format.Fill.ForeColor.RGB=(Color $series[$j-1].Color)
        $ss.Format.Line.Visible=0
        $ss.ApplyDataLabels() | Out-Null
        $ss.DataLabels().Font.Name=$Font; $ss.DataLabels().Font.Size=12
        $ss.DataLabels().Font.Color=(Color $C.Ink)
        $ss.DataLabels().NumberFormat='0.0'
        if($series.Count -eq 1) { $ss.DataLabels().NumberFormat='0' }
        $ss.DataLabels().Position=2
    }
    $ch.ChartGroups(1).GapWidth=65
    $wb.Close($true)
    return $shape
}

$outDir=Join-Path $ProjectRoot 'presentation'
New-Item -ItemType Directory -Path $PreviewDirectory -Force | Out-Null
if($RenderOnly -or $RepairOnly) {
    $renderApp=New-Object -ComObject PowerPoint.Application
    $renderDeck=$null
    try {
        $renderApp.Visible=-1; $renderApp.WindowState=2
        $renderDeck=$renderApp.Presentations.Open((Join-Path $outDir 'CS251_Group04_T6_Presentation.pptx'),0,0,-1)
        if($RepairOnly) {
            foreach($slide in $renderDeck.Slides) {
                foreach($shape in $slide.Shapes) {
                    if($shape.HasChart) { $shape.Chart.Axes(2).Crosses=4 }
                    if($shape.HasTextFrame -and $shape.TextFrame.HasText) {
                        $shape.TextFrame.TextRange.Text=$shape.TextFrame.TextRange.Text.Replace('`r',"`r")
                        $shape.TextFrame.AutoSize=0; $shape.TextFrame2.AutoSize=0
                        $shape.Height=[math]::Max($shape.Height,$shape.TextFrame.TextRange.BoundHeight+3)
                    }
                }
            }
            $renderDeck.Save()
        }
        foreach($slide in $renderDeck.Slides) { $slide.Export((Join-Path $PreviewDirectory ('slide-{0:D2}.png' -f $slide.SlideIndex)),'PNG',1600,900) }
        $renderDeck.SaveAs((Join-Path $outDir 'CS251_Group04_T6_Presentation.pdf'),32)
        Write-Output "Rendered $($renderDeck.Slides.Count) slides and exported PDF"
    } finally {
        if($renderDeck) { $renderDeck.Close() }
        $renderApp.Quit()
    }
    return
}
$backupDir=Join-Path (Split-Path $PreviewDirectory -Parent) 'original-files'
New-Item -ItemType Directory -Path $backupDir -Force | Out-Null
foreach($name in @('CS251_Group04_T6_Presentation.pptx','CS251_Group04_T6_Presentation.pdf')) {
    $existing=Join-Path $outDir $name
    $backup=Join-Path $backupDir $name
    if((Test-Path $existing) -and !(Test-Path $backup)) { Copy-Item -LiteralPath $existing -Destination $backup }
}
$timing=Import-Csv (Join-Path $ProjectRoot 'data/raw_timing_results.csv')
function Timing($experiment,$family,$outcome,$n,$m,$algorithm) {
    $r=@($timing | Where-Object { $_.experiment -eq $experiment -and $_.family -eq $family -and $_.outcome -eq $outcome -and [int]$_.n -eq $n -and [int]$_.m -eq $m -and $_.algorithm -eq $algorithm })
    if($r.Count -ne 1) { throw "Expected one timing row: $family/$outcome/$algorithm" }
    return [double]$r[0].median_time_ms
}
$app=New-Object -ComObject PowerPoint.Application
$Deck=$null
try {
    $app.Visible=-1
    $app.WindowState=2
    $Deck=$app.Presentations.Add(-1)
    $Deck.PageSetup.SlideWidth=960; $Deck.PageSetup.SlideHeight=540
    $master=$Deck.SlideMaster
    [void](Rect $master 0 536 960 4 $C.Navy)
    $number=Text $master '' 882 503 30 20 10 $C.Muted $false 3
    [void]$number.TextFrame.TextRange.InsertSlideNumber()

    # 1. An academic, typographic cover with editable matching-string artwork.
    $s=$Deck.Slides.Add(1,12); $s.DisplayMasterShapes=0
    $s.FollowMasterBackground=0; $s.Background.Fill.ForeColor.RGB=(Color $C.Navy)
    [void](Text $s 'NUST SEECS / CS-251 / FALL 2026' 48 38 600 24 12 $C.Soft)
    [void](Rect $s 48 101 58 5 $C.Teal)
    [void](Text $s "Exact string`rmatching" 48 130 550 140 52 $C.White $true 1 'Title')
    [void](Text $s 'Naive, Rabin-Karp and KMP' 50 286 520 34 23 $C.Soft $false 1 'Subtitle')
    [void](Text $s 'Which algorithm fits which input?' 50 337 520 35 21 $C.White)
    # Letter-grid artwork echoes matching windows rather than generic tech imagery.
    for($row=0;$row -lt 7;$row++) {
        for($col=0;$col -lt 5;$col++) {
            $ch=@('a','b','a','b','a')[($col+$row)%5]
            $fill=$C.Navy; $ink='36536D'
            if(($row -eq 2 -and $col -lt 3) -or ($row -eq 4 -and $col -ge 2)) { $fill=$C.Teal; $ink=$C.White }
            if($fill -ne $C.Navy) { [void](Rect $s (622+$col*55) (70+$row*51) 48 43 $fill) }
            [void](Text $s $ch (622+$col*55) (73+$row*51) 48 40 27 $ink $true 2)
        }
    }
    [void](Text $s 'GROUP 04 / TOPIC T6' 50 421 400 20 12 $C.Soft $true)
    [void](Text $s 'Syed Danish Abbas 463657    Muhammad Waleed Younas 461215' 50 452 840 20 12 $C.White)
    [void](Text $s 'Muhammad Ahmad 479599    Instructor: Dr. Adnan Rashid' 50 476 840 20 12 $C.White)
    Notes $s @('Opening, 15 seconds. We compare the same exact-matching problem under ordinary and difficult inputs.','Danish coordinates and owns Naive, the problem model, CLI and hand-checkable tests. Waleed owns Rabin-Karp, collisions and the log case study. Ahmad owns KMP, benchmarks, figures and reproducibility.') @('Group 04 proposal and final report, sections 1 and 2.','Design reference only: https://www.slidescarnival.com/template/cordelia-free-presentation-template/216/ . Original editable artwork and layouts, no template assets copied.')

    # 2. Explain overlapping matching through a readable worked example.
    $s=Page 'Find every match, including overlaps' 'Exact, case-sensitive matching of one pattern in a text' 'Presenter: Syed Danish Abbas' 'Source: Group 04, problem model and correctness tests'
    [void](Text $s 'Text' 50 170 100 25 17 $C.Muted)
    [void](Text $s 'Pattern' 50 257 100 25 17 $C.Muted)
    for($i=0;$i -lt 5;$i++) {
        [void](Rect $s (180+$i*74) 158 62 62 $C.White $C.Line)
        [void](Text $s @('a','b','a','b','a')[$i] (180+$i*74) 167 62 45 30 $C.Ink $true 2)
        [void](Text $s ([string]$i) (180+$i*74) 226 62 20 12 $C.Muted $false 2)
    }
    for($i=0;$i -lt 3;$i++) {
        [void](Rect $s (180+$i*74) 252 62 49 $C.PaleTeal)
        [void](Text $s @('a','b','a')[$i] (180+$i*74) 259 62 36 25 $C.Teal $true 2)
    }
    [void](Text $s '0, 2' 650 165 230 75 54 $C.Teal $true)
    [void](Text $s 'matching start indices' 650 247 230 35 19 $C.Ink)
    Rule $s 50 345 860
    [void](Text $s 'Same input' 50 372 245 30 21 $C.Ink $true)
    [void](Text $s 'Same ordered output' 350 372 270 30 21 $C.Ink $true)
    [void](Text $s 'Different amount of work' 650 372 265 60 21 $C.Ink $true)
    Notes $s @('Danish, 25 seconds. Point to the first aba, then the second aba starting at index 2. Moving by pattern length would miss the overlap.','Inputs are ASCII strings or bytes in memory. Pattern length must be at least one. A longer pattern returns no matches. The result is the increasing list of all valid 0-based shifts plus its count.') @('src/algorithms.py, _validate_inputs and the three search functions.','tests/test_correctness.py, HAND_CHECKABLE_CASES.')

    # 3. Replace the dense original complexity table with three aligned approaches.
    $s=Page 'Three approaches to the same problem' 'The trade-off is repeated work, hash overhead or prefix memory' 'Presenters: Danish / Waleed / Ahmad, their own algorithms' 'Source: Group 04, algorithm implementations and complexity analysis'
    $names=@('Naive','Rabin-Karp','KMP'); $colors=@($C.Coral,$C.Blue,$C.Teal)
    $verbs=@('Check every shift','Hash, then verify','Reuse matched prefixes')
    $bounds=@('O(nm)','O(nm)','O(n + m)'); $spaces=@('O(1) auxiliary space','O(1) auxiliary space','O(m) auxiliary space')
    for($i=0;$i -lt 3;$i++) {
        $x=50+300*$i
        [void](Rect $s $x 163 46 5 $colors[$i])
        [void](Text $s $names[$i] $x 187 265 42 28 $colors[$i] $true 1 'Panel heading')
        [void](Text $s $verbs[$i] $x 247 263 58 20 $C.Ink)
        [void](Text $s $bounds[$i] $x 325 265 48 32 $C.Ink $true)
        [void](Text $s 'worst-case time' $x 374 263 25 15 $C.Muted)
        [void](Text $s $spaces[$i] $x 422 265 30 17 $C.Muted)
    }
    Notes $s @('All members, 35 seconds. Each member explains their own algorithm in one sentence.','Preserve the submitted correctness reasoning: Naive checks every alignment, Rabin-Karp verifies every hash hit, and KMP uses prefix borders to retain possible overlaps.','Naive examines up to m characters at every valid shift. Rabin-Karp builds hashes in O(m) then uses constant-time rolling updates, with O(m) verification on each hash hit. KMP constructs a prefix table and uses amortized linear scanning.','Space excludes the O(k) returned match list. The earlier claim of at most 2n actual scan comparisons does not apply directly to the current clean KMP implementation, which can repeat a comparison. The linear asymptotic bound remains valid.','No new proof text is introduced into the report or source algorithms.') @('src/algorithms.py, search functions and compute_prefix_function.','Final report, section 2. CLRS, Introduction to Algorithms, 4th edition, chapter 32.')

    # 4. Make experimental coverage legible without a paragraph of controls.
    $s=Page 'Test ordinary text and difficult inputs' 'One input per comparison, with timing separate from instrumentation' 'Presenter: Muhammad Ahmad' 'Source: Group 04, experimental harness and stored timing results'
    [void](Text $s 'Input families' 50 159 420 32 22 $C.Ink $true 1 'Panel heading')
    $families=@('English prose','Random alphabets: 2, 4, 26','Unary repetition: aaaa...','Repeated prefixes: aaab...')
    for($i=0;$i -lt 4;$i++) {
        [void](Text $s ('0'+($i+1)) 50 (216+51*$i) 45 30 16 $C.Teal $true)
        [void](Text $s $families[$i] 104 (211+51*$i) 375 35 20 $C.Ink)
    }
    [void](Rect $s 510 163 1 278 $C.Line)
    [void](Text $s '10,000 to 1,000,000' 552 159 358 46 29 $C.Teal $true)
    [void](Text $s 'text characters in the scaling study' 552 210 358 40 17 $C.Muted)
    [void](Text $s 'Pattern lengths: 5, 20, 100, 500' 552 275 360 35 18 $C.Ink)
    [void](Text $s 'Successful and unsuccessful searches' 552 324 358 50 18 $C.Ink)
    [void](Text $s 'Fixed seed 251, median runtimes' 552 388 358 35 18 $C.Ink)
    Notes $s @('Ahmad, 30 seconds. Explain that the same data goes to each algorithm and that generation, file loading, plotting, counting and tracemalloc stay outside the timing loop.','The n sweep uses six families, five sizes and m=20. The m sweep fixes n=100000 and omits random_sigma4. This is not a complete Cartesian product.','Stored timing data has 300 configurations. 299 use seven repetitions. Successful unary Rabin-Karp at n=100000,m=500 uses three because the harness reduces repeats after a slow first run.','The harness checks a 60-second threshold after a call returns, rather than enforcing an interrupting timeout. No stored timing configuration is flagged capped.','Correctness evidence includes hand-checkable overlaps and boundary cases, randomized reference checks, forced collisions and the log validation. The original deck reports 66 pytest cases; the redesign does not imply a new full pytest execution.') @('src/experiments.py and src/datasets.py.','data/raw_timing_results.csv and data/environment_info.json.','Recorded environment: Intel i5-1335U, 15.47 GB RAM, WSL2, CPython 3.11.18. Timer: time.perf_counter_ns().')

    # 5. Native runtime chart from the raw CSV, with room for a single finding.
    $s=Page 'Simple matching can win on English text' 'Median runtime in ms, n = 1,000,000 and m = 20. Lower is better' 'Presenter: Syed Danish Abbas' 'Source: Group 04, natural-English benchmarks, seven repetitions'
    $series=@()
    for($i=0;$i -lt 3;$i++) {
        $key=@('naive','rabin_karp','kmp')[$i]
        $series+=@{Name=$names[$i];Color=$colors[$i];Values=@((Timing 'scale_n' 'natural_english' 'successful' 1000000 20 $key),(Timing 'scale_n' 'natural_english' 'unsuccessful' 1000000 20 $key))}
    }
    [void](Chart $s @('Match','No match') $series 36 148 600 303 400 'Group 04, raw_timing_results.csv, natural_english, scale_n, n=1000000, m=20')
    [void](Text $s '4.1×' 685 171 220 77 52 $C.Coral $true)
    [void](Text $s 'Naive is faster than`rRabin-Karp on a hit' 685 260 220 70 21 $C.Ink)
    [void](Text $s 'Early mismatches keep`rNaive inexpensive' 685 372 225 64 18 $C.Muted)
    Notes $s @('Danish, 35 seconds. A linear-time guarantee does not decide every practical comparison. On English hits, Naive takes about 81.81 ms, KMP 105.20 ms and Rabin-Karp 334.49 ms. On misses, KMP is fastest.','The 4.1 times comparison is 334.4912 / 81.8063, rounded. The values displayed in the embedded chart come directly from the stored CSV.','The natural-English miss pattern begins with uncommon letters. Large effective alphabets and early mismatches can make Naive inexpensive. Avoid generalizing one pattern to every English search.','For smaller random alphabets, more partial matches increase work. The appendix-level sweep remains in the report and raw data.') @('data/raw_timing_results.csv: scale_n, natural_english, n=1000000,m=20, both outcomes.','Final report, section 4, Figures 1 and 2.')

    # 6. A large, native chart makes the adverse case visible at classroom distance.
    $s=Page 'Repetition exposes the worst case' 'Median runtime in ms, unary text, n = 100,000 and m = 500' 'Presenter: Muhammad Ahmad' 'Source: Group 04, adverse benchmarks. Seven runs, except RK all-match: three'
    $series=@()
    for($i=0;$i -lt 3;$i++) {
        $key=@('naive','rabin_karp','kmp')[$i]
        $series+=@{Name=$names[$i];Color=$colors[$i];Values=@((Timing 'scale_m' 'adverse_unary' 'unsuccessful' 100000 500 $key),(Timing 'scale_m' 'adverse_unary' 'successful' 100000 500 $key))}
    }
    [void](Chart $s @('Near match','All match') $series 36 148 600 303 4000 'Group 04, raw_timing_results.csv, scale_m, adverse_unary, n=100000,m=500')
    [void](Text $s '143×' 681 161 225 68 48 $C.Teal $true)
    [void](Text $s 'KMP vs Naive`ron a near match' 685 231 220 61 20 $C.Ink)
    [void](Text $s '161×' 681 328 225 68 48 $C.Teal $true)
    [void](Text $s 'KMP vs Rabin-Karp`rwhen every shift matches' 685 399 230 63 18 $C.Ink)
    Notes $s @('Ahmad, 40 seconds. Near match means T=a^n and P=a^(m-1)b. Naive repeats almost the entire failed comparison at every shift.','All match means P=a^m. Rabin-Karp verifies every genuine match, so it also performs O(nm) work despite no spurious hits. KMP reuses prefix information.','Adverse miss: Naive 2582.62 ms versus KMP 18.04 ms, about 143 times. All-match: Rabin-Karp 3523.71 ms versus KMP 21.91 ms, about 161 times.','Repeated-prefix inputs tell the same practical story: at n=1000000,m=20, KMP takes roughly 92 to 95 ms versus Naive 355 to 360 ms.','The RK all-match measurement uses three repetitions, disclosed visibly. These are stored results, not benchmarks rerun for this redesign.') @('data/raw_timing_results.csv, scale_m/adverse_unary, n=100000,m=500.','Final report, section 4, Figures 3 and 4.')

    # 7. Two concise, editable evidence tables replace tiny charts and dense bullets.
    $s=Page 'Hash hits still need exact verification' 'Collision safety and auxiliary memory are different questions' 'Presenter: Muhammad Waleed Younas' 'Source: Group 04, collision sweep and separate tracemalloc measurements'
    [void](Text $s 'Spurious hash hits' 50 153 400 35 22 $C.Ink $true 1 'Panel heading')
    [void](Text $s 'English text, n = 100,000 and m = 20' 50 193 410 24 14 $C.Muted)
    [void](NativeTable $s @('Modulus q','Spurious hits') @(@('7','14,337'),@('101','1,006'),@('10,007','11'),@('1,000,000,007','0')) 50 233 410 204 @(225,185) 17)
    [void](Text $s 'Auxiliary memory' 520 153 390 35 22 $C.Ink $true 1 'Panel heading')
    [void](Text $s 'm = 20,000, no output matches' 520 193 390 24 14 $C.Muted)
    [void](NativeTable $s @('Algorithm','Peak memory') @(@('Naive','216 B'),@('Rabin-Karp','392 B'),@('KMP','773.4 KiB')) 520 233 390 164 @(200,190) 17)
    [void](Text $s 'Every spurious hit fails verification' 50 448 410 28 16 $C.Teal $true)
    [void](Text $s 'KMP stores a prefix array of length m' 520 420 390 38 16 $C.Teal $true)
    Notes $s @('Waleed, 35 seconds. A hash hit is a candidate, not a match. Reducing q raises the number of candidates. Explicit verification rejects all observed spurious candidates.','A large prime produced zero spurious hits in this run, but does not guarantee zero collisions for arbitrary inputs.','The observed counts broadly decrease as q grows. Do not repeat the previous unsupported claim of agreement within one percent across the sweep.','Memory uses tracemalloc in a separate unsuccessful search, with an empty output list. KMP uses 791940 bytes, equal to 773.37890625 KiB. Naive and Rabin-Karp remain under 400 bytes for these cases.','The instrumented KMP counter differs from the clean implementation, so the redesign omits the earlier exact-comparison graph rather than presenting it as counts of the timed code.') @('data/raw_collision_results.csv, natural_english,n=100000,m=20.','data/raw_memory_results.csv,n=100000,m=20000,match_count=0.','Final report, section 4.2 and Table 3. Raw data takes precedence over the old slide copy.')

    # 8. Bring the application and validated result into focus.
    $s=Page 'Locate incident signatures in a server log' 'Search the log as one text, then map each match offset to its line number' 'Presenter: Muhammad Waleed Younas' 'Source: Group 04, planted log ground truth and case-study validation'
    [void](Text $s '50,000' 50 159 330 72 48 $C.Teal $true)
    [void](Text $s 'log lines, 4.26 MB' 53 239 320 30 22 $C.Ink)
    [void](Text $s 'All 12 algorithm / signature`rchecks match ground truth' 53 303 330 70 22 $C.Ink $true)
    [void](Text $s 'Planted positions`rGNU grep byte offsets`r30-line inspection excerpt' 53 399 330 71 16 $C.Muted)
    [void](Text $s 'Validated incident counts' 440 150 470 32 21 $C.Ink $true 1 'Panel heading')
    [void](Chart $s @('ERROR 503','Failed root login','SQLSTATE[42000]','JVM heap error') @(@{Name='Matches';Color=$C.Teal;Values=@(47,31,19,11)}) 408 195 510 265 60 'Group 04, server_log_ground_truth.json and case_study_validation.json')
    Notes $s @('Waleed, 35 seconds. These are realistically constructed logs with planted signatures, not a claim about real production incidents.','All three algorithms match the expected counts, exact byte offsets and line numbers for all four signatures. Independent validation uses GNU grep -ob -F and a hand-checkable excerpt from lines 101 to 130.','The short chart labels stand for exact patterns: ERROR 503, Failed password for root, SQLSTATE[42000], and OutOfMemoryError: Java heap space. A signature occurrence locates a candidate record, not a proven attack or independently counted incident event.','Counts let an administrator navigate directly to relevant records. Naive and KMP generally outperform the single-pattern rolling-hash implementation on this log.') @('data/server_log_ground_truth.json, signatures and byte_offsets.','data/case_study_validation.json, all_validations_passed=true, four signatures and three algorithms each.','src/case_study.py, build_line_starts and offset_to_line_number.')

    # 9. Finish with a decision, with the demo cue in the notes and a compact command.
    $s=Page 'Choose the algorithm for the input' 'No single implementation wins every workload' 'All members / conclusion and demonstration' 'Source: Group 04, implementation bounds and controlled benchmarks'
    $ys=@(164,256,348)
    $conditions=@('Trusted text, short patterns','Repetition or worst-case guarantees','Constant auxiliary memory with hashing')
    $choices=@('Naive','KMP','Rabin-Karp')
    $choiceColors=@($C.Coral,$C.Teal,$C.Blue)
    for($i=0;$i -lt 3;$i++) {
        [void](Text $s $conditions[$i] 50 $ys[$i] 590 52 22 $C.Ink)
        [void](Text $s $choices[$i] 674 ($ys[$i]-4) 240 44 29 $choiceColors[$i] $true)
        if($i -lt 2) { Rule $s 50 ($ys[$i]+69) 860 }
    }
    [void](Rect $s 48 430 864 42 $C.PaleBlue)
    [void](Text $s 'Demo: KMP finds 47 occurrences of ERROR 503' 64 440 830 25 17 $C.Ink)
    Notes $s @('All members, 25 seconds plus a short demo. Naive is a practical baseline on trusted high-entropy text. KMP provides the linear worst-case guarantee. Rabin-Karp offers constant auxiliary space and a hashing approach, but is slower in this single-pattern implementation.','At n=1000000,m=20, recomputing the minimum stored runtime in each of twelve configurations gives eight KMP wins and four Naive wins. Do not repeat the earlier nine-of-twelve claim.','Multi-pattern Rabin-Karp and streaming KMP are extensions, not implemented features in this project.','Demo command: ./run_algorithm --algorithm kmp --input data/server_log.txt --pattern "ERROR 503" --repeats 7','On Windows with a suitable interpreter: python src/run_algorithm.py --algorithm kmp --input data/server_log.txt --pattern "ERROR 503"','Suggested speaking total is about 4 minutes 35 seconds before the live demo. Each member should defend their own algorithm and contribution.') @('data/raw_timing_results.csv, scale_n,n=1000000,m=20, twelve family/outcome configurations.','src/run_algorithm.py and data/server_log_ground_truth.json.','Design reference: https://www.slidescarnival.com/template/cordelia-free-presentation-template/216/')

    # Inspect fit before saving. No shape may escape the presentation canvas.
    $overflow=@()
    foreach($slide in $Deck.Slides) {
        foreach($shape in $slide.Shapes) {
            if($shape.Left -lt -1 -or $shape.Top -lt -1 -or ($shape.Left+$shape.Width) -gt 961 -or ($shape.Top+$shape.Height) -gt 541) { $overflow+="Slide $($slide.SlideIndex): $($shape.Name) outside canvas" }
            if($shape.HasTextFrame -and $shape.TextFrame.HasText) {
                if($shape.TextFrame.TextRange.BoundHeight -gt $shape.Height+2) { $overflow+="Slide $($slide.SlideIndex): $($shape.Name) text height $($shape.TextFrame.TextRange.BoundHeight) exceeds shape $($shape.Height)" }
                if($shape.Name -in @('Title','Subtitle','Panel heading') -and $shape.TextFrame.TextRange.Text.Trim().EndsWith('.')) { $overflow+="Slide $($slide.SlideIndex): heading ends with period" }
            }
        }
    }
    if($overflow.Count) { $overflow | Set-Content -Encoding UTF8 (Join-Path $PreviewDirectory 'layout-review.txt') }
    $pptx=Join-Path $outDir 'CS251_Group04_T6_Presentation.pptx'
    $pdf=Join-Path $outDir 'CS251_Group04_T6_Presentation.pdf'
    $Deck.SaveAs($pptx,24)
    $Deck.SaveAs($pdf,32)
    foreach($slide in $Deck.Slides) { $slide.Export((Join-Path $PreviewDirectory ('slide-{0:D2}.png' -f $slide.SlideIndex)),'PNG',1600,900) }
    Write-Output "Saved $pptx"
    Write-Output "Saved $pdf"
    Write-Output "Slides: $($Deck.Slides.Count); native charts: 3; native tables: 2; layout review items: $($overflow.Count)"
    Write-Output "Preview directory: $PreviewDirectory"
} finally {
    if($null -ne $Deck) { $Deck.Close() }
    if($null -ne $app) { $app.Quit() }
}
