@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

if not exist assets\duckdock.ico (
  echo HATA: assets\duckdock.ico bulunamadi.
  goto :err
)

for /f "delims=" %%v in ('py get_version.py') do set APPVER=%%v
if "%APPVER%"=="" (
  echo HATA: duckdock.py icinde APP_VERSION okunamadi.
  goto :err
)
echo Surum: %APPVER%

echo [1/3] Gerekli paketler kuruluyor...
py -m pip install -r requirements.txt pyinstaller || goto :err

echo [2/3] DuckDock.exe olusturuluyor...
py -m PyInstaller --noconfirm --clean DuckDock.spec || goto :err

echo [3/3] Setup olusturuluyor (Inno Setup yuklu ise)...
set ISCC="%ProgramFiles%\Inno Setup 7\ISCC.exe"
if not exist %ISCC% set ISCC="%ProgramFiles(x86)%\Inno Setup 7\ISCC.exe"
if not exist %ISCC% set ISCC="%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist %ISCC% (
  %ISCC% /DMyAppVersion=%APPVER% installer.iss || goto :err
  echo.
  echo TAMAM: Output\DuckDock-Setup.exe  (surum %APPVER%)
) else (
  echo Inno Setup bulunamadi. Setup.exe istiyorsan https://jrsoftware.org/isdl.php adresinden kur ve bu dosyayi tekrar calistir.
  echo Simdilik portable surum: dist\DuckDock\DuckDock.exe
)
pause
exit /b 0

:err
echo HATA olustu, yukaridaki mesaji bana ilet.
pause
exit /b 1
