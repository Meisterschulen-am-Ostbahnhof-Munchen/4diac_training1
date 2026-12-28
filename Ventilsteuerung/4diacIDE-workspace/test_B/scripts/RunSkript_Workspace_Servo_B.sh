#!/bin/bash

# Baut Workspace_Servo mit Pool Maker: .iop, .iop.h und die .gcf fuer test_AX und test_B
# (poolmaker.toml im Projekt). Bei einem Fehler bleiben die alten Dateien stehen.

python3 ../../../scripts_central/build_pool.py --pool-dir ISO-DesignerProjects/Workspace_Servo/DefaultPool || exit $?
