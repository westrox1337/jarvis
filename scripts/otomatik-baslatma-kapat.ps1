# Jarvis'in Windows açılışında başlamasını kapatır (tekrar açmak için kurulum.ps1'i çalıştır).
$Yol = Join-Path ([Environment]::GetFolderPath("Startup")) "Jarvis.lnk"
if (Test-Path $Yol) { Remove-Item $Yol; Write-Host "Otomatik başlatma kapatıldı." } else { Write-Host "Zaten kapalı." }
