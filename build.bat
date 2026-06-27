@echo off
REM ============================================================
REM  Build ABC-PhotoEdit into a single .exe with the app icon.
REM  Just double-click this file (or run it from a terminal).
REM ============================================================
setlocal
cd /d "%~dp0"

echo.
echo ===========================================================
echo   Building ABC-PhotoEdit  (single .exe)
echo ===========================================================
echo.

REM --- 1) Check Python ---
where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python was not found on PATH. Install Python 3.9+ first.
    goto :fail
)

REM --- 2) Make sure the app's dependencies are installed ---
echo Installing/updating dependencies...
python -m pip install -r requirements.txt
if errorlevel 1 goto :fail

REM --- 3) Make sure PyInstaller is available ---
python -m pip show pyinstaller >nul 2>&1
if errorlevel 1 (
    echo Installing PyInstaller...
    python -m pip install pyinstaller
    if errorlevel 1 goto :fail
)

REM --- 4) Generate the icon pack if it is missing ---
if not exist "abcphotoedit\assets\icon.ico" (
    echo Generating icon pack...
    python tools\make_icons.py
    if errorlevel 1 goto :fail
)

REM --- 5) Clean previous build output ---
if exist build rmdir /s /q build
if exist dist  rmdir /s /q dist

REM --- 6) Build the single windowed exe from the spec (icon + assets baked in) ---
echo.
echo Running PyInstaller...
python -m PyInstaller --noconfirm --clean ABC-PhotoEdit.spec
if errorlevel 1 goto :fail

echo.
echo ===========================================================
echo   SUCCESS
echo   Your program:  dist\ABC-PhotoEdit.exe
echo ===========================================================
echo.
pause
endlocal
exit /b 0

:fail
echo.
echo ===========================================================
echo   BUILD FAILED - see the messages above.
echo ===========================================================
echo.
pause
endlocal
exit /b 1
