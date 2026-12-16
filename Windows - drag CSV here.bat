@echo off
rem Drag the applicant CSV onto this file, or double-click it and pick the file.
pushd "%~dp0"
if not exist "launch.py" goto notextracted

py -3 -c "import sys; sys.exit(sys.version_info < (3, 8))" >nul 2>&1
if not errorlevel 1 goto usepy
python -c "import sys; sys.exit(sys.version_info < (3, 8))" >nul 2>&1
if not errorlevel 1 goto usepython

echo IT DID NOT WORK: Python is not installed on this computer, or is too old.
echo What to do: see "For whoever sets it up" in README.md, or ask whoever manages your computer.
goto finish

:usepy
py -3 launch.py %*
goto finish

:usepython
python launch.py %*
goto finish

:notextracted
echo IT DID NOT WORK: the rest of the tool is missing.
echo What to do: if you opened this from a zip file, right-click the zip, choose Extract All,
echo then use "Windows - drag CSV here" in the extracted folder.

:finish
echo.
echo Press any key to close this window.
pause >nul
popd
