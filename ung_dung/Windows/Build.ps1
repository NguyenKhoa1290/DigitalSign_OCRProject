param([string]$OutputDirectory)
$ErrorActionPreference='Stop'
if(!$OutputDirectory){$OutputDirectory=Join-Path (Split-Path -Parent $PSScriptRoot) 'PhatHanh/Windows/HAUDocs'}
dotnet publish (Join-Path $PSScriptRoot 'HauDocs.Windows.csproj') -c Release -r win-x64 --self-contained true -o $OutputDirectory -p:DebugType=None -p:DebugSymbols=false
if($LASTEXITCODE -ne 0){throw 'Windows publish failed.'}
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'Cai-dat.ps1') -Destination $OutputDirectory -Force
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'HUONG_DAN.md') -Destination $OutputDirectory -Force
$zip=Join-Path (Split-Path -Parent $OutputDirectory) 'HAUDocs-Windows-x64.zip'
Compress-Archive -Path (Join-Path $OutputDirectory '*') -DestinationPath $zip -Force
Get-FileHash -LiteralPath $zip -Algorithm SHA256 | Select-Object Hash,Path
