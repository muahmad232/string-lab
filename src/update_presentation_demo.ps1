param(
    [string]$ProjectRoot = (Split-Path $PSScriptRoot -Parent),
    [string]$PreviewDirectory = (Join-Path $env:TEMP 'stringlab-presentation-update/slides'),
    [switch]$RenderOnly
)
$ErrorActionPreference='Stop'
# Reuse the existing design helpers without executing the legacy slide builder.
$library=[IO.File]::ReadAllText((Join-Path $PSScriptRoot 'redesign_presentation.ps1'),[Text.Encoding]::UTF8)
$first=$library.IndexOf('$ErrorActionPreference')
$last=$library.IndexOf('$outDir=Join-Path')
if($first -lt 0 -or $last -le $first) { throw 'Presentation design helpers not found.' }
. ([scriptblock]::Create($library.Substring($first,$last-$first)))
$content=Get-Content -Raw -Encoding UTF8 (Join-Path $PSScriptRoot 'presentation_content.json') | ConvertFrom-Json
$outDir=Join-Path $ProjectRoot 'presentation'
$pptx=Join-Path $outDir 'CS251_Group04_T6_Presentation.pptx'
$pdf=Join-Path $outDir 'CS251_Group04_T6_Presentation.pdf'
New-Item -ItemType Directory -Path $PreviewDirectory -Force | Out-Null
$backup=Join-Path (Split-Path $PreviewDirectory -Parent) 'before-update.pptx'
if(!(Test-Path $backup)) { Copy-Item -LiteralPath $pptx -Destination $backup }

function Header($s,$title,$subtitle,$owner,$source) {
    while($s.Shapes.Count -gt 0) { $s.Shapes.Item(1).Delete() }
    $s.FollowMasterBackground=0; $s.Background.Fill.ForeColor.RGB=(Color $C.Paper)
    [void](Text $s $title 48 35 864 52 32 $C.Ink $true 1 'Title')
    [void](Text $s $subtitle 49 94 860 33 16 $C.Muted $false 1 'Subtitle')
    [void](Text $s $owner 48 485 864 17 10 $C.Muted)
    [void](Text $s $source 48 506 815 17 9 $C.Muted $false 1 'Source')
}
function Cells($s,$value,$x,$y,$size=34,$selected=-1,$fill=$C.White,$color=$C.Ink) {
    for($i=0;$i -lt $value.Length;$i++) {
        $bg=$fill; $fg=$color
        if($i -eq $selected) { $bg='FCE8E1'; $fg=$C.Coral }
        [void](Rect $s ($x+$i*$size) $y ($size-4) ($size-4) $bg $C.Line)
        [void](Text $s ([string]$value[$i]) ($x+$i*$size) ($y+4) ($size-4) ($size-9) 20 $fg $true 2)
    }
}
function Arrow($s,$x1,$y1,$x2,$y2,$color=$C.Muted) {
    $a=$s.Shapes.AddConnector(1,$x1,$y1,$x2,$y2)
    $a.Line.ForeColor.RGB=(Color $color); $a.Line.Weight=1.5; $a.Line.EndArrowheadStyle=3
    return $a
}

$app=New-Object -ComObject PowerPoint.Application
$Deck=$null
try {
    $app.Visible=-1; $app.WindowState=2
    $Deck=$app.Presentations.Open($pptx,0,0,-1)
    if(!$RenderOnly) {
        $slides=@{}
        if($Deck.Slides.Count -eq 9) {
            $original=@('cover','problem','summary','method','english','adverse','collisions','case_study','conclusion')
            for($i=0;$i -lt $original.Count;$i++) { $slides[$original[$i]]=$Deck.Slides.Item($i+1); $slides[$original[$i]].Name='SL_'+$original[$i] }
            foreach($key in @('architecture','naive','rabin_karp','kmp')) {
                $slides[$key]=$Deck.Slides.Add($Deck.Slides.Count+1,12)
                $slides[$key].Name='SL_'+$key
            }
        } elseif($Deck.Slides.Count -eq 13) {
            foreach($s in $Deck.Slides) { $slides[$s.Name.Substring(3)]=$s }
        } else { throw 'Expected the existing 9-slide deck or its 13-slide StringLab update.' }

        # Preserve the cover, charts and editable evidence tables from the source.
        $s=$slides.cover
        foreach($shape in $s.Shapes) {
            if($shape.HasTextFrame -and $shape.TextFrame.HasText -and ($shape.Name -eq 'Subtitle')) {
                $shape.TextFrame.TextRange.Text='StringLab: a live algorithm workbench'
                $shape.TextFrame.TextRange.Font.Size=22
                $shape.Height=35
            }
        }

        # Architecture: three editable components, with an explicit execution boundary.
        $s=$slides.architecture
        Header $s 'One interface, original Python algorithms' 'React controls the demo. Python performs every algorithm run' 'Presenter: Syed Danish Abbas / architecture' 'Source: StringLab React client, FastAPI routes and execution worker'
        $xs=@(50,370,690); $labels=@('React','FastAPI','Algorithms')
        $bodies=@("Choose input`rChoose algorithm`rInspect results", "Validate request`rIsolate execution`rReturn JSON", "Naive`rRabin-Karp`rKMP")
        for($i=0;$i -lt 3;$i++) {
            [void](Rect $s $xs[$i] 175 220 173 $(if($i -eq 1){$C.PaleTeal}else{$C.White}) $C.Line)
            [void](Text $s $labels[$i] ($xs[$i]+16) 192 190 36 25 $C.Ink $true 1 'Panel heading')
            [void](Text $s $bodies[$i] ($xs[$i]+16) 244 190 88 19 $C.Muted)
        }
        [void](Arrow $s 281 260 355 260)
        [void](Arrow $s 601 260 675 260)
        [void](Text $s 'POST /api/run     POST /api/compare     POST /api/trace' 50 383 860 30 18 $C.Teal $true)
        [void](Text $s 'JSON results: match offsets, median time and separate counters' 50 428 860 28 19 $C.Ink)

        # Naive: the three valid alignments are visible without pseudocode paragraphs.
        $s=$slides.naive
        Header $s 'Naive checks every alignment' 'Text ababa, pattern aba. Advance by one position after each attempt' 'Presenter: Syed Danish Abbas / Naive' 'Source: original naive_search implementation and hand-checkable cases'
        for($i=0;$i -lt 3;$i++) {
            $x=50+300*$i
            [void](Text $s ('Shift '+$i) $x 155 260 28 20 $C.Ink $true 1 'Panel heading')
            Cells $s 'ababa' $x 206 38
            Cells $s 'aba' ($x+38*$i) 264 38 $(if($i -eq 1){0}else{-1}) $C.PaleTeal $C.Teal
            [void](Text $s $(if($i -eq 1){'Mismatch, reject'}else{'Match, record '+$i}) $x 329 265 32 19 $(if($i -eq 1){$C.Coral}else{$C.Teal}) $true)
        }
        Rule $s 50 391 860
        [void](Text $s 'O(nm) worst-case time' 50 415 410 34 23 $C.Ink $true)
        [void](Text $s 'O(1) auxiliary space' 515 415 395 34 23 $C.Ink $true)
        [void](Text $s 'Live demo: Matching playground / Overlapping matches' 50 456 860 25 16 $C.Muted)

        # Rabin-Karp: a deliberately small modulus makes exact verification visible.
        $s=$slides.rabin_karp
        Header $s 'Rabin-Karp filters with a rolling hash' 'Text cbab, pattern ab, base 256, modulus 2. Only index 2 is a match' 'Presenter: Muhammad Waleed Younas / Rabin-Karp' 'Source: original rolling-hash search and the verified backend trace'
        $windows=@('cb','ba','ab'); $hashes=@('0','1','0'); $outcomes=@('Hash hit, reject cb','Hash differs, skip','Hash hit, accept ab')
        for($i=0;$i -lt 3;$i++) {
            $x=50+300*$i
            [void](Text $s ('Window '+$i) $x 156 265 30 20 $C.Ink $true 1 'Panel heading')
            Cells $s $windows[$i] $x 205 54
            [void](Text $s ('Hash '+$hashes[$i]) $x 280 265 42 28 $C.Blue $true)
            [void](Text $s $outcomes[$i] $x 339 265 40 18 $(if($i -eq 0){$C.Coral}elseif($i -eq 2){$C.Teal}else{$C.Muted}) $true)
        }
        Rule $s 50 396 860
        [void](Text $s 'Roll the hash in O(1). Verify characters on every hash hit' 50 418 860 35 22 $C.Ink $true)
        [void](Text $s 'O(nm) worst-case time, O(1) auxiliary space' 50 457 860 26 17 $C.Muted)

        # KMP: show the actual prefix function, then explain a concrete fallback.
        $s=$slides.kmp
        Header $s 'KMP reuses the longest matching border' 'Pattern ababd. A border is both a proper prefix and a suffix' 'Presenter: Muhammad Ahmad / KMP' 'Source: original prefix-function builder, KMP search and verified trace'
        [void](Text $s 'Pattern' 50 161 120 30 18 $C.Muted)
        Cells $s 'ababd' 185 151 44
        [void](Text $s 'Prefix table' 50 219 130 30 18 $C.Muted)
        Cells $s '00120' 185 211 44 -1 $C.PaleTeal $C.Teal
        [void](Text $s 'Text' 50 290 120 30 18 $C.Muted)
        Cells $s 'ababcabcabababd' 50 331 34 4
        [void](Text $s 'At text[4] = c, the expected d mismatches' 50 382 620 27 17 $C.Muted)
        [void](Text $s 'Fallback prefix length' 570 158 340 32 20 $C.Ink $true 1 'Panel heading')
        foreach($item in @(@(4,590),@(2,705),@(0,820))) {
            [void](Rect $s $item[1] 211 62 54 $C.PaleTeal)
            [void](Text $s ([string]$item[0]) $item[1] 220 62 39 28 $C.Teal $true 2)
        }
        [void](Arrow $s 660 237 696 237 $C.Teal)
        [void](Arrow $s 775 237 811 237 $C.Teal)
        [void](Text $s 'The text index stays at 4' 570 282 340 31 19 $C.Teal $true)
        Rule $s 50 426 860
        [void](Text $s 'O(n + m) time, O(m) auxiliary space' 50 448 860 34 25 $C.Ink $true)

        # Separate the two data tracks rather than implying live times reproduce the report.
        $s=$slides.method
        Header $s 'Keep recorded evidence separate from live runs' 'Same algorithms, different evidence tracks and execution environments' 'Presenter: Muhammad Ahmad / experiments' 'Source: original raw CSV results, StringLab API and execution worker'
        [void](Text $s 'Recorded experiments' 50 160 410 38 25 $C.Ink $true 1 'Panel heading')
        [void](Text $s "Original CSV files`rOriginal WSL2 environment`rFive text sizes, four pattern lengths`rSeed 251" 50 221 410 159 21 $C.Muted)
        [void](Rect $s 485 163 1 241 $C.Line)
        [void](Text $s 'Live demonstration' 535 160 375 38 25 $C.Ink $true 1 'Panel heading')
        [void](Text $s "Current machine`rChoose inputs and algorithms`rMedian of selected repetitions`r12-second worker deadline" 535 221 375 159 21 $C.Muted)
        [void](Text $s 'Generation, I/O, validation and metrics stay outside timed runs' 50 434 860 39 22 $C.Teal $true)

        # Update the final demo cue while retaining the source decision guide.
        $s=$slides.conclusion
        foreach($shape in $s.Shapes) {
            if($shape.HasTextFrame -and $shape.TextFrame.HasText) {
                $value=$shape.TextFrame.TextRange.Text
                if($value.StartsWith('Constant auxiliary memory')) { $shape.TextFrame.TextRange.Text='Hash candidates with exact verification' }
                if($value.StartsWith('Demo: KMP finds')) { $shape.TextFrame.TextRange.Text='Live comparison: English prose and an adverse near match' }
            }
        }

        # Shared owner labels and the same spoken script in native slide notes.
        foreach($entry in $content.slides) {
            $s=$slides[$entry.key]
            $member=$content.members | Where-Object id -eq $entry.owner
            foreach($shape in $s.Shapes) {
                if($shape.HasTextFrame -and $shape.TextFrame.HasText -and [math]::Abs($shape.Top-485) -lt 1) {
                    $shape.TextFrame.TextRange.Text='Presenter: '+$member.name+' / '+$entry.window
                }
            }
            Notes $s @(("Timing: "+$entry.window+". "+$entry.seconds+" seconds, including any demo action."),$entry.speech,($entry.actions -join ' ')) $entry.sources
            $s.SlideShowTransition.Hidden=0
        }
        foreach($entry in $content.appendices) {
            $s=$slides[$entry.key]
            $member=$content.members | Where-Object id -eq $entry.owner
            foreach($shape in $s.Shapes) {
                if($shape.HasTextFrame -and $shape.TextFrame.HasText) {
                    if($shape.Name -eq 'Title') { $shape.TextFrame.TextRange.Text=$entry.title }
                    if([math]::Abs($shape.Top-485) -lt 1) { $shape.TextFrame.TextRange.Text='Optional appendix / Presenter: '+$member.name }
                }
            }
            Notes $s @('Optional appendix, not part of the timed 4:50 talk. Presenter: '+$member.name,$entry.speech) $entry.sources
            $s.SlideShowTransition.Hidden=-1
        }
        $order=@($content.slides | ForEach-Object key)+@($content.appendices | ForEach-Object key)
        for($i=0;$i -lt $order.Count;$i++) { $slides[$order[$i]].MoveTo($i+1) }

        # The reused slides retain their checked geometry. New text boxes have
        # explicit bounds in the shared Text helper, including AutoSize=None.
        $Deck.Save()
    }
    $hidden=@()
    foreach($s in $Deck.Slides) {
        if($s.SlideShowTransition.Hidden) { $hidden+=,$s; $s.SlideShowTransition.Hidden=0 }
        $s.Export((Join-Path $PreviewDirectory ('slide-{0:D2}.png' -f $s.SlideIndex)),'PNG',1600,900)
    }
    $Deck.SaveAs($pdf,32)
    foreach($s in $hidden) { $s.SlideShowTransition.Hidden=-1 }
    $Deck.SaveAs($pptx,24)
    Write-Output "Updated deck: $pptx"
    Write-Output "PDF export: $pdf"
    Write-Output "Main slides: 11. Hidden optional appendices: 2. Main talk: 4:50."
    Write-Output "Slide previews: $PreviewDirectory"
} finally {
    if($null -ne $Deck) { $Deck.Close() }
    $app.Quit()
}
