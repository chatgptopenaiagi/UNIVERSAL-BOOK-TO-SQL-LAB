[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Reader,
    [Parameter(Mandatory)][string]$Stage,
    [Parameter(Mandatory)][string]$Edition,
    [Parameter(Mandatory)][string]$Jdk,
    [Parameter(Mandatory)][string]$Gradle,
    [Parameter(Mandatory)][string]$Sdk,
    [Parameter(Mandatory)][string]$Python314,
    [switch]$Prepared
)
$ErrorActionPreference='Stop'
$lab=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$stageRoot=[IO.Path]::GetFullPath($Stage)
if (!$stageRoot.StartsWith((Join-Path $lab '.work\'),[StringComparison]::OrdinalIgnoreCase)) {throw 'Use a workspace-local .work stage'}
$src=Join-Path (Resolve-Path $Reader) 'android'
if (!$Prepared) {
    if(Test-Path $stageRoot){throw 'Choose a new stage'}
    New-Item -ItemType Directory -Path "$stageRoot\app\build","$stageRoot\home","$stageRoot\android-home","$stageRoot\gradle-home\caches\modules-2","$stageRoot\sdk\platforms","$stageRoot\sdk\build-tools" | Out-Null
    foreach($name in 'build.gradle','settings.gradle','gradle.properties','gradlew.bat'){Copy-Item -LiteralPath "$src\$name" -Destination $stageRoot}
    Copy-Item -LiteralPath "$src\app\build.gradle" -Destination "$stageRoot\app"
    Copy-Item -LiteralPath "$src\app\src" -Destination "$stageRoot\app" -Recurse
    Copy-Item -LiteralPath "$src\app\build\piperInputs" -Destination "$stageRoot\app\build" -Recurse
    Copy-Item -LiteralPath "$Sdk\platforms\android-36" -Destination "$stageRoot\sdk\platforms" -Recurse
    Copy-Item -LiteralPath "$Sdk\build-tools\36.0.0" -Destination "$stageRoot\sdk\build-tools" -Recurse
    foreach($name in 'platform-tools','licenses'){Copy-Item -LiteralPath "$Sdk\$name" -Destination "$stageRoot\sdk" -Recurse}
    foreach($name in 'files-2.1','metadata-2.107'){Copy-Item -LiteralPath "$env:USERPROFILE\.gradle\caches\modules-2\$name" -Destination "$stageRoot\gradle-home\caches\modules-2" -Recurse}
}
New-Item -ItemType Directory -Force "$stageRoot\app\src\androidTest\assets","$stageRoot\app\src\androidTest\java\com\freebiblereader\tests"|Out-Null
Copy-Item -LiteralPath "$lab\tests\android\ReaderAcceptance.java" -Destination "$stageRoot\app\src\androidTest\java\com\freebiblereader\tests\ReaderAcceptance.java"
Copy-Item -LiteralPath "$lab\tests\android\reader_acceptance.py" -Destination "$stageRoot\app\src\androidTest\assets\reader_acceptance.py"
Copy-Item -LiteralPath (Resolve-Path $Edition) -Destination "$stageRoot\app\src\androidTest\assets\edition.sqlite"
$env:JAVA_HOME=$Jdk
$env:GRADLE_HOME=$Gradle
$env:GRADLE_USER_HOME="$stageRoot\gradle-home"
$env:ANDROID_USER_HOME="$stageRoot\android-home"
$env:ANDROID_HOME="$stageRoot\sdk"
$env:FBR_BUILD_PYTHON=$Python314
$env:PYTHONDONTWRITEBYTECODE='1'
Push-Location $stageRoot
try {
    & .\gradlew.bat --offline --no-daemon --max-workers=1 "-Duser.home=$stageRoot\home" '-Dorg.gradle.jvmargs=-Xmx1400m -Dfile.encoding=UTF-8' -PregenesisCandidate :app:assembleCompleteRelease :app:assembleCompleteReleaseAndroidTest
    if($LASTEXITCODE){throw "Gradle failed with exit code $LASTEXITCODE"}
} finally {Pop-Location}
