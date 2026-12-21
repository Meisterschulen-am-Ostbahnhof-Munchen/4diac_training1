::Script

@echo off & setlocal

del ..\Uebungen\const\UT\Servo\DefaultPool_Servo.gcf
del ..\Uebungen\const\UT\Servo\DefaultPool_Servo_Numeric.gcf
del ..\Uebungen\const\UT\Servo\DefaultPool_Servo_Bargraph.gcf
python ..\..\..\scripts_central\GcfScript.py --oldfile ISO-DesignerProjects\Workspace_Servo\DefaultPool\Output\DefaultPool.iop.h --newfolder 4diacIDE-workspace\test_B\Uebungen\const\UT\Servo\ --newfile DefaultPool_Servo --package Uebungen::const::UT::Servo --jopfile ISO-DesignerProjects\Workspace_Servo\DefaultPool\DefaultPool.jop
