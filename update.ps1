# Mambo: version info. Updates now come from GitHub inside the app (Settings > About).
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$file = Join-Path $root "mambo\__init__.py"
if ((Test-Path $file) -and ((Get-Content $file -Raw) -match '__version__\s*=\s*"([^"]+)"')) {
    Write-Host "Mambo $($Matches[1])" -ForegroundColor Green
}
Write-Host "Обновление: Настройки -> О приложении -> Обновить сейчас (или галочка 'Автообновление')."
Write-Host "Вручную: распакуй новый zip поверх этой папки (mambo\custom\ и run.bat не трогай)."
