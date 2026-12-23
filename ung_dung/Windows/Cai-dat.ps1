$ErrorActionPreference='Stop'
$destination=Join-Path $env:LOCALAPPDATA 'Programs/HAUDocs'
New-Item -ItemType Directory -Path $destination -Force | Out-Null
if([System.IO.Path]::GetFullPath($PSScriptRoot) -ne [System.IO.Path]::GetFullPath($destination)){
    Get-ChildItem -LiteralPath $PSScriptRoot | Copy-Item -Destination $destination -Recurse -Force
}
$shell=New-Object -ComObject WScript.Shell
foreach($path in @((Join-Path ([Environment]::GetFolderPath('Desktop')) 'HAU Docs.lnk'),(Join-Path ([Environment]::GetFolderPath('Programs')) 'HAU Docs.lnk'))){
    $shortcut=$shell.CreateShortcut($path)
    $shortcut.TargetPath=Join-Path $destination 'HAUDocs.exe'
    $shortcut.WorkingDirectory=$destination
    $shortcut.Description='HAU Docs - Quan ly cong van'
    $shortcut.Save()
}
Write-Output 'Da cai HAU Docs. Mo shortcut tren Desktop hoac Start Menu.'
