::Script

@echo off & setlocal

cd /d "%~dp0"
:: schreibt .iop, .iop.h und die .gcf fuer test_AX und test_B (poolmaker.toml im Projekt)
python ..\..\..\scripts_central\build_pool.py --pool-dir ISO-DesignerProjects\Workspace_Servo\DefaultPool
if errorlevel 1 exit /b 1
