@echo off
echo Uninstalling File Commander...

REM Remove desktop shortcut
set "DESKTOP=%USERPROFILE%\Desktop"
set "SHORTCUT=%DESKTOP%\File Commander.lnk"

if exist "%SHORTCUT%" (
    del "%SHORTCUT%"
    echo Desktop shortcut removed.
) else (
    echo Desktop shortcut not found.
)

REM Remove configuration files
set "CONFIG=%USERPROFILE%\.file_commander_config.json"
set "LOG=%USERPROFILE%\.file_commander.log"

if exist "%CONFIG%" (
    del "%CONFIG%"
    echo Configuration file removed.
)

if exist "%LOG%" (
    del "%LOG%"
    echo Log file removed.
)

echo File Commander uninstalled successfully!
echo You can now safely delete this folder.
pause
