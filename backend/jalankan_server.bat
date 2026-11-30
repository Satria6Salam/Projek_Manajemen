@echo off
REM Menjalankan backend STRUKKU agar bisa diakses dari emulator / HP di Wi-Fi yang sama.
REM HP menemukan server ini OTOMATIS (UDP 8765), jadi tidak perlu mengetik IP lagi
REM ketika laptop pindah Wi-Fi / hotspot.
cd /d "%~dp0"
if exist ".venv\Scripts\activate.bat" call ".venv\Scripts\activate.bat"

REM Izinkan HP menghubungi laptop (sekali saja; perlu "Run as administrator").
netsh advfirewall firewall show rule name="STRUKKU API" >nul 2>&1
if errorlevel 1 (
  netsh advfirewall firewall add rule name="STRUKKU API" dir=in action=allow protocol=TCP localport=8000 profile=any >nul 2>&1
  netsh advfirewall firewall add rule name="STRUKKU Discovery" dir=in action=allow protocol=UDP localport=8765 profile=any >nul 2>&1
  if errorlevel 1 (
    echo [!] Aturan firewall belum dibuat. Klik kanan file ini - "Run as administrator" sekali
    echo     agar HP bisa menemukan dan menghubungi laptop ini.
  ) else (
    echo Aturan firewall STRUKKU dibuat.
  )
)
echo.
echo Alamat IP laptop ini (HP menemukannya otomatis; ini hanya untuk cek manual):
ipconfig | findstr /i "IPv4"
echo.
echo Emulator Android : http://10.0.2.2:8000/api/v1
echo Web / Windows    : http://127.0.0.1:8000/api/v1
echo.
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
pause
