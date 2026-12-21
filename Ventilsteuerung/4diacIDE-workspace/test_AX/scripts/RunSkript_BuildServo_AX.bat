::Script

@echo off & setlocal

cd /d "%~dp0"
python ..\..\..\scripts_central\compile_iso_designer_project.py --pool-dir ISO-DesignerProjects\Workspace_Servo\DefaultPool
if errorlevel 1 exit /b 1
del ..\Uebungen\const\UT\Servo\DefaultPool_Servo.gcf
del ..\Uebungen\const\UT\Servo\DefaultPool_Servo_Numeric.gcf
del ..\Uebungen\const\UT\Servo\DefaultPool_Servo_Bargraph.gcf
python ..\..\..\scripts_central\GcfScript.py --oldfile ISO-DesignerProjects\Workspace_Servo\DefaultPool\Output\DefaultPool.iop.h --newfolder 4diacIDE-workspace\test_AX\Uebungen\const\UT\Servo\ --newfile DefaultPool_Servo --package Uebungen::const::UT::Servo --jopfile ISO-DesignerProjects\Workspace_Servo\DefaultPool\DefaultPool.jop
if errorlevel 1 exit /b 1
python ..\..\..\scripts_central\list_mask_objects.py --pool-dir ISO-DesignerProjects\Workspace_Servo\DefaultPool --emit-visibility ..\..\..\ISO-DesignerProjects\Workspace_Servo\DefaultPool\Output\DefaultPool.vis.csv --emit-visibility-json ..\..\..\ISO-DesignerProjects\Workspace_Servo\DefaultPool\Output\DefaultPool.vis.json
if errorlevel 1 exit /b 1
