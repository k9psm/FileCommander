#!/usr/bin/env python3
"""
Build script for File Commander Windows executable
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def build_executable():
    """Build the File Commander executable using PyInstaller."""
    
    print("Building File Commander executable...")
    
    # Get the current directory
    current_dir = Path(__file__).parent
    main_script = current_dir / "file_commander.py"
    
    if not main_script.exists():
        print(f"Error: Main script not found at {main_script}")
        return False
    
    # Check if icon file exists
    icon_file = current_dir / "icon.ico"
    icon_args = []
    if icon_file.exists():
        icon_args = ["--icon=icon.ico"]
        print("Using custom icon: icon.ico")
    else:
        print("No icon file found, using default icon")
    
    # PyInstaller command
    cmd = [
        "pyinstaller",
        "--onefile",
        "--windowed",
        "--name=FileCommander",
        *icon_args,  # Add icon if available
        "--add-data=README.md;.",
        "--add-data=REQUIREMENTS.md;.",
        "--hidden-import=PIL",
        "--hidden-import=PIL.Image",
        "--hidden-import=PIL.ImageOps",
        "--hidden-import=psutil",
        "--hidden-import=tkinter",
        "--hidden-import=tkinter.ttk",
        "--hidden-import=tkinter.filedialog",
        "--hidden-import=tkinter.messagebox",
        "--hidden-import=tkinter.scrolledtext",
        "--hidden-import=concurrent.futures",
        "--hidden-import=multiprocessing",
        "--hidden-import=ctypes",
        "--hidden-import=ctypes.wintypes",
        "--hidden-import=msvcrt",
        "--hidden-import=fnmatch",
        "--hidden-import=difflib",
        "--hidden-import=re",
        "--hidden-import=json",
        "--hidden-import=threading",
        "--hidden-import=datetime",
        "--hidden-import=pathlib",
        "--hidden-import=logging",
        "--hidden-import=argparse",
        "--hidden-import=queue",
        str(main_script)
    ]
    
    try:
        # Run PyInstaller
        result = subprocess.run(cmd, cwd=current_dir, check=True, capture_output=True, text=True)
        print("Build completed successfully!")
        print(f"Executable location: {current_dir / 'dist' / 'FileCommander.exe'}")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"Build failed with error: {e}")
        print(f"stdout: {e.stdout}")
        print(f"stderr: {e.stderr}")
        return False
    except FileNotFoundError:
        print("Error: PyInstaller not found. Please install it with: pip install pyinstaller")
        return False

def create_installer():
    """Create a simple installer script."""
    
    print("Creating installer...")
    
    current_dir = Path(__file__).parent
    dist_dir = current_dir / "dist"
    installer_dir = current_dir / "installer"
    
    # Create installer directory
    installer_dir.mkdir(exist_ok=True)
    
    # Copy executable
    exe_source = dist_dir / "FileCommander.exe"
    exe_dest = installer_dir / "FileCommander.exe"
    
    if exe_source.exists():
        shutil.copy2(exe_source, exe_dest)
        print(f"Copied executable to {exe_dest}")
    else:
        print("Error: Executable not found. Please run build first.")
        return False
    
    # Create install script
    install_script = installer_dir / "install.bat"
    install_content = """@echo off
echo Installing File Commander...

REM Create desktop shortcut
set "DESKTOP=%USERPROFILE%\\Desktop"
set "TARGET=%CD%\\FileCommander.exe"
set "SHORTCUT=%DESKTOP%\\File Commander.lnk"

REM Create shortcut using PowerShell
powershell -Command "$WshShell = New-Object -comObject WScript.Shell; $Shortcut = $WshShell.CreateShortcut('%SHORTCUT%'); $Shortcut.TargetPath = '%TARGET%'; $Shortcut.WorkingDirectory = '%CD%'; $Shortcut.Description = 'File Commander - Unified File Management'; $Shortcut.Save()"

echo File Commander installed successfully!
echo A shortcut has been created on your desktop.
echo You can now run File Commander from the desktop shortcut or by double-clicking FileCommander.exe
pause
"""
    
    with open(install_script, 'w') as f:
        f.write(install_content)
    
    print(f"Created installer script: {install_script}")
    
    # Create uninstall script
    uninstall_script = installer_dir / "uninstall.bat"
    uninstall_content = """@echo off
echo Uninstalling File Commander...

REM Remove desktop shortcut
set "DESKTOP=%USERPROFILE%\\Desktop"
set "SHORTCUT=%DESKTOP%\\File Commander.lnk"

if exist "%SHORTCUT%" (
    del "%SHORTCUT%"
    echo Desktop shortcut removed.
) else (
    echo Desktop shortcut not found.
)

REM Remove configuration files
set "CONFIG=%USERPROFILE%\\.file_commander_config.json"
set "LOG=%USERPROFILE%\\.file_commander.log"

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
"""
    
    with open(uninstall_script, 'w') as f:
        f.write(uninstall_content)
    
    print(f"Created uninstall script: {uninstall_script}")
    
    return True

def main():
    """Main build process."""
    
    print("File Commander Build Script")
    print("=" * 40)
    
    # Check if PyInstaller is installed
    try:
        subprocess.run(["pyinstaller", "--version"], check=True, capture_output=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("Error: PyInstaller not found.")
        print("Please install it with: pip install pyinstaller")
        return False
    
    # Build executable
    if not build_executable():
        return False
    
    # Create installer
    if not create_installer():
        return False
    
    print("\nBuild process completed successfully!")
    print("Files created:")
    print("- dist/FileCommander.exe (main executable)")
    print("- installer/FileCommander.exe (for distribution)")
    print("- installer/install.bat (installer script)")
    print("- installer/uninstall.bat (uninstaller script)")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)


