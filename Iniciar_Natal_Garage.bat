@echo off
powershell -NoProfile -ExecutionPolicy Bypass -Command "Start-Process python -ArgumentList 'server.py' -WorkingDirectory 'C:\Natal Garage' -WindowStyle Hidden"