@echo off
rem S.P.E.R.M. - S.A.C.K. item pictures and F.O.R.E.S.K.I.N. weapon icons (see README.txt). Options go after the name, e.g.
rem   SPERM.bat --mo2 "C:\Modding\MO2" --what weapons
cd /d "%~dp0"
"%~dp0python\python.exe" "%~dp0app\sperm.py" %*
echo.
pause
