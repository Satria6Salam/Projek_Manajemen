@echo off
REM Demo STRUKKU lewat kabel USB: server di laptop + layar HP di laptop (tanpa Wi-Fi).
setlocal
set "SC=%LOCALAPPDATA%\Microsoft\WinGet\Packages\Genymobile.scrcpy_Microsoft.Winget.Source_8wekyb3d8bbwe\scrcpy-win64-v5.0.1"

echo [1/3] Menyalakan server STRUKKU...
start "Server STRUKKU - jangan ditutup" cmd /c "%~dp0backend\jalankan_server.bat"

echo [2/3] Menunggu HP (colok kabel USB, lalu tekan Izinkan di HP)...
"%SC%\adb.exe" wait-for-device
"%SC%\adb.exe" reverse tcp:8000 tcp:8000
if errorlevel 1 (
  echo [!] Gagal meneruskan server ke HP. Cabut-colok kabel, lalu jalankan lagi.
  pause
  exit /b 1
)
echo     Di aplikasi, menu Koneksi server isi: http://127.0.0.1:8000

echo [3/3] Menampilkan layar HP...
"%SC%\scrcpy.exe" --stay-awake --window-title "Layar HP STRUKKU"
if errorlevel 1 pause
