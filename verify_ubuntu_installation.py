#!/usr/bin/env python3
"""
Verification script for File Commander Ubuntu installation.
Run this script to verify that all dependencies are installed correctly.
"""

import sys
import subprocess
import importlib
from pathlib import Path

def check_python_version():
    """Check if Python version is compatible."""
    print("Checking Python version...")
    version = sys.version_info
    if version.major == 3 and version.minor >= 8:
        print(f"✓ Python {version.major}.{version.minor}.{version.micro} is compatible")
        return True
    else:
        print(f"✗ Python {version.major}.{version.minor}.{version.micro} is not compatible (requires 3.8+)")
        return False

def check_system_dependencies():
    """Check if system dependencies are available."""
    print("\nChecking system dependencies...")
    
    # Check tkinter
    try:
        import tkinter
        print("✓ tkinter is available")
        tkinter_ok = True
    except ImportError:
        print("✗ tkinter is not available (install python3-tk)")
        tkinter_ok = False
    
    # Check if we can create a basic tkinter window
    if tkinter_ok:
        try:
            root = tkinter.Tk()
            root.withdraw()  # Hide the window
            root.destroy()
            print("✓ tkinter GUI can be created")
        except Exception as e:
            print(f"✗ tkinter GUI creation failed: {e}")
            tkinter_ok = False
    
    return tkinter_ok

def check_python_dependencies():
    """Check if Python dependencies are installed."""
    print("\nChecking Python dependencies...")
    
    dependencies = [
        ('PIL', 'Pillow'),
        ('psutil', 'psutil'),
        ('pathlib', 'pathlib (built-in)'),
        ('threading', 'threading (built-in)'),
        ('json', 'json (built-in)'),
        ('logging', 'logging (built-in)')
    ]
    
    all_ok = True
    
    for module, name in dependencies:
        try:
            importlib.import_module(module)
            print(f"✓ {name} is installed")
        except ImportError:
            print(f"✗ {name} is not installed")
            all_ok = False
    
    return all_ok

def check_application_files():
    """Check if all application files are present."""
    print("\nChecking application files...")
    
    required_files = [
        'file_commander_ubuntu.py',
        'filename_matcher_tab_ubuntu.py',
        'file_mover_tab_ubuntu.py',
        'webp_converter_tab_ubuntu.py',
        'requirements_ubuntu.txt'
    ]
    
    all_present = True
    
    for filename in required_files:
        if Path(filename).exists():
            print(f"✓ {filename} is present")
        else:
            print(f"✗ {filename} is missing")
            all_present = False
    
    return all_present

def check_application_imports():
    """Check if the application can be imported."""
    print("\nChecking application imports...")
    
    try:
        # Test importing the main application
        import file_commander_ubuntu
        print("✓ Main application can be imported")
        
        # Test importing individual tabs
        from filename_matcher_tab_ubuntu import FilenameMatcherTab
        print("✓ Filename Matcher tab can be imported")
        
        from file_mover_tab_ubuntu import FileMoverTab
        print("✓ File Mover tab can be imported")
        
        from webp_converter_tab_ubuntu import WEBPConverterTab
        print("✓ WEBP Converter tab can be imported")
        
        return True
        
    except Exception as e:
        print(f"✗ Application import failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def check_optional_dependencies():
    """Check optional dependencies."""
    print("\nChecking optional dependencies...")
    
    # Check for rsync
    try:
        result = subprocess.run(['which', 'rsync'], capture_output=True, text=True)
        if result.returncode == 0:
            print("✓ rsync is available (for faster file operations)")
        else:
            print("! rsync is not available (optional, install with: sudo apt install rsync)")
    except Exception:
        print("! Could not check for rsync")
    
    # Check for PyInstaller (for building executables)
    try:
        import PyInstaller
        print("✓ PyInstaller is available (for building executables)")
    except ImportError:
        print("! PyInstaller is not available (optional, install with: pip install pyinstaller)")

def main():
    """Run all verification checks."""
    print("File Commander Ubuntu - Installation Verification")
    print("=" * 50)
    
    checks = [
        ("Python Version", check_python_version),
        ("System Dependencies", check_system_dependencies),
        ("Python Dependencies", check_python_dependencies),
        ("Application Files", check_application_files),
        ("Application Imports", check_application_imports),
    ]
    
    results = []
    
    for check_name, check_func in checks:
        print(f"\n{check_name}:")
        print("-" * 20)
        result = check_func()
        results.append((check_name, result))
    
    # Check optional dependencies
    check_optional_dependencies()
    
    # Summary
    print("\n" + "=" * 50)
    print("VERIFICATION SUMMARY")
    print("=" * 50)
    
    passed = 0
    total = len(results)
    
    for check_name, result in results:
        status = "PASS" if result else "FAIL"
        print(f"{check_name}: {status}")
        if result:
            passed += 1
    
    print(f"\nOverall: {passed}/{total} checks passed")
    
    if passed == total:
        print("\n✓ All checks passed! File Commander Ubuntu is ready to use.")
        print("\nTo run the application:")
        print("  python3 file_commander_ubuntu.py")
        print("\nOr if you have built the executable:")
        print("  ./dist/FileCommanderUbuntu")
        return 0
    else:
        print(f"\n✗ {total - passed} checks failed. Please fix the issues above.")
        print("\nCommon solutions:")
        print("1. Install system dependencies: sudo apt install python3-tk python3-dev")
        print("2. Install Python dependencies: pip3 install -r requirements_ubuntu.txt")
        print("3. Make sure all application files are in the same directory")
        return 1

if __name__ == '__main__':
    sys.exit(main())
