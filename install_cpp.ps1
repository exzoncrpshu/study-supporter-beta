# C++ Build Tools Kurulum Betiği
# Bu betik yönetici izinleriyle çalışmalıdır.

if (-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Warning "Bu betigin Yönetici (Administrator) olarak calistirilmasi gerekiyor. Yeniden baslatiliyor..."
    Start-Process powershell -ArgumentList "-ExecutionPolicy Bypass -NoProfile -File `"$PSCommandPath`"" -Verb RunAs
    exit
}

Write-Host "[StudySupporter] Microsoft Visual Studio C++ Build Tools kuruluyor..." -ForegroundColor Yellow
Write-Host "Bu islem biraz surebilir ve arka planda gerceklesecektir. Lutfen bekleyin." -ForegroundColor Cyan

# Winget uzerinden gerekli is yukleriyle beraber kur
$process = Start-Process -FilePath "winget" -ArgumentList "install --id Microsoft.VisualStudio.2022.BuildTools --silent --override `"--quiet --wait --norestart --nocache --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended`" --accept-package-agreements --accept-source-agreements" -Wait -PassThru

if ($process.ExitCode -eq 0 -or $process.ExitCode -eq 3010) {
    Write-Host "[Basarili] C++ Build Tools basariyla kuruldu!" -ForegroundColor Green
    if ($process.ExitCode -eq 3010) {
        Write-Host "Kurulumun tamamlanmasi icin bilgisayarinizi yeniden baslatmaniz gerekebilir." -ForegroundColor Yellow
    }
} else {
    Write-Host "[Hata] Kurulum basarisiz oldu. Hata Kodu: $($process.ExitCode)" -ForegroundColor Red
    Write-Host "Lutfen Visual Studio Installer'i manuel acarak 'C++ ile masaüstü geliştirme' (Desktop development with C++) is yukunu secip kurun." -ForegroundColor Yellow
}

Read-Host -Prompt "Cikmak icin Enter'a basin..."
