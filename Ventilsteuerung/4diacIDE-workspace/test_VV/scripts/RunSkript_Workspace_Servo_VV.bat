::Script

@echo off & setlocal

python ..\..\..\scripts_central\GcfScript.py --oldfile ISO-DesignerProjects\Workspace_Servo\DefaultPool\Output\DefaultPool.iop.h --newfolder 4diacIDE-workspace\test_VV\Uebungen\const\UT\Servo\ --newfile DefaultPool_Servo --package Uebungen::const::UT::Servo --jopfile ISO-DesignerProjects\Workspace_Servo\DefaultPool\DefaultPool.jop
if errorlevel 1 exit /b 1
