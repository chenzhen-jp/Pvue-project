@echo off
cd /d "%~dp0"
echo 正在启动远程控制API服务器...
python start_server.py
pause