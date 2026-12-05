@echo off
rem S.P.E.R.M. - item pictures for S.A.C.K. (see README.txt). Extra options go after the name, e.g.
rem   SPERM.bat --mo2 "C:\Modding\MO2"
cd /d "%~dp0"
"%~dp0python\python.exe" "%~dp0app\sperm.py" %*
echo.
pause
