@echo off
chcp 65001 >nul
echo [1/3] Gerekli paketler kuruluyor...
py -m pip install -r requirements.txt pyinstaller || goto :err

echo [2/3] DuckDock.exe olusturuluyor...
py -m PyInstaller --noconfirm --clean --windowed --name DuckDock ^
  --exclude-module tkinter --exclude-module unittest --exclude-module numpy ^
  --hidden-import winrt.windows.media.control --hidden-import winrt.windows.storage.streams ^
  --hidden-import winrt.windows.foundation --hidden-import winrt.windows.foundation.collections ^
  duckdock.py || goto :err

echo [3/3] Setup olusturuluyor (Inno Setup yuklu ise)...
set ISCC="%ProgramFiles%\Inno Setup 7\ISCC.exe"
if not exist %ISCC% set ISCC="%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist %ISCC% (
  %ISCC% installer.iss && echo.&& echo TAMAM: Output\DuckDock-Setup.exe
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