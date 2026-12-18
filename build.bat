@echo off
setlocal
cd /d "%~dp0"

if not exist .venv\Scripts\python.exe (
    py -3.12 -m venv .venv 2>nul || python -m venv .venv || goto :fail
)
.venv\Scripts\python -m pip install --disable-pip-version-check -q -r requirements.txt || goto :fail

if not exist src\icon.ico .venv\Scripts\python src\make_icon.py
echo Running guard-rail tests...
.venv\Scripts\python tests\test_engine.py || (echo Tests failed - not building. & goto :fail)

.venv\Scripts\python -m PyInstaller --noconfirm --clean --log-level WARN --distpath dist --workpath build ^
    packaging\custodian.spec || goto :fail
echo Checking the packaged app...
start "" /wait dist\Custodian\Custodian.exe --selftest
if errorlevel 1 (echo The packaged app failed its self test. & goto :fail)

set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" (echo Inno Setup 6 is missing: winget install JRSoftware.InnoSetup & goto :fail)
for /f "tokens=3" %%v in ('findstr /b /c:"VERSION = " src\main.py') do set "VERSION=%%~v"
"%ISCC%" /Q /DAppVersion=%VERSION% packaging\installer.iss || goto :fail

echo.
echo Built dist\Custodian-Setup-%VERSION%.exe
exit /b 0

:fail
echo BUILD FAILED
exit /b 1
