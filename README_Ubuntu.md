# File Commander Ubuntu v1.0

A unified file management application that combines three powerful tools into a single, easy-to-use interface with a tabbed menu system, optimized for Ubuntu/Linux systems.

## Features

File Commander Ubuntu integrates three existing applications:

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
- **rsync Integration**: Optional use of rsync for faster and more reliable file operations

### 🖼️ WEBP to JPG Converter
- **Batch Conversion**: Convert multiple WEBP files at once with recursive directory processing
- **Quality Control**: Adjustable JPEG quality settings (1-100) with real-time preview
- **Progress Tracking**: Real-time progress bar with file counters and conversion speed
- **Format Support**: Handles standard WEBP, animated WEBP, and various color spaces
- **Smart Processing**: Automatically converts RGBA to RGB with white background

## System Requirements

- **Ubuntu 18.04 LTS or later** (tested on Ubuntu 20.04, 22.04, 24.04)
- **Python 3.8 or higher**
- **GTK+ 3.0** (for tkinter GUI)
- **At least 100 MB free disk space**
- **512 MB RAM minimum** (1 GB recommended)

## Installation

### Option 1: Pre-built Executable (Recommended)

1. Download the latest release from the releases page
2. Extract the files to a folder of your choice
3. Run the installation script:
   ```bash
   chmod +x install_ubuntu.sh
   ./install_ubuntu.sh
   ```
4. The application will be installed to `~/.local/share/file-commander-ubuntu/`
5. A desktop entry will be created for easy access

### Option 2: Run from Source

1. **Install system dependencies**:
   ```bash
   sudo apt update
   sudo apt install python3 python3-pip python3-tk python3-dev
   ```

2. **Install Python dependencies**:
   ```bash
   pip3 install -r requirements_ubuntu.txt
   ```

3. **Run the application**:
   ```bash
   python3 file_commander_ubuntu.py
   ```

### Option 3: Build from Source

1. **Clone or download** the source code
2. **Install build dependencies**:
   ```bash
   sudo apt install python3 python3-pip python3-tk python3-dev build-essential
   pip3 install -r requirements_ubuntu.txt
   ```
3. **Build executable**:
   ```bash
   chmod +x build_ubuntu.sh
   ./build_ubuntu.sh
   ```
4. **Install the built executable**:
   ```bash
   ./install_ubuntu.sh
   ```

## Usage

### Getting Started

1. **Launch File Commander Ubuntu** by:
   - Searching for "File Commander Ubuntu" in your applications menu
   - Running `file-commander-ubuntu` in the terminal
   - Double-clicking the desktop file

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
   - Optionally enable rsync for faster operations (requires rsync to be installed)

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

## Linux-Specific Features

### File Permissions
- Respects Linux file permissions and ownership
- Handles symbolic links appropriately
- Supports extended attributes (xattr) when copying files

### Performance Optimizations
- Uses `fcntl` for file locking instead of Windows-specific APIs
- Optimized for Linux file systems (ext4, btrfs, xfs, etc.)
- Supports rsync integration for large file operations
- Memory-efficient processing for large directories

### System Integration
- Follows Linux desktop standards (XDG Base Directory Specification)
- Configuration stored in `~/.file_commander_config.json`
- Logs stored in `~/.file_commander_ubuntu.log`
- Desktop entry for easy application menu access

## Configuration

### Unified Configuration Management

File Commander Ubuntu automatically saves your settings and remembers:
- Last used directories for each tab
- Quality settings and thresholds
- Operation preferences
- Window state and position

Configuration is stored in `~/.file_commander_config.json`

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

File Commander Ubuntu provides comprehensive logging:
- **Unified Log Viewer**: View logs from all operations in one place
- **Multiple Log Levels**: DEBUG, INFO, WARNING, ERROR, CRITICAL
- **Export Logs**: Save logs to file for troubleshooting
- **Auto-scroll**: Automatically scroll to latest log entries

Logs are stored in `~/.file_commander_ubuntu.log`

## Troubleshooting

### Common Issues

1. **"Permission denied" errors**
   - Check file/folder permissions using `ls -la`
   - Use `chmod` or `chown` to fix permissions
   - Run with appropriate user permissions (not as root)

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
   - Check available disk space with `df -h`

5. **tkinter not found**
   - Install python3-tk: `sudo apt install python3-tk`
   - Verify installation: `python3 -c "import tkinter"`

### Getting Help

If you encounter issues:
1. Check the operation log for detailed error messages
2. Try with a smaller set of files first
3. Verify all paths are accessible and writable
4. Check that all dependencies are properly installed
5. Check system logs: `journalctl --user -f`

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
- **Ubuntu 18.04 LTS+**: Primary target platform
- **Other Linux distributions**: Should work with minor modifications
- **File Systems**: ext4, btrfs, xfs, zfs, and others
- **Network Drives**: NFS, SMB/CIFS, SSHFS
- **Storage Types**: Local drives, USB drives, network storage

### File System Support
- **Long Paths**: Supports Linux long path names (4096+ characters)
- **Unicode**: Full Unicode support for file names
- **Special Characters**: Handles files with special characters
- **Permissions**: Respects Linux file permissions and ownership
- **Symbolic Links**: Properly handles symlinks during operations

## Performance

### Optimizations
- **Efficient Processing**: Uses optimized algorithms for file operations
- **Background Processing**: GUI remains responsive during operations
- **Memory Management**: Processes files efficiently to minimize memory usage
- **Progress Updates**: Real-time feedback without performance impact
- **rsync Integration**: Optional use of rsync for large file operations

### Performance Targets
- **File Operations**: 200+ MB/minute on standard hardware
- **Image Conversion**: 100+ files/minute on standard hardware
- **Memory Usage**: Under 1GB for typical operations
- **Responsiveness**: GUI updates every 100ms during operations

## Uninstallation

To uninstall File Commander Ubuntu:

1. **Run the uninstall script**:
   ```bash
   ./uninstall_ubuntu.sh
   ```

2. **Or manually remove**:
   ```bash
   rm -rf ~/.local/share/file-commander-ubuntu
   rm -f ~/.local/bin/file-commander-ubuntu
   rm -f ~/.local/share/applications/file-commander-ubuntu.desktop
   update-desktop-database ~/.local/share/applications
   ```

## Version History

### v1.0.0 (Current)
- **NEW**: Ubuntu-optimized version of File Commander
- **NEW**: Linux-specific file operations and permissions handling
- **NEW**: rsync integration for large file operations
- **NEW**: Ubuntu desktop integration
- **NEW**: Comprehensive error handling and recovery
- **NEW**: Linux executable build support

## License

This project is open source. Feel free to modify and distribute according to your needs.

## Contributing

Contributions are welcome! Please feel free to submit issues, feature requests, or pull requests.

## Support

For issues or questions:
1. Check the troubleshooting section above
2. Review the operation logs for error details
3. Create an issue with detailed information about your problem
4. Include your Ubuntu version and system information

## Acknowledgments

File Commander Ubuntu is built by adapting the Windows version for Linux systems:
- **Filename Matcher**: Smart file matching and renaming
- **File Mover**: Recursive file copying with exclusion rules
- **WEBP to JPG Converter**: Batch image conversion with quality control

All original functionality has been preserved while providing Linux-specific optimizations and system integration.
