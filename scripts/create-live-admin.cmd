@echo off
rem Creates the first admin of the live site. The password is shown once, in this window.
setlocal
cd /d "%~dp0..\vercel\buildwisely"
node "%~dp0..\.vercel-tools\npm\_npx\71a7b21ad5b44b6a\node_modules\vercel\dist\vc.js" env run -e production -- "%~dp0..\..\buildwise-preview\backend\construction_management\venv\Scripts\python.exe" -B "%~dp0create-live-admin.py"
