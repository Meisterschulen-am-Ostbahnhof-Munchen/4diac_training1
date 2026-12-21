#!/bin/bash

# Script to run GcfScript.py for Workspace_Servo on Linux

run_gcf() {
    python3 ../../../scripts_central/GcfScript.py "$@"
}

echo "Starting GcfScript processing for Workspace_Servo..."

# GcfScript ueberschreibt die Konstanten; bei einem Fehler bleiben die alten stehen.
# DefaultPool_Servo for test_AX
run_gcf --oldfile ISO-DesignerProjects/Workspace_Servo/DefaultPool/Output/DefaultPool.iop.h --newfolder 4diacIDE-workspace/test_AX/Uebungen/const/UT/Servo/ --newfile DefaultPool_Servo --package Uebungen::const::UT::Servo --jopfile ISO-DesignerProjects/Workspace_Servo/DefaultPool/DefaultPool.jop || exit $?

echo "Processing finished."
