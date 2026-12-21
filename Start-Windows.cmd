@echo off
setlocal
pushd "%~dp0" || exit /b 1
chcp 65001 >nul
if not exist ".studio\uv.exe" (
  powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; $d=New-Item -ItemType Directory -Path ('.studio\get-'+[guid]::NewGuid()) -Force; $z=Join-Path $d.FullName 'uv.zip'; Invoke-WebRequest -UseBasicParsing 'https://github.com/astral-sh/uv/releases/download/0.14.0/uv-x86_64-pc-windows-msvc.zip' -OutFile $z; if ((Get-FileHash $z -Algorithm SHA256).Hash -ne '4599e5fcab7f4eb1c1524c2ead0a95f825971b5d32015cdc22477193b4b7e27f'){throw 'SHA256 mismatch'}; Expand-Archive -LiteralPath $z -DestinationPath $d.FullName; Move-Item -LiteralPath (Join-Path $d.FullName 'uv.exe') -Destination '.studio\uv.exe'; Remove-Item -LiteralPath $z"
  if errorlevel 1 goto fail
)
set "UV_PYTHON_INSTALL_DIR=%CD%\.studio\python"
set "UV_CACHE_DIR=%CD%\.studio\cache"
set "UV_SYSTEM_CERTS=true"
".studio\uv.exe" run --no-project --python 3.12 --with pillow==12.3.0 --with imageio-ffmpeg==0.6.0 python -X utf8 studio.py %*
if errorlevel 1 goto fail
popd
exit /b 0
:fail
if "%~1"=="" pause
popd
exit /b 1
