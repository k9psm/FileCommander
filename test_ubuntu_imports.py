#!/usr/bin/env python3
"""
Test script to verify all Ubuntu modules can be imported correctly.
"""

import sys
import traceback

def test_import(module_name, description):
    """Test importing a module and report results."""
    try:
        __import__(module_name)
        print(f"✓ {description}: {module_name}")
        return True
    except Exception as e:
        print(f"✗ {description}: {module_name}")
        print(f"  Error: {e}")
        traceback.print_exc()
        return False

def main():
    """Test all Ubuntu modules."""
    print("Testing Ubuntu File Commander module imports...")
    print("=" * 50)
    
    modules = [
        ("filename_matcher_tab_ubuntu", "Filename Matcher Tab"),
        ("file_mover_tab_ubuntu", "File Mover Tab"),
        ("webp_converter_tab_ubuntu", "WEBP Converter Tab"),
        ("file_commander_ubuntu", "Main Application")
    ]
    
    success_count = 0
    total_count = len(modules)
    
    for module_name, description in modules:
        if test_import(module_name, description):
            success_count += 1
        print()
    
    print("=" * 50)
    print(f"Import test results: {success_count}/{total_count} modules imported successfully")
    
    if success_count == total_count:
        print("✓ All modules imported successfully! The application should work correctly.")
        return 0
    else:
        print("✗ Some modules failed to import. Please check the errors above.")
        return 1

if __name__ == '__main__':
    sys.exit(main())
