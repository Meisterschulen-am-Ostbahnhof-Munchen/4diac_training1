::Script
:: Uebung waehlen (scripts_central/uebung_waehlen.py): stellt das SubApp
:: "Control" in test_AX.sys auf eine andere Uebung um - statt "Change Type".
:: Nummer von der Einzelkarte eintippen und Enter (161 = Uebung_161).
:: Ohne "start": die IDE frischt das Projekt erst nach dem Schliessen auf.

@echo off & setlocal

cd /d "%~dp0"

echo === Starte Uebung waehlen (uebung_waehlen.py) ===
pythonw ../../../scripts_central/uebung_waehlen.py .. %*
