# StudySupporter v4.1 - Kurulum Betiği

Write-Host "[StudySupporter] Kurulum basliyor..." -ForegroundColor Cyan

# Check if py is available
$py_exists = Get-Command "py" -ErrorAction SilentlyContinue

if (-not $py_exists) {
    Write-Host "[Hata] Python (py launcher) bulunamadi. Lutfen Python'un kurulu oldugundan emin olun." -ForegroundColor Red
    exit 1
}

Write-Host "[StudySupporter] Sanal ortam (venv) olusturuluyor..." -ForegroundColor Yellow
py -3.11 -m venv venv

if (-not (Test-Path "venv\Scripts\python.exe")) {
    Write-Host "[Hata] Sanal ortam olusturulamadi!" -ForegroundColor Red
    exit 1
}

Write-Host "[StudySupporter] Gerekli paketler kuruluyor (bu islem biraz surebilir)..." -ForegroundColor Yellow
& .\venv\Scripts\python.exe -m pip install --upgrade pip
& .\venv\Scripts\python.exe -m pip install -r requirements.txt

Write-Host "[StudySupporter] Kurulum basariyla tamamlandi!" -ForegroundColor Green
Write-Host "Uygulamayi baslatmak icin 'başlat.bat' dosyasini calistirabilirsiniz." -ForegroundColor Cyan
