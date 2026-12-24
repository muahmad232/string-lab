param(
    [string]$ProjectRoot = (Split-Path $PSScriptRoot -Parent),
    [string]$PreviewDirectory = (Join-Path $env:TEMP 'stringlab-presentation-update/script')
)
$ErrorActionPreference='Stop'
$data=Get-Content -Raw -Encoding UTF8 (Join-Path $PSScriptRoot 'presentation_content.json') | ConvertFrom-Json
[string]$docx=Join-Path $ProjectRoot 'presentation/CS251_Group04_T6_Presentation_Script.docx'
New-Item -ItemType Directory -Path $PreviewDirectory -Force | Out-Null
[string]$pdf=Join-Path $PreviewDirectory 'script-preview.pdf'

function Para([string]$text,[string]$style='Normal',[bool]$bold=$false,[bool]$italic=$false,[double]$size=0) {
    $r=$script:Doc.Range($script:Doc.Content.End-1,$script:Doc.Content.End-1)
    $r.Text=$text+"`r"
    $r.Font.Reset()
    $r.Style=$script:Doc.Styles.Item($style)
    $r.ParagraphFormat.KeepTogether=-1
    if($text -eq 'Say' -or $text -match '^\d:\d\d–\d:\d\d') { $r.ParagraphFormat.KeepWithNext=-1 }
    if($bold) { $r.Font.Bold=-1 }
    if($italic) { $r.Font.Italic=-1 }
    if($size -gt 0) { $r.Font.Size=$size }
    return $r
}
function Heading([string]$text,[int]$level=1) { [void](Para $text ('Heading '+$level)) }
function Bullet([string]$text) { [void](Para $text 'List Bullet') }
function NewPage {
    $r=$script:Doc.Range($script:Doc.Content.End-1,$script:Doc.Content.End-1)
    $r.InsertBreak(7)
}
function Source([string[]]$sources) {
    $r=Para ('Evidence: '+($sources -join '; ')) 'Normal' $false $true 10
    $r.Font.Color=6052956
}
function Table($headers,$rows,$widths) {
    $r=$script:Doc.Range($script:Doc.Content.End-1,$script:Doc.Content.End-1)
    $t=$script:Doc.Tables.Add($r,$rows.Count+1,$headers.Count)
    $t.AllowAutoFit=$false
    $t.Borders.Enable=1
    $t.Borders.OutsideColor=14277081; $t.Borders.InsideColor=14277081
    $t.Range.Font.Name='Times New Roman'; $t.Range.Font.Size=10.5
    $t.Range.ParagraphFormat.SpaceBefore=0; $t.Range.ParagraphFormat.SpaceAfter=3
    $t.Range.ParagraphFormat.KeepWithNext=0
    $t.Range.Cells.VerticalAlignment=1
    $t.TopPadding=4; $t.BottomPadding=4; $t.LeftPadding=6; $t.RightPadding=6
    for($j=1;$j -le $headers.Count;$j++) { $t.Columns.Item($j).Width=$widths[$j-1]; $t.Cell(1,$j).Range.Text=$headers[$j-1] }
    $t.Rows.Item(1).HeadingFormat=-1; $t.Rows.Item(1).Range.Bold=-1
    $t.Rows.Item(1).Shading.BackgroundPatternColor=15921906
    for($i=0;$i -lt $rows.Count;$i++) {
        for($j=0;$j -lt $headers.Count;$j++) { $t.Cell($i+2,$j+1).Range.Text=[string]$rows[$i][$j] }
    }
    $t.Rows.AllowBreakAcrossPages=-1
    [void](Para '')
    return $t
}

Write-Output 'Starting Word document generation'
$word=New-Object -ComObject Word.Application
$Doc=$null
try {
    $word.Visible=$true; $word.WindowState=2; $word.DisplayAlerts=0
    $word.ScreenUpdating=$false
    Write-Output 'Creating native Word document'
    $Doc=$word.Documents.Add()
    $Doc.PageSetup.PaperSize=2
    $Doc.PageSetup.TopMargin=72; $Doc.PageSetup.BottomMargin=72
    $Doc.PageSetup.LeftMargin=72; $Doc.PageSetup.RightMargin=72
    $Doc.PageSetup.HeaderDistance=30; $Doc.PageSetup.FooterDistance=30
    foreach($name in @('Normal','Title','Subtitle','Heading 1','Heading 2','List Bullet','Header','Footer')) {
        $style=$Doc.Styles.Item($name)
        $style.Font.Name='Times New Roman'; $style.Font.Color=0
        $style.ParagraphFormat.SpaceAfter=4; $style.ParagraphFormat.SpaceBefore=0
    }
    $normal=$Doc.Styles.Item('Normal'); $normal.Font.Size=11
    $normal.ParagraphFormat.LineSpacingRule=5; $normal.ParagraphFormat.LineSpacing=12.2
    $normal.ParagraphFormat.KeepWithNext=0; $normal.ParagraphFormat.WidowControl=-1
    $Doc.Styles.Item('Title').Font.Size=18; $Doc.Styles.Item('Title').Font.Bold=-1
    $Doc.Styles.Item('Subtitle').Font.Size=12
    $Doc.Styles.Item('Heading 1').Font.Size=15; $Doc.Styles.Item('Heading 1').Font.Bold=-1
    $Doc.Styles.Item('Heading 1').ParagraphFormat.SpaceBefore=8
    $Doc.Styles.Item('Heading 1').ParagraphFormat.KeepWithNext=-1
    $Doc.Styles.Item('Heading 2').Font.Size=12.5; $Doc.Styles.Item('Heading 2').Font.Bold=-1
    $Doc.Styles.Item('Heading 2').ParagraphFormat.SpaceBefore=6
    $Doc.Styles.Item('Heading 2').ParagraphFormat.KeepWithNext=-1
    $Doc.Styles.Item('List Bullet').Font.Size=10.5
    $Doc.Styles.Item('List Bullet').ParagraphFormat.SpaceAfter=4
    $Doc.Styles.Item('List Bullet').ParagraphFormat.KeepWithNext=0
    foreach($name in @('Title','Heading 1','Heading 2')) { $Doc.Styles.Item($name).ParagraphFormat.Borders.Enable=0 }
    $header=$Doc.Sections.Item(1).Headers.Item(1).Range
    $header.Text='CS-251 Group 04: StringLab speaker notes'; $header.Font.Name='Times New Roman'; $header.Font.Size=9
    $footer=$Doc.Sections.Item(1).Footers.Item(1).Range
    $footer.ParagraphFormat.Alignment=1; $footer.Font.Name='Times New Roman'; $footer.Font.Size=10
    [void]$Doc.Fields.Add($footer,33)

    Write-Output 'Writing overview and timing table'
    # A quick plan precedes three separately usable speaker handouts.
    [void](Para $data.title 'Title')
    [void](Para $data.subtitle 'Subtitle')
    [void](Para 'Timed talk: 4 minutes 50 seconds, including the planned browser demonstrations. Eleven main slides; appendix slides 12 and 13 are optional and hidden during the main slideshow.')
    [void](Para 'Read the Say paragraphs aloud. Demo cues, evidence locators and rehearsal notes are instructions, not spoken text. Timing is a rehearsal target, not a guarantee: allow a ten-second buffer before five minutes.')
    Heading 'Speaking order and ownership'
    foreach($m in $data.members) {
        [void](Para ($m.name+' ('+$m.cms+'): '+$m.range+', '+$m.window+'. '+$m.role+'.') 'Normal' $true)
    }
    Heading 'Slide-by-slide running order'
    $rows=@()
    foreach($s in $data.slides) {
        $short=@{danish='Danish';waleed='Waleed';ahmad='Ahmad'}[$s.owner]
        $rows+=,@([string]$s.number,$short,$s.title,$s.window)
    }
    [void](Table @('Slide','Speaker','Subject','Time') $rows @(43,55,272,98))
    [void](Para 'Speaking assignments follow the original algorithm ownership. They do not reassign development contributions. Keep the algorithm comparison central: React and FastAPI expose and validate the existing Python implementations.')

    $memberNumber=0
    foreach($member in $data.members) {
        Write-Output ('Writing speaker section: '+$member.name)
        $memberNumber++
        NewPage
        Heading ('Member '+$memberNumber+': '+$member.name)
        [void](Para ('CMS '+$member.cms+'. '+$member.range+'. '+$member.window+'. '+$member.seconds+' seconds including cues.') 'Normal' $true)
        foreach($slide in ($data.slides | Where-Object owner -eq $member.id)) {
            if($slide.number -eq 10) {
                NewPage
                Heading ('Member '+$memberNumber+': '+$member.name+' (continued)')
            }
            Heading ('Slide '+$slide.number+': '+$slide.title) 2
            [void](Para ($slide.window+' ('+$slide.seconds+' seconds)') 'Normal' $false $true 10)
            [void](Para 'Say' 'Normal' $true $false 10)
            [void](Para $slide.speech)
            foreach($action in $slide.actions) { Bullet ('Demo cue: '+$action) }
        }
        Source @($data.slides | Where-Object owner -eq $member.id | ForEach-Object sources)
    }

    NewPage
    Heading 'Algorithm rehearsal notes'
    Write-Output 'Writing algorithm rehearsal notes'
    [void](Para 'Preparation only. These explanations expand the short spoken script; do not read this section during the timed presentation. Be ready to trace the examples and relate each bound to the actual loops and data structures.')
    foreach($explanation in $data.explanations) {
        if($explanation.title -like 'KMP:*') { NewPage }
        Heading $explanation.title 2
        foreach($p in $explanation.paragraphs) { [void](Para $p) }
        Source @($explanation.source)
    }
    Heading 'Optional appendix slides' 2
    foreach($a in $data.appendices) {
        $m=$data.members | Where-Object id -eq $a.owner
        [void](Para ('Slide '+$a.number+': '+$a.title+'. Presenter: '+$m.name+'.') 'Normal' $true)
        [void](Para $a.speech)
        Source $a.sources
    }

    NewPage
    Heading 'Live demo runbook'
    Write-Output 'Writing demo runbook'
    [void](Para 'Preflight before the presentation, not on the clock. Keep the slideshow and StringLab browser tab open. Use localhost on the same computer that runs the API; another device has a different loopback address.')
    Bullet 'Start FastAPI from the project root: & ./backend/.venv/Scripts/python.exe backend/run.py --reload'
    Bullet 'Start React from the project root: npm --prefix frontend run dev'
    Bullet 'Open http://127.0.0.1:5173 and confirm Backend connected. API documentation is at http://127.0.0.1:8000/docs.'
    Bullet 'Alternative one-server demo: build with npm --prefix frontend run build, then start FastAPI and open http://127.0.0.1:8000. Build before starting or restart after the first build.'
    Bullet 'Run each planned action once before class. Use the same input sizes and three repetitions. Keep live memory measurement off during the short demonstration.'
    Bullet 'Use Alt+Tab to switch between the slideshow and browser. The two optional appendix slides are hidden; the PDF includes them for reference.'
    Heading 'Danish: playground and overlap check' 2
    [void](Para 'Matching playground > Overlapping matches > Naive > Run algorithm. Expected text: abababababa. Pattern: aba. Expected positions: [0, 2, 4, 6, 8]. If using the shorter slide example ababa instead, the output is [0, 2]. Do not confuse the two inputs.')
    Heading 'Waleed: log check and optional collision trace' 2
    [void](Para 'Server-log case study > select only KMP > ERROR 503 > Search server log. Expect 47 matches and a ground-truth validation message. The first shown match is at line 104. Offsets are zero-based ASCII byte positions; line numbers are one-based. A signature identifies a matching record, not proof of an actual attack.')
    [void](Para 'Optional extra, outside the timed plan: Matching playground > Rabin–Karp. Enter text cbab, pattern ab, hash modulus 2, then run. Expect [2], two hash hits, one spurious hit rejected and three verification comparisons. Step the trace to show why cb is not a returned match.')
    Heading 'Ahmad: KMP trace and final comparison' 2
    [void](Para 'Optional KMP replay: Matching playground > Repeated prefix > KMP > Run algorithm. Pattern ababd has prefix table [0, 0, 1, 2, 0] and matches at index 10. The trace shows fallback at text index 4 without backing up the text. Use Fast playback if showing it during questions.')
    [void](Para 'Timed comparison: Live comparison > all three algorithms. Ordinary text uses English prose, n=25,000, m=20, successful search, seed 251. Run it. Then Adverse near match uses n=10,000, m=100, unsuccessful search, seed 251. Run again. Keep repetitions at 3. Show how the relative bars differ; do not claim a predetermined fastest algorithm or fixed live time.')
    Heading 'If the live run is delayed' 2
    [void](Para 'Do not increase input sizes on the spot. Reduce n, m or repetitions if the API skips a workload. If the server is unavailable, clearly say that the next chart is recorded evidence, show slide 10 or appendix 13, and explain the verified matching examples from the diagrams. Never present recorded values as a successful live execution.')
    Source @('backend/README.md; frontend/README.md; frontend/src/App.tsx, quick setups; backend/engine.py, limits')

    NewPage
    Heading 'Viva preparation'
    Write-Output 'Writing viva preparation'
    [void](Para 'Preparation only. Answer the question asked, then point to the relevant code, trace or evidence. Every member should understand the whole comparison as well as their own algorithm.')
    $questionNumber=0
    foreach($qa in $data.viva) {
        $questionNumber++
        if($questionNumber -eq 7) { NewPage; Heading 'Viva preparation (continued)' }
        Heading $qa[0] 2
        [void](Para $qa[1])
    }
    Source @('src/algorithms.py; backend/engine.py; backend/main.py; data/server_log_ground_truth.json; raw experimental CSV files')

    Heading 'Source map' 2
    [void](Para 'These repository-relative references keep the script traceable to the actual project. The presentation and script use a shared content file so slide numbers, spoken paragraphs and ownership stay aligned.')
    $links=@(
        @('Original algorithms','../src/algorithms.py'),
        @('API and measurement guide','../backend/README.md'),
        @('Frontend and demo guide','../frontend/README.md'),
        @('Timing evidence','../data/raw_timing_results.csv'),
        @('Collision evidence','../data/raw_collision_results.csv'),
        @('Memory evidence','../data/raw_memory_results.csv'),
        @('Planted case-study positions','../data/server_log_ground_truth.json')
    )
    foreach($link in $links) {
        $r=Para $link[0]
        $r.End=$r.End-1
        [void]$Doc.Hyperlinks.Add($r,$link[1])
    }

    Write-Output 'Saving and rendering Word script'
    $word.ScreenUpdating=$true
    $Doc.SaveAs([ref]$docx,[ref]16)
    Write-Output 'DOCX saved; exporting page-layout preview'
    $Doc.SaveAs([ref]$pdf,[ref]17)
    Write-Output "Word script: $docx"
    Write-Output "Rendered PDF: $pdf"
} finally {
    if($null -ne $Doc) { $Doc.Close(0) }
    $word.Quit()
}
