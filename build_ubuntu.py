#!/usr/bin/env python3
"""
Build script for File Commander Ubuntu
Creates a standalone executable for Ubuntu/Linux systems.
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path
import argparse


def check_dependencies():
    """Check if required dependencies are installed."""
    print("Checking dependencies...")
    
    required_packages = [
        'PIL',  # Pillow
        'psutil',
        'tkinter'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            if package == 'PIL':
                import PIL
                print(f"✓ {package} (Pillow) is installed")
            elif package == 'tkinter':
                import tkinter
                print(f"✓ {package} is installed")
            else:
                __import__(package)
                print(f"✓ {package} is installed")
        except ImportError:
            missing_packages.append(package)
            print(f"✗ {package} is missing")
    
    if missing_packages:
        print(f"\nMissing packages: {', '.join(missing_packages)}")
        print("Please install them using:")
        print("pip install -r requirements_ubuntu.txt")
        return False
    
    print("All dependencies are installed!")
    return True


def create_spec_file():
    """Create PyInstaller spec file for the application."""
    spec_content = '''# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['file_commander_ubuntu.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=[
        'PIL',
        'PIL.Image',
        'PIL.ImageOps',
        'psutil',
        'tkinter',
        'tkinter.ttk',
        'tkinter.filedialog',
        'tkinter.messagebox',
        'tkinter.scrolledtext',
        'pathlib',
        'threading',
        'concurrent.futures',
        'multiprocessing',
        'fcntl',
        'stat'
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='FileCommanderUbuntu',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)
'''
    
    with open('FileCommanderUbuntu.spec', 'w') as f:
        f.write(spec_content)
    
    print("Created PyInstaller spec file: FileCommanderUbuntu.spec")


def build_executable():
    """Build the executable using PyInstaller."""
    print("Building executable...")
    
    try:
        # Run PyInstaller
        cmd = [
            'pyinstaller',
            '--clean',
            '--noconfirm',
            'FileCommanderUbuntu.spec'
        ]
        
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print("Build completed successfully!")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"Build failed: {e}")
        print(f"Error output: {e.stderr}")
        return False
    except FileNotFoundError:
        print("PyInstaller not found. Please install it using:")
        print("pip install pyinstaller")
        return False


def create_install_script():
    """Create installation script for Ubuntu."""
    install_script = '''#!/bin/bash
# File Commander Ubuntu Installation Script

echo "Installing File Commander Ubuntu..."

# Check if running as root
if [ "$EUID" -eq 0 ]; then
    echo "Please do not run this script as root"
    exit 1
fi

# Create application directory
APP_DIR="$HOME/.local/share/file-commander-ubuntu"
BIN_DIR="$HOME/.local/bin"
DESKTOP_DIR="$HOME/.local/share/applications"

echo "Creating application directory: $APP_DIR"
mkdir -p "$APP_DIR"
mkdir -p "$BIN_DIR"
mkdir -p "$DESKTOP_DIR"

# Copy executable
echo "Copying executable..."
cp dist/FileCommanderUbuntu "$APP_DIR/"

# Make executable
chmod +x "$APP_DIR/FileCommanderUbuntu"

# Create symlink in bin directory
echo "Creating symlink..."
ln -sf "$APP_DIR/FileCommanderUbuntu" "$BIN_DIR/file-commander-ubuntu"

# Create desktop file
echo "Creating desktop file..."
cat > "$DESKTOP_DIR/file-commander-ubuntu.desktop" << EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=File Commander Ubuntu
Comment=Unified File Management Application
Exec=$BIN_DIR/file-commander-ubuntu
Icon=applications-utilities
Terminal=false
Categories=Utility;FileManager;
StartupWMClass=FileCommanderUbuntu
EOF

# Make desktop file executable
chmod +x "$DESKTOP_DIR/file-commander-ubuntu.desktop"

# Update desktop database
if command -v update-desktop-database >/dev/null 2>&1; then
    echo "Updating desktop database..."
    update-desktop-database "$DESKTOP_DIR"
fi

echo "Installation completed!"
echo "You can now run File Commander Ubuntu by:"
echo "1. Searching for 'File Commander Ubuntu' in your applications menu"
echo "2. Running 'file-commander-ubuntu' in the terminal"
echo "3. Double-clicking the desktop file"

# Check if ~/.local/bin is in PATH
if [[ ":$PATH:" != *":$HOME/.local/bin:"* ]]; then
    echo ""
    echo "Note: $HOME/.local/bin is not in your PATH."
    echo "Add this line to your ~/.bashrc or ~/.profile:"
    echo "export PATH=\"\$HOME/.local/bin:\$PATH\""
    echo "Then run: source ~/.bashrc"
fi
'''
    
    with open('install_ubuntu.sh', 'w') as f:
        f.write(install_script)
    
    # Make it executable
    os.chmod('install_ubuntu.sh', 0o755)
    print("Created installation script: install_ubuntu.sh")


def create_uninstall_script():
    """Create uninstallation script for Ubuntu."""
    uninstall_script = '''#!/bin/bash
# File Commander Ubuntu Uninstallation Script

echo "Uninstalling File Commander Ubuntu..."

# Remove application files
APP_DIR="$HOME/.local/share/file-commander-ubuntu"
BIN_DIR="$HOME/.local/bin"
DESKTOP_DIR="$HOME/.local/share/applications"

echo "Removing application directory: $APP_DIR"
rm -rf "$APP_DIR"

echo "Removing symlink..."
rm -f "$BIN_DIR/file-commander-ubuntu"

echo "Removing desktop file..."
rm -f "$DESKTOP_DIR/file-commander-ubuntu.desktop"

# Update desktop database
if command -v update-desktop-database >/dev/null 2>&1; then
    echo "Updating desktop database..."
    update-desktop-database "$DESKTOP_DIR"
fi

echo "Uninstallation completed!"
'''
    
    with open('uninstall_ubuntu.sh', 'w') as f:
        f.write(uninstall_script)
    
    # Make it executable
    os.chmod('uninstall_ubuntu.sh', 0o755)
    print("Created uninstallation script: uninstall_ubuntu.sh")


def create_build_script():
    """Create build script for Ubuntu."""
    build_script = '''#!/bin/bash
# File Commander Ubuntu Build Script

echo "Building File Commander Ubuntu..."

# Check if Python 3 is installed
if ! command -v python3 >/dev/null 2>&1; then
    echo "Error: Python 3 is not installed"
    exit 1
fi

# Check if pip is installed
if ! command -v pip3 >/dev/null 2>&1; then
    echo "Error: pip3 is not installed"
    exit 1
fi

# Install dependencies
echo "Installing dependencies..."
pip3 install -r requirements_ubuntu.txt

# Check if tkinter is available
python3 -c "import tkinter" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "Error: tkinter is not available"
    echo "Please install python3-tk package:"
    echo "sudo apt-get install python3-tk"
    exit 1
fi

# Run build script
echo "Running build script..."
python3 build_ubuntu.py

if [ $? -eq 0 ]; then
    echo "Build completed successfully!"
    echo "Run ./install_ubuntu.sh to install the application"
else
    echo "Build failed!"
    exit 1
fi
'''
    
    with open('build_ubuntu.sh', 'w') as f:
        f.write(build_script)
    
    # Make it executable
    os.chmod('build_ubuntu.sh', 0o755)
    print("Created build script: build_ubuntu.sh")


def main():
    """Main build function."""
    parser = argparse.ArgumentParser(description='Build File Commander Ubuntu')
    parser.add_argument('--check-deps', action='store_true', help='Only check dependencies')
    parser.add_argument('--no-build', action='store_true', help='Skip building executable')
    
    args = parser.parse_args()
    
    print("File Commander Ubuntu Build Script")
    print("=" * 40)
    
    # Check dependencies
    if not check_dependencies():
        sys.exit(1)
    
    if args.check_deps:
        print("Dependency check completed successfully!")
        return
    
    # Create spec file
    create_spec_file()
    
    # Build executable
    if not args.no_build:
        if not build_executable():
            sys.exit(1)
    
    # Create installation scripts
    create_install_script()
    create_uninstall_script()
    create_build_script()
    
    print("\nBuild process completed!")
    print("Files created:")
    print("- FileCommanderUbuntu.spec (PyInstaller spec file)")
    if not args.no_build:
        print("- dist/FileCommanderUbuntu (executable)")
    print("- install_ubuntu.sh (installation script)")
    print("- uninstall_ubuntu.sh (uninstallation script)")
    print("- build_ubuntu.sh (build script)")
    print("- verify_ubuntu_installation.py (verification script)")
    
    if not args.no_build:
        print("\nTo install the application, run:")
        print("./install_ubuntu.sh")
    
    print("\nTo verify your installation, run:")
    print("python3 verify_ubuntu_installation.py")


if __name__ == '__main__':
    main()
