param([Parameter(Mandatory=$true)][string]$InputPath,[Parameter(Mandatory=$true)][string]$PdfPath,[switch]$RefreshFields)
$ErrorActionPreference='Stop'
$source=(Resolve-Path -LiteralPath $InputPath).Path
$pdf=[System.IO.Path]::GetFullPath($PdfPath)
$word=$null; $document=$null; $initialDocuments=0
try {
    $word=New-Object -ComObject Word.Application
    $initialDocuments=$word.Documents.Count
    if($initialDocuments -eq 0){$word.Visible=$false}
    $word.DisplayAlerts=0
    $word.AutomationSecurity=3
    $document=$word.Documents.Open($source,$false,(-not $RefreshFields.IsPresent),$false)
    if($RefreshFields){
        foreach($toc in $document.TablesOfContents){$toc.Update()}
        foreach($tof in $document.TablesOfFigures){$tof.Update()}
        [void]$document.Fields.Update()
        foreach($section in $document.Sections){
            foreach($header in $section.Headers){[void]$header.Range.Fields.Update()}
            foreach($footer in $section.Footers){[void]$footer.Range.Fields.Update()}
        }
        $document.Repaginate()
        $document.Save()
    }
    $document.ExportAsFixedFormat($pdf,17)
    Write-Output ('Exported pages: '+$document.ComputeStatistics(2))
} finally {
    [object]$doNotSave=0; [object]$missing=[Type]::Missing
    if($document -ne $null){try{$document.Close([ref]$doNotSave,[ref]$missing,[ref]$missing)}finally{[void][Runtime.InteropServices.Marshal]::ReleaseComObject($document)}}
    if($word -ne $null){try{if($initialDocuments -eq 0){$word.Quit([ref]$doNotSave,[ref]$missing,[ref]$missing)}}finally{[void][Runtime.InteropServices.Marshal]::ReleaseComObject($word)}}
    [GC]::Collect();[GC]::WaitForPendingFinalizers()
}
