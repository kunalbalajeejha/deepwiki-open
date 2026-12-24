@echo off
rem Index a folder and write its wiki. See scripts\index.bat --help
"%~dp0..\api\.venv\Scripts\python.exe" "%~dp0index.py" %*
