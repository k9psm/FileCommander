#!/usr/bin/env python3
"""
File Commander Web Interface Startup Script
Demonstrates how to start the web interface independently.
"""

import sys
import os
import logging
from pathlib import Path

# Add current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def setup_logging():
    """Setup basic logging for the startup script."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('web_interface_startup.log')
        ]
    )

def check_dependencies():
    """Check if required dependencies are installed."""
    required_packages = ['flask', 'flask_socketio', 'psutil']
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        print("Missing required packages:")
        for package in missing_packages:
            print(f"  - {package}")
        print("\nInstall them with:")
        print(f"pip install {' '.join(missing_packages)}")
        return False
    
    return True

def create_mock_file_commander():
    """Create a mock File Commander instance for testing."""
    class MockFileCommander:
        def __init__(self):
            self.is_operation_running = False
            self.current_operation = None
            self.progress_var = type('obj', (object,), {'get': lambda: 0})()
            self.status_var = type('obj', (object,), {'get': lambda: 'Ready'})()
            
            # Mock tabs
            self.filename_matcher_tab = type('obj', (object,), {})()
            self.file_mover_tab = type('obj', (object,), {})()
            self.webp_converter_tab = type('obj', (object,), {})()
            self.video_renamer_tab = type('obj', (object,), {})()
            
            # Mock logger
            self.logger = logging.getLogger('MockFileCommander')
        
        def get_config_data(self):
            return {
                'version': '1.0',
                'window': {'geometry': '1200x800'},
                'filename_matcher': {},
                'file_mover': {},
                'webp_converter': {},
                'video_renamer': {}
            }
    
    return MockFileCommander()

def main():
    """Main startup function."""
    print("File Commander Web Interface Startup")
    print("=" * 40)
    
    # Setup logging
    setup_logging()
    logger = logging.getLogger('WebInterfaceStartup')
    
    # Check dependencies
    print("Checking dependencies...")
    if not check_dependencies():
        sys.exit(1)
    print("✓ All dependencies found")
    
    # Create mock File Commander instance
    print("Creating mock File Commander instance...")
    mock_app = create_mock_file_commander()
    print("✓ Mock application created")
    
    try:
        # Import and create web interface
        print("Starting web interface...")
        from web_interface import create_web_interface
        
        # Create web interface
        web_interface = create_web_interface(mock_app, host='0.0.0.0', port=5000)
        
        print("✓ Web interface created")
        print("\nStarting server...")
        print("Press Ctrl+C to stop the server")
        
        # Start the server
        web_interface.start_server()
        
        # Keep the script running
        try:
            import time
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\nShutting down...")
            web_interface.stop_server()
            print("✓ Server stopped")
            
    except Exception as e:
        logger.error(f"Error starting web interface: {e}")
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()
