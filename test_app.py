#!/usr/bin/env python3
"""
Test script for File Commander
Tests basic functionality without GUI interaction
"""

import sys
import os
from pathlib import Path

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

def test_imports():
    """Test that all modules can be imported."""
    print("Testing imports...")
    
    try:
        import file_commander
        print("✓ file_commander imported successfully")
    except Exception as e:
        print(f"✗ Failed to import file_commander: {e}")
        return False
    
    try:
        import filename_matcher_tab
        print("✓ filename_matcher_tab imported successfully")
    except Exception as e:
        print(f"✗ Failed to import filename_matcher_tab: {e}")
        return False
    
    try:
        import file_mover_tab
        print("✓ file_mover_tab imported successfully")
    except Exception as e:
        print(f"✗ Failed to import file_mover_tab: {e}")
        return False
    
    try:
        import webp_converter_tab
        print("✓ webp_converter_tab imported successfully")
    except Exception as e:
        print(f"✗ Failed to import webp_converter_tab: {e}")
        return False
    
    return True

def test_dependencies():
    """Test that all required dependencies are available."""
    print("\nTesting dependencies...")
    
    dependencies = [
        ('tkinter', 'GUI framework'),
        ('PIL', 'Image processing'),
        ('psutil', 'System utilities'),
        ('pathlib', 'Path operations'),
        ('threading', 'Threading support'),
        ('json', 'JSON handling'),
        ('logging', 'Logging support'),
        ('datetime', 'Date/time handling'),
        ('argparse', 'Command line parsing'),
        ('concurrent.futures', 'Concurrent processing'),
        ('multiprocessing', 'Multiprocessing support'),
        ('ctypes', 'C library interface'),
        ('msvcrt', 'Microsoft C runtime'),
        ('fnmatch', 'Filename matching'),
        ('difflib', 'String similarity'),
        ('re', 'Regular expressions'),
        ('os', 'Operating system interface'),
        ('shutil', 'File operations'),
        ('time', 'Time functions'),
        ('queue', 'Queue support')
    ]
    
    all_good = True
    
    for module_name, description in dependencies:
        try:
            __import__(module_name)
            print(f"✓ {module_name} ({description})")
        except ImportError as e:
            print(f"✗ {module_name} ({description}): {e}")
            all_good = False
    
    return all_good

def test_core_functionality():
    """Test core functionality without GUI."""
    print("\nTesting core functionality...")
    
    try:
        # Test FileMatcher
        from filename_matcher_tab import FileMatcher
        matcher = FileMatcher()
        matcher.set_confidence_threshold(0.5)
        print("✓ FileMatcher created and configured")
    except Exception as e:
        print(f"✗ FileMatcher test failed: {e}")
        return False
    
    try:
        # Test FileMoverCore
        from file_mover_tab import FileMoverCore
        mover = FileMoverCore()
        mover.set_operation_mode('copy')
        print("✓ FileMoverCore created and configured")
    except Exception as e:
        print(f"✗ FileMoverCore test failed: {e}")
        return False
    
    try:
        # Test WEBPConverterCore
        from webp_converter_tab import WEBPConverterCore
        converter = WEBPConverterCore()
        converter.quality = 95
        print("✓ WEBPConverterCore created and configured")
    except Exception as e:
        print(f"✗ WEBPConverterCore test failed: {e}")
        return False
    
    return True

def main():
    """Run all tests."""
    print("File Commander Test Suite")
    print("=" * 40)
    
    all_passed = True
    
    # Test imports
    if not test_imports():
        all_passed = False
    
    # Test dependencies
    if not test_dependencies():
        all_passed = False
    
    # Test core functionality
    if not test_core_functionality():
        all_passed = False
    
    print("\n" + "=" * 40)
    if all_passed:
        print("✓ All tests passed! File Commander is ready to use.")
        return True
    else:
        print("✗ Some tests failed. Please check the errors above.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)






