#!/bin/bash

# Script to run GcfScript.py for Workspace_Servo on Linux

run_gcf() {
    python3 ../../../scripts_central/GcfScript.py "$@"
}

echo "Starting GcfScript processing for Workspace_Servo..."

# DefaultPool_Servo for test_B
rm -f ../Uebungen/const/UT/Servo/DefaultPool_Servo.gcf
rm -f ../Uebungen/const/UT/Servo/DefaultPool_Servo_Numeric.gcf
rm -f ../Uebungen/const/UT/Servo/DefaultPool_Servo_Bargraph.gcf
run_gcf --oldfile ISO-DesignerProjects/Workspace_Servo/DefaultPool/Output/DefaultPool.iop.h --newfolder 4diacIDE-workspace/test_B/Uebungen/const/UT/Servo/ --newfile DefaultPool_Servo --package Uebungen::const::UT::Servo --jopfile ISO-DesignerProjects/Workspace_Servo/DefaultPool/DefaultPool.jop

echo "Processing finished."
