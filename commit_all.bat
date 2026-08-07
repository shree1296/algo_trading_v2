@echo off
setlocal

echo ==========================================
echo Enterprise Repository Git Commit
echo ==========================================

REM Ensure we're inside a git repository
git rev-parse --is-inside-work-tree >nul 2>&1
if errorlevel 1 (
    echo ERROR: Not inside a Git repository.
    pause
    exit /b 1
)

REM Show current branch
for /f %%i in ('git rev-parse --abbrev-ref HEAD') do set BRANCH=%%i
echo Branch: %BRANCH%

echo.
echo Current Status
git status --short

echo.

REM Stage everything
git add -A

REM Check if anything is staged
git diff --cached --quiet
if %ERRORLEVEL%==0 (
    echo.
    echo Nothing to commit.
    pause
    exit /b 0
)

REM Timestamp
for /f %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyy-MM-dd_HH-mm-ss"') do set TS=%%i

REM Commit
git commit -m "Enterprise architecture update - %TS%"

if errorlevel 1 (
    echo.
    echo Commit failed.
    pause
    exit /b 1
)

echo.
echo ==========================================
echo Commit Successful
echo ==========================================

git log --oneline -1

echo.
set /p PUSH=Push to remote? (Y/N): 

if /I "%PUSH%"=="Y" (
    git push origin %BRANCH%
)

pause