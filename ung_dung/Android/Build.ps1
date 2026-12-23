param(
    [string]$AndroidJar,
    [string]$BuildTools,
    [string]$JavaHome=$env:JAVA_HOME,
    [string]$OutputDirectory,
    [switch]$TestWebView
)
$ErrorActionPreference='Stop'
$project=$PSScriptRoot
$suite=Split-Path -Parent $project
$workspace=Split-Path -Parent $suite
if(!$AndroidJar){
    $candidates=@(
        (Join-Path $env:LOCALAPPDATA 'Android/Sdk/platforms/android-35/android.jar'),
        (Join-Path $workspace 'outputs/native-apps/toolchain/platform/android-35/android.jar')
    )
    if($env:ANDROID_HOME){$candidates=@((Join-Path $env:ANDROID_HOME 'platforms/android-35/android.jar'))+$candidates}
    $AndroidJar=$candidates | Where-Object {Test-Path -LiteralPath $_} | Select-Object -First 1
}
if(!$BuildTools){
    $candidates=@((Join-Path $env:LOCALAPPDATA 'Android/Sdk/build-tools/35.0.0'),(Join-Path $env:USERPROFILE 'Tools/android/android-14'))
    if($env:ANDROID_HOME){$candidates=@((Join-Path $env:ANDROID_HOME 'build-tools/35.0.0'))+$candidates}
    $BuildTools=$candidates | Where-Object {Test-Path -LiteralPath (Join-Path $_ 'aapt2.exe')} | Select-Object -First 1
}
if(!$JavaHome){$JavaHome=Split-Path -Parent (Split-Path -Parent (Get-Command javac.exe -ErrorAction Stop).Source)}
if(!$AndroidJar -or !(Test-Path -LiteralPath $AndroidJar)){throw 'Missing Android API 35 android.jar. Set -AndroidJar.'}
if(!$BuildTools -or !(Test-Path -LiteralPath (Join-Path $BuildTools 'd8.bat'))){throw 'Missing Android build-tools. Set -BuildTools.'}
if($TestWebView -and !$OutputDirectory){throw 'Test builds require a separate -OutputDirectory outside PhatHanh.'}
if(!$OutputDirectory){$OutputDirectory=Join-Path $suite 'PhatHanh/Android'}
if($TestWebView -and [IO.Path]::GetFullPath($OutputDirectory).StartsWith([IO.Path]::GetFullPath((Join-Path $suite 'PhatHanh')),[StringComparison]::OrdinalIgnoreCase)){throw 'Do not place test builds in PhatHanh.'}
$build=Join-Path $project $(if($TestWebView){'build-test'}else{'build'})
$assets=Join-Path $build 'assets'
foreach($dir in @($build,$assets,(Join-Path $build 'generated'),(Join-Path $build 'classes'),(Join-Path $build 'dex'),$OutputDirectory)){New-Item -ItemType Directory -Path $dir -Force | Out-Null}
Copy-Item -LiteralPath (Join-Path $suite 'Shared/native.js') -Destination $assets -Force
Copy-Item -LiteralPath (Join-Path $suite 'Shared/viewport.js') -Destination $assets -Force
foreach($legacyName in @('keyboard.js','input-focus.js')){
    $legacyKeyboard=Join-Path $assets $legacyName
    if(Test-Path -LiteralPath $legacyKeyboard -PathType Leaf){Remove-Item -LiteralPath $legacyKeyboard}
}
Copy-Item -LiteralPath (Join-Path $suite 'Shared/pdf') -Destination $assets -Recurse -Force
function Invoke-Checked([string]$Executable,[string[]]$Arguments){
    & $Executable @Arguments
    if($LASTEXITCODE -ne 0){throw "Build step failed: $Executable ($LASTEXITCODE)"}
}
Invoke-Checked (Join-Path $BuildTools 'aapt2.exe') @('compile','--dir',(Join-Path $project 'res'),'-o',(Join-Path $build 'resources.zip'))
Invoke-Checked (Join-Path $BuildTools 'aapt2.exe') @('link','-o',(Join-Path $build 'base.apk'),'--manifest',(Join-Path $project 'AndroidManifest.xml'),'-I',$AndroidJar,'--java',(Join-Path $build 'generated'),'-A',$assets,(Join-Path $build 'resources.zip'))
$sourceFiles=Get-ChildItem -LiteralPath (Join-Path $project 'src') -Filter '*.java' -Recurse
if($TestWebView){
    $sourceFiles=$sourceFiles | Where-Object Name -ne 'BuildConfig.java'
    $debugClass=Join-Path $build 'generated/vn/hau/documents/BuildConfig.java'
    New-Item -ItemType Directory -Path (Split-Path -Parent $debugClass) -Force | Out-Null
    [IO.File]::WriteAllText($debugClass,'package vn.hau.documents; public final class BuildConfig { public static final boolean DEBUG = true; }',[Text.UTF8Encoding]::new($false))
}
$sources=@($sourceFiles | ForEach-Object FullName)+@(Get-ChildItem -LiteralPath (Join-Path $build 'generated') -Filter '*.java' -Recurse | ForEach-Object FullName)
$sourceList=Join-Path $build 'sources.txt'
[System.IO.File]::WriteAllLines($sourceList,($sources | ForEach-Object {'"'+$_.Replace('\','/')+'"'}),[System.Text.UTF8Encoding]::new($false))
Invoke-Checked (Join-Path $JavaHome 'bin/javac.exe') @('--release','8','-encoding','UTF-8','-classpath',$AndroidJar,'-d',(Join-Path $build 'classes'),('@'+$sourceList))
Invoke-Checked (Join-Path $JavaHome 'bin/jar.exe') @('--create','--file',(Join-Path $build 'classes.jar'),'-C',(Join-Path $build 'classes'),'.')
$previousJava=$env:JAVA_HOME
try{
    $env:JAVA_HOME=$JavaHome
    Invoke-Checked (Join-Path $BuildTools 'd8.bat') @('--release','--min-api','29','--lib',$AndroidJar,'--output',(Join-Path $build 'dex'),(Join-Path $build 'classes.jar'))
}finally{$env:JAVA_HOME=$previousJava}
Copy-Item -LiteralPath (Join-Path $build 'base.apk') -Destination (Join-Path $build 'unsigned.apk') -Force
Add-Type -AssemblyName System.IO.Compression.FileSystem
Add-Type -AssemblyName System.IO.Compression
$archive=[System.IO.Compression.ZipFile]::Open((Join-Path $build 'unsigned.apk'),[System.IO.Compression.ZipArchiveMode]::Update)
try{[System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($archive,(Join-Path $build 'dex/classes.dex'),'classes.dex') | Out-Null}finally{$archive.Dispose()}
Invoke-Checked (Join-Path $BuildTools 'zipalign.exe') @('-f','4',(Join-Path $build 'unsigned.apk'),(Join-Path $build 'aligned.apk'))
$private=Join-Path $suite '.private'
New-Item -ItemType Directory $private -Force | Out-Null
$keyStore=Join-Path $private 'android-signing.jks'
$passwordFile=Join-Path $private 'android-signing.password'
if(!(Test-Path -LiteralPath $keyStore)){
    if(!(Test-Path -LiteralPath $passwordFile)){
        $random=[byte[]]::new(36); $rng=[System.Security.Cryptography.RandomNumberGenerator]::Create();try{$rng.GetBytes($random)}finally{$rng.Dispose()}
        [System.IO.File]::WriteAllText($passwordFile,[Convert]::ToBase64String($random),[System.Text.UTF8Encoding]::new($false))
    }
    Invoke-Checked (Join-Path $JavaHome 'bin/keytool.exe') @('-genkeypair','-keystore',$keyStore,'-storetype','JKS','-alias','hau-docs','-keyalg','RSA','-keysize','3072','-validity','10000','-storepass:file',$passwordFile,'-keypass:file',$passwordFile,'-dname','CN=HAU Docs Local Distribution, O=HAU Docs, C=VN','-noprompt')
}
if(!(Test-Path -LiteralPath $passwordFile)){throw 'Signing password file missing. Restore it with the existing signing key.'}
$manifest=[xml](Get-Content -LiteralPath (Join-Path $project 'AndroidManifest.xml') -Raw)
$version=$manifest.manifest.GetAttribute('versionName','http://schemas.android.com/apk/res/android')
$apk=Join-Path $OutputDirectory ('HAUDocs-'+$version+$(if($TestWebView){'-test.apk'}else{'.apk'}))
try{
    $env:JAVA_HOME=$JavaHome
    Invoke-Checked (Join-Path $BuildTools 'apksigner.bat') @('sign','--ks',$keyStore,'--ks-key-alias','hau-docs','--ks-pass',('file:'+$passwordFile),'--v4-signing-enabled','false','--out',$apk,(Join-Path $build 'aligned.apk'))
    Invoke-Checked (Join-Path $BuildTools 'apksigner.bat') @('verify','--verbose','--print-certs',$apk)
}finally{$env:JAVA_HOME=$previousJava}
Get-FileHash -LiteralPath $apk -Algorithm SHA256 | Select-Object Hash,Path
