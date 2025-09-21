#!/usr/bin/env python3
"""
File Mover Tab for File Commander Ubuntu
Adapted from the original File Mover application with Linux-specific optimizations.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import os
import shutil
import time
import logging
import threading
from pathlib import Path
from typing import List, Set, Optional, Callable, Dict, Any
import fnmatch
from datetime import datetime
import json
import fcntl
import stat
import concurrent.futures
import multiprocessing
import psutil
import subprocess
from threading import Lock


class FileMoverCore:
    """Core file moving operations and logic optimized for Linux."""
    
    def __init__(self):
        self.source_dir: Optional[Path] = None
        self.destination_dir: Optional[Path] = None
        self.excluded_directories: Set[Path] = set()
        self.logger = self._setup_logger()
        self.is_cancelled = False
        self.progress_callback: Optional[Callable] = None
        self.status_callback: Optional[Callable] = None
        self.skip_locked_files = True
        self.skip_temp_download_files = True
        self.max_retry_attempts = 3
        self.retry_delay = 1.0
        self.operation_mode = 'copy'
        
        # Performance optimization settings
        self.max_memory_usage = 8 * 1024 * 1024 * 1024  # 8GB
        self.copy_buffer_size = 64 * 1024 * 1024  # 64MB
        self.max_workers = min(multiprocessing.cpu_count() * 2, 16)
        self.enable_parallel_copying = False
        self.enable_memory_optimization = True
        self.use_rsync = False
        
        # Performance monitoring
        self.bytes_copied = 0
        self.total_bytes = 0
        self.files_copied = 0
        self.start_time = 0
        self.performance_lock = Lock()
    
    def _setup_logger(self) -> logging.Logger:
        """Setup logging configuration."""
        logger = logging.getLogger('FileMoverUbuntu')
        logger.setLevel(logging.DEBUG)
        
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
        
        return logger
    
    def set_progress_callback(self, callback: Callable[[int, str], None]) -> None:
        """Set callback for progress updates."""
        self.progress_callback = callback
    
    def set_status_callback(self, callback: Callable[[str], None]) -> None:
        """Set callback for status updates."""
        self.status_callback = callback
    
    def set_operation_mode(self, mode: str) -> None:
        """Set operation mode: 'copy' or 'move'."""
        if mode not in ['copy', 'move']:
            raise ValueError("Operation mode must be 'copy' or 'move'")
        self.operation_mode = mode
        self.logger.info(f"Operation mode set to: {mode}")
    
    def cancel_operation(self) -> None:
        """Cancel the current operation."""
        self.is_cancelled = True
        self.logger.info("Operation cancelled by user")
    
    def _get_memory_usage(self) -> int:
        """Get current memory usage in bytes."""
        try:
            process = psutil.Process()
            return process.memory_info().rss
        except Exception:
            return 0
    
    def _check_memory_limit(self) -> bool:
        """Check if memory usage is within limits."""
        if not self.enable_memory_optimization:
            return True
        
        current_memory = self._get_memory_usage()
        return current_memory < self.max_memory_usage
    
    def _update_performance_stats(self, bytes_copied: int, files_copied: int = 1) -> None:
        """Update performance statistics."""
        with self.performance_lock:
            self.bytes_copied += bytes_copied
            self.files_copied += files_copied
    
    def _get_copy_speed(self) -> float:
        """Get current copy speed in MB/s."""
        if self.start_time == 0:
            return 0.0
        
        elapsed_time = time.time() - self.start_time
        if elapsed_time == 0:
            return 0.0
        
        with self.performance_lock:
            return (self.bytes_copied / (1024 * 1024)) / elapsed_time
    
    def _calculate_total_file_size(self, files: List[Path]) -> int:
        """Calculate total size of all files to be copied."""
        total_size = 0
        for file_path in files:
            try:
                if file_path.exists():
                    total_size += file_path.stat().st_size
            except (OSError, PermissionError):
                continue
        return total_size
    
    def _format_bytes(self, bytes_value: int) -> str:
        """Format bytes into human readable format."""
        if bytes_value == 0:
            return "0 B"
        
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if bytes_value < 1024.0:
                return f"{bytes_value:.1f} {unit}"
            bytes_value /= 1024.0
        return f"{bytes_value:.1f} PB"
    
    def _get_estimated_time_remaining(self, current: int, total: int) -> str:
        """Get estimated time remaining in MM:SS format."""
        if current == 0 or total == 0:
            return "--:--"
        
        elapsed_time = time.time() - self.start_time
        if elapsed_time < 0.5:
            return "--:--"
        
        progress_ratio = current / total
        if progress_ratio <= 0:
            return "--:--"
        
        if progress_ratio < 0.005:
            return "--:--"
        
        estimated_total_time = elapsed_time / progress_ratio
        remaining_time = estimated_total_time - elapsed_time
        
        max_remaining = 24 * 60 * 60  # 24 hours
        if remaining_time > max_remaining:
            return "24:00+"
        
        if remaining_time <= 0:
            return "00:00"
        
        minutes = int(remaining_time // 60)
        seconds = int(remaining_time % 60)
        
        return f"{minutes:02d}:{seconds:02d}"
    
    def _is_file_locked(self, file_path: Path) -> bool:
        """Check if a file is currently locked or in use (Linux-specific)."""
        try:
            with open(file_path, 'r+b') as f:
                fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)
                return False
        except (IOError, OSError, PermissionError):
            return True
        except Exception:
            return True
    
    def _is_file_being_written(self, file_path: Path) -> bool:
        """Check if a file is currently being written to."""
        try:
            if not file_path.exists():
                return False
            
            if self._is_temporary_download_file(file_path):
                return True
            
            size1 = file_path.stat().st_size
            time.sleep(0.1)
            size2 = file_path.stat().st_size
            
            return size1 != size2
        except Exception:
            return False
    
    def _is_temporary_download_file(self, file_path: Path) -> bool:
        """Check if a file is a temporary download file."""
        file_name = file_path.name.lower()
        temp_extensions = ['.parts', '.part', '.tmp', '.temp', '.download', '.crdownload', '.!qB']
        
        if any(file_name.endswith(ext) for ext in temp_extensions):
            return True
        
        temp_patterns = ['~$', '.lock', '.lck', '.swp', '.bak']
        if any(pattern in file_name for pattern in temp_patterns):
            return True
        
        return False
    
    def _wait_for_file_unlock(self, file_path: Path, max_wait_time: float = 5.0) -> bool:
        """Wait for a file to become unlocked."""
        start_time = time.time()
        
        while time.time() - start_time < max_wait_time:
            if not self._is_file_locked(file_path):
                return True
            time.sleep(0.5)
        
        return False
    
    def _update_progress(self, current: int, total: int, status: str = "") -> None:
        """Update progress and status."""
        if self.progress_callback:
            percentage = int((current / total) * 100) if total > 0 else 0
            speed = self._get_copy_speed()
            time_remaining = self._get_estimated_time_remaining(current, total)
            files_remaining = total - current
            
            with self.performance_lock:
                bytes_copied = self.bytes_copied
                total_bytes = self.total_bytes
            
            self.progress_callback(percentage, status, speed, time_remaining, files_remaining, total, bytes_copied, total_bytes)
        
        if self.status_callback:
            self.status_callback(status)
    
    def _should_exclude(self, folder_path: Path) -> bool:
        """Check if folder should be excluded."""
        if folder_path in self.excluded_directories:
            return True
        
        for excluded_dir in self.excluded_directories:
            try:
                folder_path.relative_to(excluded_dir)
                return True
            except ValueError:
                continue
        
        if self.destination_dir and self.source_dir:
            if folder_path.resolve() == self.destination_dir.resolve():
                return True
            
            try:
                folder_path.relative_to(self.destination_dir)
                return True
            except ValueError:
                pass
            
            if folder_path != self.source_dir:
                try:
                    self.destination_dir.relative_to(folder_path)
                    return True
                except ValueError:
                    pass
        
        return False
    
    def scan_files(self, source_path: Path) -> List[Path]:
        """Recursively scan for files to copy."""
        self.logger.info(f"Scanning directory for files: {source_path}")
        
        files = []
        excluded_count = 0
        directories_scanned = 0
        
        try:
            for root, dirs, file_list in os.walk(source_path):
                root_path = Path(root)
                directories_scanned += 1
                
                if self.is_cancelled:
                    break
                
                if directories_scanned % 100 == 0:
                    self.logger.info(f"Scanned {directories_scanned} directories, found {len(files)} files so far...")
                
                original_dirs = dirs[:]
                dirs[:] = [d for d in dirs if not self._should_exclude(root_path / d)]
                
                excluded_dirs = [d for d in original_dirs if d not in dirs]
                for excluded_dir in excluded_dirs:
                    excluded_count += 1
                    self.logger.info(f"Excluded directory: {root_path / excluded_dir}")
                
                for filename in file_list:
                    if self.is_cancelled:
                        break
                    
                    file_path = root_path / filename
                    files.append(file_path)
            
            self.logger.info(f"Scanning complete: {directories_scanned} directories scanned")
            self.logger.info(f"Found {len(files)} files to copy")
            self.logger.info(f"Excluded {excluded_count} directories")
            return files
            
        except PermissionError as e:
            self.logger.error(f"Permission denied accessing {source_path}: {e}")
            raise
        except Exception as e:
            self.logger.error(f"Error scanning directory {source_path}: {e}")
            raise
    
    def _copy_file_with_locked_handling(self, source_file: Path, dest_file: Path) -> Dict[str, Any]:
        """Copy or move a single file with handling for locked files."""
        result = {'success': False, 'reason': '', 'locked': False}
        operation = 'move' if self.operation_mode == 'move' else 'copy'
        
        try:
            if self._is_temporary_download_file(source_file):
                if self.skip_temp_download_files:
                    self.logger.info(f"Skipping temporary download file: {source_file}")
                    result['reason'] = 'Temporary download file (skipped)'
                    return result
            
            if self._is_file_locked(source_file):
                if self.skip_locked_files:
                    self.logger.info(f"Skipping locked file: {source_file}")
                    result['reason'] = 'File is locked'
                    result['locked'] = True
                    return result
                else:
                    self.logger.info(f"File is locked, waiting for unlock: {source_file}")
                    if not self._wait_for_file_unlock(source_file):
                        self.logger.warning(f"File remained locked after timeout: {source_file}")
                        result['reason'] = 'File remained locked after timeout'
                        result['locked'] = True
                        return result
            
            if self._is_file_being_written(source_file):
                if self.skip_locked_files:
                    self.logger.info(f"Skipping file being written: {source_file}")
                    result['reason'] = 'File is being written to'
                    return result
                else:
                    self.logger.info(f"File is being written, waiting for completion: {source_file}")
                    for _ in range(10):
                        if not self._is_file_being_written(source_file):
                            break
                        time.sleep(0.1)
                    else:
                        self.logger.warning(f"File still being written after timeout: {source_file}")
                        if self.skip_locked_files:
                            result['reason'] = 'File still being written after timeout'
                            return result
            
            # Attempt to copy or move the file
            if self.operation_mode == 'move':
                try:
                    os.rename(source_file, dest_file)
                    result['success'] = True
                except OSError:
                    # Cross-filesystem move - copy then delete
                    shutil.copy2(source_file, dest_file)
                    source_file.unlink()
                    result['success'] = True
            else:
                shutil.copy2(source_file, dest_file)
                result['success'] = True
            
            if result['success']:
                file_size = source_file.stat().st_size
                self._update_performance_stats(file_size, 1)
            
        except PermissionError as e:
            self.logger.warning(f"Permission denied copying {source_file}: {e}")
            result['reason'] = f'Permission denied: {e}'
        except OSError as e:
            if "text file busy" in str(e).lower() or "device or resource busy" in str(e).lower():
                self.logger.warning(f"File in use, skipping: {source_file}")
                result['reason'] = 'File is being used by another process'
                result['locked'] = True
            else:
                self.logger.error(f"OS error copying {source_file}: {e}")
                result['reason'] = f'OS error: {e}'
        except Exception as e:
            self.logger.error(f"Unexpected error copying {source_file}: {e}")
            result['reason'] = f'Unexpected error: {e}'
        
        return result
    
    def _get_unique_filename(self, dest_path: Path) -> Path:
        """Get a unique filename if the file already exists."""
        if not dest_path.exists():
            return dest_path
        
        stem = dest_path.stem
        suffix = dest_path.suffix
        parent = dest_path.parent
        
        counter = 1
        while True:
            new_name = f"{stem}_{counter}{suffix}"
            new_path = parent / new_name
            if not new_path.exists():
                return new_path
            counter += 1
    
    def _find_rsync_executable(self) -> Optional[str]:
        """Find rsync executable on the system."""
        try:
            result = subprocess.run(['which', 'rsync'], capture_output=True, text=True)
            if result.returncode == 0:
                return result.stdout.strip()
        except Exception:
            pass
        return None
    
    def _execute_rsync_operation(self, source_paths: List[str], destination_path: str) -> Dict[str, Any]:
        """Execute file operation using rsync."""
        rsync_path = self._find_rsync_executable()
        if not rsync_path:
            raise FileNotFoundError("rsync executable not found. Please install rsync or disable the rsync option.")
        
        try:
            # Prepare rsync command
            operation = '--remove-source-files' if self.operation_mode == 'move' else ''
            
            # Build source paths
            source_args = []
            for source_path in source_paths:
                source_args.append(f"{source_path}/")
            
            command = [
                rsync_path,
                '-av',  # archive mode, verbose
                '--progress',  # show progress
                '--human-readable',  # human readable sizes
                operation,  # move or copy
                *source_args,
                destination_path
            ]
            
            # Remove empty strings from command
            command = [arg for arg in command if arg]
            
            self.logger.info(f"Executing rsync command: {' '.join(command)}")
            result = subprocess.run(command, capture_output=True, text=True, timeout=3600)
            
            if result.returncode == 0:
                return {
                    'success': True,
                    'message': 'rsync operation completed successfully',
                    'stdout': result.stdout,
                    'stderr': result.stderr
                }
            else:
                return {
                    'success': False,
                    'message': f'rsync operation failed (return code {result.returncode})',
                    'stdout': result.stdout,
                    'stderr': result.stderr
                }
                
        except subprocess.TimeoutExpired:
            return {
                'success': False,
                'message': 'rsync operation timed out',
                'stdout': '',
                'stderr': 'Operation exceeded 1 hour timeout'
            }
        except Exception as e:
            return {
                'success': False,
                'message': f'rsync operation failed: {str(e)}',
                'stdout': '',
                'stderr': str(e)
            }
    
    def move_files(self, source_paths: List[str], destination_path: str) -> Dict[str, Any]:
        """Main method to copy files from source directories to destination."""
        self.destination_dir = Path(destination_path)
        self.excluded_directories = set()
        self.is_cancelled = False
        
        start_time = time.time()
        self.start_time = start_time
        
        # Reset performance counters
        self.bytes_copied = 0
        self.files_copied = 0
        
        results = {
            'success': False,
            'total_files': 0,
            'copied_files': 0,
            'failed_files': 0,
            'skipped_files': 0,
            'locked_files': 0,
            'duplicate_files': 0,
            'errors': [],
            'skipped_file_details': [],
            'duration': 0,
            'total_bytes_copied': 0,
            'average_speed_mbps': 0.0
        }
        
        try:
            if not source_paths:
                raise ValueError("No source directories provided")
            
            # Check if rsync should be used
            if self.use_rsync:
                self.logger.info("Using rsync for file operations")
                return self._execute_rsync_operation(source_paths, destination_path)
            
            # Validate each source directory
            valid_sources = []
            for source_path in source_paths:
                source_dir = Path(source_path)
                if not source_dir.exists():
                    self.logger.warning(f"Source directory does not exist: {source_path}")
                    continue
                if not source_dir.is_dir():
                    self.logger.warning(f"Source path is not a directory: {source_path}")
                    continue
                valid_sources.append(source_dir)
            
            if not valid_sources:
                raise ValueError("No valid source directories found")
            
            # Create destination directory if it doesn't exist
            self.destination_dir.mkdir(parents=True, exist_ok=True)
            
            operation_name = 'move' if self.operation_mode == 'move' else 'copy'
            self.logger.info(f"Starting file {operation_name} operation from {len(valid_sources)} source directories")
            
            # Scan for files from all source directories
            self._update_progress(0, 100, "Scanning for files...")
            all_files = []
            
            for i, source_dir in enumerate(valid_sources):
                if self.is_cancelled:
                    break
                
                self.logger.info(f"Scanning source directory {i+1}/{len(valid_sources)}: {source_dir}")
                self.source_dir = source_dir
                files = self.scan_files(source_dir)
                all_files.extend(files)
            
            if self.is_cancelled:
                self.logger.info("Operation cancelled during scanning")
                return results
            
            results['total_files'] = len(all_files)
            
            if not all_files:
                self.logger.info("No files found to copy")
                results['success'] = True
                results['duration'] = time.time() - start_time
                return results
            
            # Calculate total file size
            self._update_progress(0, 100, "Calculating total file size...")
            self.total_bytes = self._calculate_total_file_size(all_files)
            self.logger.info(f"Total size to copy: {self._format_bytes(self.total_bytes)}")
            
            # Copy or move files
            operation_name = 'Moving' if self.operation_mode == 'move' else 'Copying'
            self._update_progress(0, len(all_files), f"{operation_name} {len(all_files)} files...")
            
            # Process files sequentially
            for i, source_file in enumerate(all_files):
                if self.is_cancelled:
                    break
                
                dest_file = self.destination_dir / source_file.name
                
                # Handle duplicate filenames
                if dest_file.exists():
                    dest_file = self._get_unique_filename(dest_file)
                    results['duplicate_files'] += 1
                
                # Update progress
                operation = 'Moving' if self.operation_mode == 'move' else 'Copying'
                self._update_progress(i, len(all_files), f"{operation} {source_file.name}...")
                
                # Copy or move file
                file_result = self._copy_file_with_locked_handling(source_file, dest_file)
                if file_result['success']:
                    results['copied_files'] += 1
                    operation_past = 'moved' if self.operation_mode == 'move' else 'copied'
                    self.logger.debug(f"Successfully {operation_past}: {source_file.name}")
                else:
                    results['failed_files'] += 1
                    results['skipped_files'] += 1
                    results['skipped_file_details'].append({
                        'file': str(source_file),
                        'reason': file_result.get('reason', 'Unknown error')
                    })
                    if file_result.get('locked', False):
                        results['locked_files'] += 1
                    operation_past = 'move' if self.operation_mode == 'move' else 'copy'
                    self.logger.warning(f"Failed to {operation_past} file: {source_file.name}")
            
            # Final progress update
            if not self.is_cancelled:
                self._update_progress(len(all_files), len(all_files), "Operation completed")
                results['success'] = True
            
        except Exception as e:
            error_msg = f"Fatal error during operation: {e}"
            self.logger.error(error_msg)
            results['errors'].append(error_msg)
            
        finally:
            results['duration'] = time.time() - start_time
            results['total_bytes_copied'] = self.bytes_copied
            results['average_speed_mbps'] = self._get_copy_speed()
            
            self.logger.info(f"Operation completed in {results['duration']:.2f} seconds")
            operation_past = 'moved' if self.operation_mode == 'move' else 'copied'
            self.logger.info(f"Results: {results['copied_files']} files {operation_past}, "
                           f"{results['failed_files']} failed, "
                           f"{results['duplicate_files']} duplicates, "
                           f"{results['skipped_files']} files skipped ({results['locked_files']} locked)")
            self.logger.info(f"Performance: {results['total_bytes_copied'] / (1024*1024):.1f} MB {operation_past} "
                           f"at {results['average_speed_mbps']:.1f} MB/s")
        
        return results


class FileMoverTab:
    """File Mover tab for File Commander Ubuntu."""
    
    def __init__(self, parent, main_app):
        self.parent = parent
        self.main_app = main_app
        self.core = FileMoverCore()
        self.source_directories = []
        self.destination_directory = ""
        self.operation_thread = None
        self.is_operation_running = False
        
        # Create tab frame
        self.frame = ttk.Frame(parent)
        self.create_widgets()
        self.setup_layout()
        
        # Setup callbacks
        self.core.set_progress_callback(self.update_progress)
        self.core.set_status_callback(self.update_status)
    
    def create_widgets(self):
        """Create all GUI widgets for this tab."""
        # Main frame
        self.main_frame = ttk.Frame(self.frame, padding="10")
        
        # Source directories selection
        self.source_frame = ttk.LabelFrame(self.main_frame, text="Source Directories", padding="5")
        
        # Source directories listbox
        self.listbox_frame = ttk.Frame(self.source_frame)
        self.source_listbox = tk.Listbox(self.listbox_frame, height=4)
        source_scrollbar = ttk.Scrollbar(self.listbox_frame, orient=tk.VERTICAL, command=self.source_listbox.yview)
        self.source_listbox.configure(yscrollcommand=source_scrollbar.set)
        
        self.source_listbox.grid(row=0, column=0, sticky=(tk.W, tk.E))
        source_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        # Source directory buttons
        self.source_button_frame = ttk.Frame(self.source_frame)
        self.add_source_btn = ttk.Button(self.source_button_frame, text="Add Directory", command=self.add_source_directory)
        self.remove_source_btn = ttk.Button(self.source_button_frame, text="Remove Selected", command=self.remove_source_directory)
        
        self.add_source_btn.grid(row=0, column=0, padx=(0, 5))
        self.remove_source_btn.grid(row=0, column=1, padx=(5, 0))
        
        # Destination directory selection
        self.dest_frame = ttk.LabelFrame(self.main_frame, text="Destination Directory", padding="5")
        self.destination_var = tk.StringVar()
        self.destination_entry = ttk.Entry(self.dest_frame, textvariable=self.destination_var, width=60)
        self.dest_browse_btn = ttk.Button(self.dest_frame, text="Browse", command=self.browse_destination)
        
        # Settings frame
        self.settings_frame = ttk.LabelFrame(self.main_frame, text="Settings", padding="5")
        
        # Operation mode
        self.operation_mode_var = tk.StringVar(value='copy')
        self.operation_frame = ttk.Frame(self.settings_frame)
        ttk.Label(self.operation_frame, text="Operation Mode:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        
        self.copy_radio = ttk.Radiobutton(self.operation_frame, text="Copy Files", variable=self.operation_mode_var, value='copy', command=self.on_operation_mode_changed)
        self.move_radio = ttk.Radiobutton(self.operation_frame, text="Move Files", variable=self.operation_mode_var, value='move', command=self.on_operation_mode_changed)
        
        self.copy_radio.grid(row=0, column=1, sticky=tk.W, padx=(0, 20))
        self.move_radio.grid(row=0, column=2, sticky=tk.W)
        
        # Options
        self.skip_temp_files_var = tk.BooleanVar(value=True)
        self.temp_files_check = ttk.Checkbutton(self.settings_frame, text="Skip temporary download files (.parts, .tmp, etc.)", variable=self.skip_temp_files_var, command=self.on_temp_files_option_changed)
        
        self.enable_parallel_var = tk.BooleanVar(value=False)
        self.parallel_check = ttk.Checkbutton(self.settings_frame, text="Enable parallel file copying (faster but may cause issues)", variable=self.enable_parallel_var, command=self.on_parallel_option_changed)
        
        self.use_rsync_var = tk.BooleanVar(value=False)
        self.rsync_check = ttk.Checkbutton(self.settings_frame, text="Use rsync for file operations (faster and more reliable)", variable=self.use_rsync_var, command=self.on_rsync_option_changed)
        
        # Progress frame
        self.progress_frame = ttk.LabelFrame(self.main_frame, text="Progress", padding="5")
        
        # Status text
        self.progress_var = tk.StringVar(value="Ready")
        self.progress_label = ttk.Label(self.progress_frame, textvariable=self.progress_var)
        
        # Progress bar
        self.progress_bar = ttk.Progressbar(self.progress_frame, mode='determinate')
        
        # Progress info
        self.progress_info_frame = ttk.Frame(self.progress_frame)
        
        # File count display
        ttk.Label(self.progress_info_frame, text="Files:").grid(row=0, column=0, sticky=tk.W)
        self.file_count_var = tk.StringVar(value="0 / 0")
        ttk.Label(self.progress_info_frame, textvariable=self.file_count_var, font=('Arial', 9)).grid(row=0, column=1, sticky=tk.W, padx=(5, 0))
        
        # Speed display
        ttk.Label(self.progress_info_frame, text="Speed:").grid(row=0, column=2, sticky=tk.W, padx=(20, 0))
        self.speed_var = tk.StringVar(value="0.0 MB/s")
        ttk.Label(self.progress_info_frame, textvariable=self.speed_var, font=('Arial', 9)).grid(row=0, column=3, sticky=tk.W, padx=(5, 0))
        
        # File size display
        ttk.Label(self.progress_info_frame, text="Size:").grid(row=1, column=0, sticky=tk.W, pady=(5, 0))
        self.file_size_var = tk.StringVar(value="0 / 0 B")
        ttk.Label(self.progress_info_frame, textvariable=self.file_size_var, font=('Arial', 9)).grid(row=1, column=1, sticky=tk.W, padx=(5, 0), pady=(5, 0))
        
        # Time remaining display
        ttk.Label(self.progress_info_frame, text="Time Remaining:").grid(row=1, column=2, sticky=tk.W, padx=(20, 0), pady=(5, 0))
        self.time_remaining_var = tk.StringVar(value="--:--")
        ttk.Label(self.progress_info_frame, textvariable=self.time_remaining_var, font=('Arial', 9)).grid(row=1, column=3, sticky=tk.W, padx=(5, 0), pady=(5, 0))
        
        # Control buttons
        self.control_frame = ttk.Frame(self.progress_frame)
        self.start_btn = ttk.Button(self.control_frame, text="Start Copy", command=self.start_operation)
        self.cancel_btn = ttk.Button(self.control_frame, text="Cancel", command=self.cancel_operation, state='disabled')
        
        self.start_btn.grid(row=0, column=0, padx=(0, 5))
        self.cancel_btn.grid(row=0, column=1, padx=(5, 0))
    
    def setup_layout(self):
        """Setup widget layout."""
        # Configure grid weights
        self.frame.columnconfigure(0, weight=1)
        self.frame.rowconfigure(0, weight=1)
        self.main_frame.columnconfigure(0, weight=1)
        self.main_frame.rowconfigure(4, weight=1)
        
        # Pack main components
        self.main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Source directories
        self.source_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        self.source_frame.columnconfigure(0, weight=1)
        
        self.listbox_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 5))
        self.listbox_frame.columnconfigure(0, weight=1)
        
        self.source_button_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E))
        
        # Destination directory
        self.dest_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        self.dest_frame.columnconfigure(0, weight=1)
        
        self.destination_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))
        self.dest_browse_btn.grid(row=0, column=1, padx=(5, 0))
        
        # Settings
        self.settings_frame.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        self.settings_frame.columnconfigure(0, weight=1)
        
        self.operation_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        self.temp_files_check.grid(row=1, column=0, sticky=tk.W)
        self.parallel_check.grid(row=2, column=0, sticky=tk.W, pady=(5, 0))
        self.rsync_check.grid(row=3, column=0, sticky=tk.W, pady=(5, 0))
        
        # Progress
        self.progress_frame.grid(row=3, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        self.progress_frame.columnconfigure(0, weight=1)
        
        self.progress_label.grid(row=0, column=0, sticky=tk.W)
        self.progress_bar.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(5, 0))
        self.progress_info_frame.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=(5, 0))
        self.control_frame.grid(row=3, column=0, pady=(10, 0))
    
    def add_source_directory(self):
        """Add a source directory."""
        directory = filedialog.askdirectory(title="Select Source Directory")
        if directory:
            if directory not in self.source_directories:
                self.source_directories.append(directory)
                self.source_listbox.insert(tk.END, directory)
                self.main_app.update_status(f"Added source directory: {directory}")
            else:
                messagebox.showinfo("Info", "Directory is already in the list")
    
    def remove_source_directory(self):
        """Remove selected source directory."""
        selection = self.source_listbox.curselection()
        if selection:
            index = selection[0]
            directory = self.source_directories.pop(index)
            self.source_listbox.delete(index)
            self.main_app.update_status(f"Removed source directory: {directory}")
    
    def browse_destination(self):
        """Browse for destination directory."""
        directory = filedialog.askdirectory(title="Select Destination Directory")
        if directory:
            self.destination_directory = directory
            self.destination_var.set(directory)
            self.main_app.update_status(f"Destination directory selected: {directory}")
    
    def on_operation_mode_changed(self):
        """Handle operation mode change."""
        mode = self.operation_mode_var.get()
        self.core.set_operation_mode(mode)
        if mode == 'move':
            self.start_btn.config(text="Start Move")
        else:
            self.start_btn.config(text="Start Copy")
    
    def on_temp_files_option_changed(self):
        """Handle temporary files option change."""
        self.core.skip_temp_download_files = self.skip_temp_files_var.get()
    
    def on_parallel_option_changed(self):
        """Handle parallel copying option change."""
        self.core.enable_parallel_copying = self.enable_parallel_var.get()
    
    def on_rsync_option_changed(self):
        """Handle rsync option change."""
        self.core.use_rsync = self.use_rsync_var.get()
    
    def update_progress(self, percentage: int, status: str, speed: float = 0.0, time_remaining: str = "--:--", files_remaining: int = 0, total_files: int = 0, bytes_copied: int = 0, total_bytes: int = 0):
        """Update progress bar and status."""
        def update():
            self.progress_bar['value'] = percentage
            self.progress_var.set(status)
            self.speed_var.set(f"{speed:.1f} MB/s")
            self.time_remaining_var.set(time_remaining)
            self.file_count_var.set(f"{files_remaining} / {total_files}")
            
            if total_bytes > 0:
                copied_str = self.core._format_bytes(bytes_copied)
                total_str = self.core._format_bytes(total_bytes)
                self.file_size_var.set(f"{copied_str} / {total_str}")
            else:
                self.file_size_var.set("0 / 0 B")
        
        self.frame.after(0, update)
    
    def update_status(self, status: str):
        """Update status text."""
        def update():
            self.progress_var.set(status)
        
        self.frame.after(0, update)
    
    def start_operation(self):
        """Start the file operation."""
        if self.is_operation_running:
            return
        
        # Validate inputs
        if not self.source_directories:
            messagebox.showerror("Error", "Please select at least one source directory")
            return
        
        if not self.destination_directory:
            messagebox.showerror("Error", "Please select a destination directory")
            return
        
        # Update UI
        self.start_btn.config(state='disabled')
        self.cancel_btn.config(state='normal')
        self.is_operation_running = True
        
        # Start operation in thread
        self.operation_thread = threading.Thread(target=self.run_operation)
        self.operation_thread.daemon = True
        self.operation_thread.start()
    
    def run_operation(self):
        """Run the file operation in a separate thread."""
        try:
            results = self.core.move_files(self.source_directories, self.destination_directory)
            
            # Show completion message
            if results['success']:
                operation_past = 'moved' if self.core.operation_mode == 'move' else 'copied'
                message = f"Operation completed successfully!\n\n"
                message += f"{operation_past.title()}: {results['copied_files']} files\n"
                message += f"Failed: {results['failed_files']} files\n"
                if results['duplicate_files'] > 0:
                    message += f"Duplicates: {results['duplicate_files']} files\n"
                if results['skipped_files'] > 0:
                    message += f"Skipped: {results['skipped_files']} files ({results['locked_files']} locked)\n"
                message += f"Duration: {results['duration']:.2f} seconds\n"
                if results['total_bytes_copied'] > 0:
                    message += f"Speed: {results['average_speed_mbps']:.1f} MB/s"
                
                self.frame.after(0, lambda: messagebox.showinfo("Success", message))
            else:
                self.frame.after(0, lambda: messagebox.showerror("Error", "Operation failed. Check the log for details."))
                
        except Exception as e:
            self.frame.after(0, lambda: messagebox.showerror("Error", f"Unexpected error: {e}"))
        
        finally:
            # Reset UI
            self.frame.after(0, self.operation_completed)
    
    def operation_completed(self):
        """Called when operation is completed."""
        self.start_btn.config(state='normal')
        self.cancel_btn.config(state='disabled')
        self.is_operation_running = False
        self.progress_bar['value'] = 0
        self.progress_var.set("Ready")
        self.speed_var.set("0.0 MB/s")
        self.time_remaining_var.set("--:--")
        self.file_count_var.set("0 / 0")
        self.file_size_var.set("0 / 0 B")
        self.main_app.operation_completed()
    
    def cancel_operation(self):
        """Cancel the current operation."""
        if self.is_operation_running:
            self.core.cancel_operation()
            self.main_app.update_status("Cancelling operation...")
    
    def refresh(self):
        """Refresh the tab."""
        self.progress_var.set("Ready")
        self.progress_bar['value'] = 0
    
    def reset(self):
        """Reset tab to default state."""
        self.source_directories = []
        self.destination_directory = ""
        self.destination_var.set("")
        self.operation_mode_var.set('copy')
        self.skip_temp_files_var.set(True)
        self.enable_parallel_var.set(False)
        self.use_rsync_var.set(False)
        self.progress_var.set("Ready")
        self.progress_bar['value'] = 0
        
        # Clear listbox
        self.source_listbox.delete(0, tk.END)
        
        # Reset core
        self.core.set_operation_mode('copy')
        self.core.skip_temp_download_files = True
        self.core.enable_parallel_copying = False
        self.core.use_rsync = False
    
    def load_config(self, config: dict):
        """Load configuration for this tab."""
        if 'source_directories' in config:
            self.source_directories = config['source_directories']
            for directory in self.source_directories:
                self.source_listbox.insert(tk.END, directory)
        if 'destination_directory' in config:
            self.destination_directory = config['destination_directory']
            self.destination_var.set(self.destination_directory)
        if 'operation_mode' in config:
            self.operation_mode_var.set(config['operation_mode'])
            self.core.set_operation_mode(config['operation_mode'])
        if 'skip_temp_files' in config:
            self.skip_temp_files_var.set(config['skip_temp_files'])
            self.core.skip_temp_download_files = config['skip_temp_files']
        if 'enable_parallel' in config:
            self.enable_parallel_var.set(config['enable_parallel'])
            self.core.enable_parallel_copying = config['enable_parallel']
        if 'use_rsync' in config:
            self.use_rsync_var.set(config['use_rsync'])
            self.core.use_rsync = config['use_rsync']
    
    def get_config(self) -> dict:
        """Get current configuration for this tab."""
        return {
            'source_directories': self.source_directories,
            'destination_directory': self.destination_directory,
            'operation_mode': self.operation_mode_var.get(),
            'skip_temp_files': self.skip_temp_files_var.get(),
            'enable_parallel': self.enable_parallel_var.get(),
            'use_rsync': self.use_rsync_var.get()
        }
