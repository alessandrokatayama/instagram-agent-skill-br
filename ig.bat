@echo off
rem ig: atalho para o ig.py no Windows. Rode o instalar.bat uma vez para usar de qualquer pasta.
where python >nul 2>nul
if %errorlevel%==0 (
  python "%~dp0ig.py" %*
) else (
  py -3 "%~dp0ig.py" %*
)
