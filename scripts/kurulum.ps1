# Jarvis kurulum / onarım betiği.
# Çalıştır:  powershell -ExecutionPolicy Bypass -File scripts\kurulum.ps1
# Yapar: sanal ortam + paketler, uyandırma modeli, simge, kısayollar (Masaüstü, Başlat menüsü, Windows açılışı).
$ErrorActionPreference = "Stop"
$Kok = Split-Path -Parent $PSScriptRoot
Set-Location $Kok

# 1) Python sanal ortamı ve paketler
$Py = Join-Path $Kok ".venv\Scripts\python.exe"
if (-not (Test-Path $Py)) {
    $SistemPy = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
    if (-not (Test-Path $SistemPy)) {
        Write-Host "Python 3.12 kuruluyor..."
        winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements --silent
    }
    & $SistemPy -m venv .venv
}
Write-Host "Paketler kuruluyor..."
& $Py -m pip install -q --upgrade pip
& $Py -m pip install -q -r requirements.txt

# 2) "Hey Jarvis" uyandırma modeli
$Modeller = Join-Path $Kok ".venv\Lib\site-packages\openwakeword\resources\models"
New-Item -ItemType Directory -Force $Modeller | Out-Null
foreach ($f in "hey_jarvis_v0.1.onnx", "melspectrogram.onnx", "embedding_model.onnx") {
    $Hedef = Join-Path $Modeller $f
    if (-not (Test-Path $Hedef)) {
        Write-Host "İndiriliyor: $f"
        Invoke-WebRequest "https://github.com/dscripka/openWakeWord/releases/download/v0.5.1/$f" -OutFile $Hedef
    }
}

# 3) .env yoksa şablon
if (-not (Test-Path ".env")) {
    "GEMINI_API_KEY=`nGMAIL_ADRES=`nGMAIL_UYGULAMA_SIFRESI=" | Out-File -Encoding utf8 ".env"
    Write-Host ".env oluşturuldu: GEMINI_API_KEY satırını doldur."
}

# 4) Simge ve kısayollar
& $Py -c "from jarvis.arayuz.simge import ico_olustur; ico_olustur()"
$Pyw = Join-Path $Kok ".venv\Scripts\pythonw.exe"
$Ico = Join-Path $Kok "jarvis\arayuz\jarvis.ico"
$Ws = New-Object -ComObject WScript.Shell
function Kisayol($Yol, $Arguman, $Aciklama) {
    $L = $Ws.CreateShortcut($Yol)
    $L.TargetPath = $Pyw
    $L.Arguments = "-X utf8 `"$Kok\main.py`" $Arguman"
    $L.WorkingDirectory = $Kok
    $L.IconLocation = $Ico
    $L.Description = $Aciklama
    $L.Save()
    Write-Host "Kısayol: $Yol"
}
$Masaustu = [Environment]::GetFolderPath("Desktop")
$Baslat = [Environment]::GetFolderPath("Programs")
$Acilis = [Environment]::GetFolderPath("Startup")
Kisayol (Join-Path $Masaustu "Jarvis.lnk") "" "Jarvis panelini aç"
Kisayol (Join-Path $Baslat "Jarvis.lnk") "" "Jarvis panelini aç"
Kisayol (Join-Path $Acilis "Jarvis.lnk") "--arkaplan" "Jarvis Windows açılışında arka planda başlar"

Write-Host "`nKurulum tamam. Windows açılınca Jarvis arka planda başlar; 'Hey Jarvis' de."
