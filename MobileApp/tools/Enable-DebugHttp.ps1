param([string]$Manifest = (Join-Path $PSScriptRoot '..\android\app\src\main\AndroidManifest.xml'))
if (-not (Test-Path -LiteralPath $Manifest)) { throw "Android manifest табылмады: $Manifest" }
$content = Get-Content -LiteralPath $Manifest -Raw
if ($content -notmatch 'usesCleartextTraffic') {
  $content = $content -replace '<application', '<application android:usesCleartextTraffic="true"'
  Set-Content -LiteralPath $Manifest -Value $content -Encoding utf8
}
Write-Host 'Жергілікті HTTP API-ге debug рұқсаты берілді. Өндірісте HTTPS қолданыңыз.'
