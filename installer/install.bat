@echo off
echo Installing File Commander...

REM Create desktop shortcut
set "DESKTOP=%USERPROFILE%\Desktop"
set "TARGET=%CD%\FileCommander.exe"
set "SHORTCUT=%DESKTOP%\File Commander.lnk"

REM Create shortcut using PowerShell
powershell -Command "$WshShell = New-Object -comObject WScript.Shell; $Shortcut = $WshShell.CreateShortcut('%SHORTCUT%'); $Shortcut.TargetPath = '%TARGET%'; $Shortcut.WorkingDirectory = '%CD%'; $Shortcut.Description = 'File Commander - Unified File Management'; $Shortcut.Save()"

echo File Commander installed successfully!
echo A shortcut has been created on your desktop.
echo You can now run File Commander from the desktop shortcut or by double-clicking FileCommander.exe
pause
