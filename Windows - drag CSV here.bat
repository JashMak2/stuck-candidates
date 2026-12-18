@echo off
rem Drag the applicant CSV onto this file, or double-click it and pick the file.
rem Keep this file plain ASCII, and keep ( ) out of the commands: cmd.exe is fussy about both.
rem Exit code: 0 when the tool finished, otherwise what Python returned, or 1 if it could not start.
set "EXITCODE=1"
pushd "%~dp0"
if errorlevel 1 goto cantenter
if not exist "launch.py" goto notextracted

set "PYCMD="
set "OLDPYTHON="

rem 1. The "py" launcher that python.org installs.
py -3 -c "import sys; sys.exit(sys.version_info < (3, 8))" >nul 2>&1
if not errorlevel 1 set "PYCMD=py -3"
if defined PYCMD goto runit
if errorlevel 2 goto trypython
set "OLDPYTHON=1"

:trypython
rem 2. "python". On a computer with no Python this is often a Microsoft Store shortcut. It prints a
rem message and gives code 9009 when given a command, and we never run it without one.
python -c "import sys; sys.exit(sys.version_info < (3, 8))" >nul 2>&1
if not errorlevel 1 set "PYCMD=python"
if defined PYCMD goto runit
if errorlevel 2 goto nopython
set "OLDPYTHON=1"
goto nopython

:runit
%PYCMD% launch.py %*
set "EXITCODE=%errorlevel%"
goto finish

:nopython
if defined OLDPYTHON goto tooold
echo IT DID NOT WORK: Python is not installed on this computer.
echo (If Windows offered to open the Microsoft Store, that is only a shortcut. Close the Store.)
echo What to do: ask your help contact or whoever manages your computer to install Python from
echo python.org. See "For whoever sets it up" in README.md.
goto finish

:tooold
echo IT DID NOT WORK: the Python on this computer is too old. This tool needs Python 3.8 or newer.
echo What to do: ask your help contact or whoever manages your computer to install a newer Python
echo from python.org. See "For whoever sets it up" in README.md.
goto finish

:cantenter
echo IT DID NOT WORK: Windows could not open the folder this file is in.
echo What to do: move the whole tool folder into Documents, then try again.
goto finish

:notextracted
echo "%~dp0"| find /i ".zip" >nul
if not errorlevel 1 goto inzip
echo IT DID NOT WORK: the rest of the tool is missing.
echo What to do: make sure launch.py is in the same folder as this file. If you copied only this
echo file, copy the whole folder instead.
goto finish

:inzip
echo IT DID NOT WORK: you opened this from inside a zip file, so the rest of the tool is missing.
echo What to do: close this window. Right-click the zip file, choose Extract All, then open
echo "Windows - drag CSV here" from the new folder.

:finish
echo.
echo Press any key to close this window.
pause >nul
popd
exit /b %EXITCODE%
