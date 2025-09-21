# File Commander v1.0

A unified file management application that combines three powerful tools into a single, easy-to-use interface with a tabbed menu system.

## Features

File Commander integrates three existing applications:

### 🔍 Filename Matcher
- **Smart File Matching**: Automatically matches files between source and reference folders using intelligent algorithms
- **Preview System**: Review all proposed filename changes before applying them
- **Selective Approval**: Choose which files to rename and which to skip
- **Confidence Scoring**: See how confident the matching algorithm is for each file
- **Pattern Recognition**: Identifies common patterns like PPV codes, FC2 codes, and alphanumeric sequences

### 📁 File Mover
- **Recursive Directory Scanning**: Automatically finds all files within directories
- **Multiple Source Support**: Copy files from multiple source directories to one destination
- **Folder Exclusion System**: Exclude specific folders using exact names or wildcard patterns
- **Operation Modes**: Choose between copy and move operations
- **Real-time Progress Tracking**: Live progress bar with detailed status updates
- **Locked File Handling**: Skip or wait for locked files with retry mechanisms

### 🖼️ WEBP to JPG Converter
- **Batch Conversion**: Convert multiple WEBP files at once with recursive directory processing
- **Quality Control**: Adjustable JPEG quality settings (1-100) with real-time preview
- **Progress Tracking**: Real-time progress bar with file counters and conversion speed
- **Format Support**: Handles standard WEBP, animated WEBP, and various color spaces
- **Smart Processing**: Automatically converts RGBA to RGB with white background

## Installation

### Option 1: Pre-built Executable (Recommended)

1. Download the latest release from the releases page
2. Extract the files to a folder of your choice
3. Run `install.bat` as Administrator to install the application
4. A shortcut will be created on your desktop

### Option 2: Run from Source

1. **Install Python 3.8 or higher** from [python.org](https://python.org)
   - **Important**: Use the official Python installer, NOT Microsoft Store
   - During installation, check "Add Python to PATH"

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application**:
   ```bash
   python file_commander.py
   ```

### Option 3: Build from Source

1. **Clone or download** the source code
2. **Install build dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
3. **Build executable**:
   ```bash
   # On Windows
   build.bat
   
   # Or manually
   python build_windows.py
   ```
4. **Find your executable** in the `dist` folder

## Usage

### Getting Started

1. **Launch File Commander** by double-clicking the executable or running from command line
2. **Select a tab** based on the operation you want to perform:
   - **Filename Matcher**: For renaming files based on reference patterns
   - **File Mover**: For copying or moving files between directories
   - **WEBP Converter**: For converting WEBP images to JPEG format

### Filename Matcher Tab

1. **Select Folders**:
   - Click "Browse" next to "Source Folder" to select the folder containing files you want to rename
   - Click "Browse" next to "Reference Folder" to select the folder with the desired naming pattern

2. **Configure Settings**:
   - Adjust the "Confidence Threshold" slider to control how strict the matching should be
   - Higher values (0.8-1.0) require more similar names
   - Lower values (0.3-0.6) allow more flexible matching

3. **Analyze and Apply**:
   - Click "Analyze Files" to scan both folders and find potential matches
   - Review proposed changes in the table
   - Select which files to rename using checkboxes
   - Click "Apply Selected" to rename the approved files

### File Mover Tab

1. **Select Directories**:
   - Click "Add Directory" to add source directories (supports multiple)
   - Click "Browse" next to "Destination Directory" to select where files will be copied/moved

2. **Configure Settings**:
   - Choose operation mode: "Copy Files" or "Move Files"
   - Enable/disable options like skipping temporary files or parallel copying

3. **Start Operation**:
   - Click "Start Copy" or "Start Move" to begin the operation
   - Monitor progress in real-time with detailed statistics
   - Use "Cancel" to stop the operation if needed

### WEBP Converter Tab

1. **Select Directories**:
   - Click "Browse" next to "Source Directory" to select the folder containing WEBP files
   - Click "Browse" next to "Destination Directory" to select where JPEG files will be saved

2. **Configure Settings**:
   - Adjust JPEG quality using the slider (1-100, default 95)
   - Check "Process subdirectories" to include nested folders

3. **Start Conversion**:
   - Click "Start Conversion" to begin the operation
   - Monitor progress with file counters and conversion speed
   - Use "Cancel" to stop the operation if needed

## Configuration

### Unified Configuration Management

File Commander automatically saves your settings and remembers:
- Last used directories for each tab
- Quality settings and thresholds
- Operation preferences
- Window state and position

Configuration is stored in `%USERPROFILE%\.file_commander_config.json`

### Manual Configuration

You can also save and load configuration profiles:
- **File → Save Configuration**: Save current settings to a file
- **File → Open Configuration**: Load settings from a file
- **File → New**: Reset to default settings

## Keyboard Shortcuts

- **Ctrl+1**: Switch to Filename Matcher tab
- **Ctrl+2**: Switch to File Mover tab
- **Ctrl+3**: Switch to WEBP Converter tab
- **Ctrl+N**: New configuration
- **Ctrl+O**: Open configuration
- **Ctrl+S**: Save configuration
- **F5**: Refresh current tab
- **F1**: Show help (when implemented)

## Logging

File Commander provides comprehensive logging:
- **Unified Log Viewer**: View logs from all operations in one place
- **Multiple Log Levels**: DEBUG, INFO, WARNING, ERROR, CRITICAL
- **Export Logs**: Save logs to file for troubleshooting
- **Auto-scroll**: Automatically scroll to latest log entries

Logs are stored in `%USERPROFILE%\.file_commander.log`

## Troubleshooting

### Common Issues

1. **"Permission denied" errors**
   - Run as Administrator for system folders
   - Check file/folder permissions
   - Ensure files aren't open in other applications

2. **"No files found" messages**
   - Verify directory paths are correct
   - Check if exclusion patterns are too restrictive
   - Ensure source directories contain the expected file types

3. **GUI not responding**
   - Large operations may take time to start
   - Check the log viewer for progress updates
   - Use Cancel button to stop if needed

4. **Memory issues**
   - Close other applications to free up memory
   - Use smaller batches for very large operations
   - Check available disk space

### Getting Help

If you encounter issues:
1. Check the operation log for detailed error messages
2. Try with a smaller set of files first
3. Verify all paths are accessible and writable
4. Check that all dependencies are properly installed

## Technical Details

### Dependencies
- **Python 3.8+**: Core runtime
- **tkinter**: GUI framework (included with Python)
- **Pillow (PIL)**: Image processing library
- **psutil**: System utilities
- **pathlib**: Modern path operations
- **threading**: Background operations
- **PyInstaller**: For building standalone executables

### Supported Systems
- **Windows 10/11**: Primary target platform
- **File Systems**: NTFS, FAT32, exFAT
- **Network Drives**: UNC paths, mapped drives
- **Storage Types**: Local drives, USB drives, network storage

### File System Support
- **Long Paths**: Supports Windows long path names (260+ characters)
- **Unicode**: Full Unicode support for file names
- **Special Characters**: Handles files with special characters
- **Permissions**: Respects Windows file permissions

## Performance

### Optimizations
- **Efficient Processing**: Uses optimized algorithms for file operations
- **Background Processing**: GUI remains responsive during operations
- **Memory Management**: Processes files efficiently to minimize memory usage
- **Progress Updates**: Real-time feedback without performance impact

### Performance Targets
- **File Operations**: 100+ MB/minute on standard hardware
- **Image Conversion**: 50+ files/minute on standard hardware
- **Memory Usage**: Under 1GB for typical operations
- **Responsiveness**: GUI updates every 100ms during operations

## Version History

### v1.0.0 (Current)
- **NEW**: Unified interface combining three file management tools
- **NEW**: Tabbed interface for easy switching between tools
- **NEW**: Unified configuration management
- **NEW**: Shared logging system
- **NEW**: Comprehensive error handling and recovery
- **NEW**: Windows executable build support

## License

This project is open source. Feel free to modify and distribute according to your needs.

## Contributing

Contributions are welcome! Please feel free to submit issues, feature requests, or pull requests.

## Support

For issues or questions:
1. Check the troubleshooting section above
2. Review the operation logs for error details
3. Create an issue with detailed information about your problem

## Acknowledgments

File Commander is built by integrating three existing applications:
- **Filename Matcher**: Smart file matching and renaming
- **File Mover**: Recursive file copying with exclusion rules
- **WEBP to JPG Converter**: Batch image conversion with quality control

All original functionality has been preserved while providing a unified, user-friendly interface.






