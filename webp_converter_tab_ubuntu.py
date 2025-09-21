#!/usr/bin/env python3
"""
WEBP to JPG Converter Tab for File Commander Ubuntu
Adapted from the original WEBP to JPG Converter application with Linux-specific optimizations.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import os
import time
import logging
import threading
from pathlib import Path
from typing import List, Optional, Callable, Dict, Any
from datetime import datetime
from threading import Lock
from PIL import Image, ImageOps


class WEBPConverterCore:
    """Core WEBP to JPEG conversion operations and logic optimized for Linux."""
    
    def __init__(self):
        self.source_dir: Optional[Path] = None
        self.destination_dir: Optional[Path] = None
        self.quality: int = 95
        self.recursive: bool = True
        self.logger = self._setup_logger()
        self.is_cancelled = False
        self.progress_callback: Optional[Callable] = None
        self.status_callback: Optional[Callable] = None
        self.max_retry_attempts = 3
        self.retry_delay = 1.0
        
        # Statistics
        self.total_files = 0
        self.converted_files = 0
        self.failed_files = 0
        self.start_time = None
        self.lock = Lock()
        
    def _setup_logger(self) -> logging.Logger:
        """Set up logging configuration."""
        logger = logging.getLogger('WEBPConverterUbuntu')
        logger.setLevel(logging.DEBUG)
        
        # Clear existing handlers
        for handler in logger.handlers[:]:
            logger.removeHandler(handler)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%H:%M:%S'
        )
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)
        
        return logger
    
    def set_progress_callback(self, callback: Callable[[int, str], None]) -> None:
        """Set callback for progress updates."""
        self.progress_callback = callback
    
    def set_status_callback(self, callback: Callable[[str], None]) -> None:
        """Set callback for status updates."""
        self.status_callback = callback
    
    def _update_progress(self, current: int, total: int, status: str = "") -> None:
        """Update progress and status."""
        if self.progress_callback:
            percentage = int((current / total) * 100) if total > 0 else 0
            self.progress_callback(percentage, status)
        
        if self.status_callback:
            self.status_callback(status)
    
    def _log_and_print(self, level: int, message: str) -> None:
        """Log message and print to console."""
        self.logger.log(level, message)
        print(f"[{logging.getLevelName(level)}] {message}")
    
    def scan_webp_files(self, directory: Path) -> List[Path]:
        """Scan directory for WEBP files recursively."""
        webp_files = []
        
        try:
            if self.recursive:
                for root, dirs, files in os.walk(directory):
                    for file in files:
                        if file.lower().endswith('.webp'):
                            webp_files.append(Path(root) / file)
            else:
                for file in directory.iterdir():
                    if file.is_file() and file.suffix.lower() == '.webp':
                        webp_files.append(file)
        
        except PermissionError as e:
            self.logger.error(f"Permission denied accessing {directory}: {e}")
            raise
        except Exception as e:
            self.logger.error(f"Error scanning directory {directory}: {e}")
            raise
        
        return webp_files
    
    def convert_webp_to_jpg(self, webp_path: Path, jpg_path: Path) -> bool:
        """Convert a single WEBP file to JPEG."""
        try:
            with Image.open(webp_path) as img:
                # Convert RGBA to RGB if necessary
                if img.mode == 'RGBA':
                    # Create white background
                    background = Image.new('RGB', img.size, (255, 255, 255))
                    background.paste(img, mask=img.split()[-1])  # Use alpha channel as mask
                    img = background
                elif img.mode not in ['RGB', 'L']:
                    img = img.convert('RGB')
                
                # Save as JPEG
                img.save(jpg_path, 'JPEG', quality=self.quality, optimize=True)
                return True
                
        except Exception as e:
            self.logger.error(f"Failed to convert {webp_path}: {e}")
            return False
    
    def convert_files(self, source_directory: str, destination_directory: str) -> Dict[str, Any]:
        """Main method to convert WEBP files to JPEG."""
        self.source_dir = Path(source_directory)
        self.destination_dir = Path(destination_directory)
        self.is_cancelled = False
        
        start_time = time.time()
        self.start_time = start_time
        
        # Reset statistics
        self.total_files = 0
        self.converted_files = 0
        self.failed_files = 0
        
        results = {
            'success': False,
            'total_files': 0,
            'converted_files': 0,
            'failed_files': 0,
            'errors': [],
            'duration': 0,
            'average_speed_fps': 0.0
        }
        
        try:
            # Validate source directory
            if not self.source_dir.exists():
                raise ValueError(f"Source directory does not exist: {source_directory}")
            
            if not self.source_dir.is_dir():
                raise ValueError(f"Source path is not a directory: {source_directory}")
            
            # Create destination directory if it doesn't exist
            self.destination_dir.mkdir(parents=True, exist_ok=True)
            
            # Scan for WEBP files
            self._update_progress(0, 100, "Scanning for WEBP files...")
            webp_files = self.scan_webp_files(self.source_dir)
            
            if self.is_cancelled:
                self.logger.info("Operation cancelled during scanning")
                return results
            
            self.total_files = len(webp_files)
            results['total_files'] = self.total_files
            
            if not webp_files:
                self.logger.info("No WEBP files found")
                results['success'] = True
                results['duration'] = time.time() - start_time
                return results
            
            self.logger.info(f"Found {len(webp_files)} WEBP files to convert")
            
            # Convert files
            self._update_progress(0, len(webp_files), f"Converting {len(webp_files)} files...")
            
            for i, webp_file in enumerate(webp_files):
                if self.is_cancelled:
                    break
                
                # Calculate relative path to maintain directory structure
                try:
                    relative_path = webp_file.relative_to(self.source_dir)
                    jpg_path = self.destination_dir / relative_path.with_suffix('.jpg')
                    
                    # Create subdirectories if needed
                    jpg_path.parent.mkdir(parents=True, exist_ok=True)
                    
                except ValueError:
                    # If relative path calculation fails, use filename only
                    jpg_path = self.destination_dir / f"{webp_file.stem}.jpg"
                
                # Update progress
                self._update_progress(i, len(webp_files), f"Converting {webp_file.name}...")
                
                # Convert file
                if self.convert_webp_to_jpg(webp_file, jpg_path):
                    self.converted_files += 1
                    self.logger.debug(f"Successfully converted: {webp_file.name}")
                else:
                    self.failed_files += 1
                    results['errors'].append(f"Failed to convert: {webp_file.name}")
                    self.logger.warning(f"Failed to convert: {webp_file.name}")
            
            # Final progress update
            if not self.is_cancelled:
                self._update_progress(len(webp_files), len(webp_files), "Conversion completed")
                results['success'] = True
            
        except Exception as e:
            error_msg = f"Fatal error during conversion: {e}"
            self.logger.error(error_msg)
            results['errors'].append(error_msg)
            
        finally:
            results['duration'] = time.time() - start_time
            results['converted_files'] = self.converted_files
            results['failed_files'] = self.failed_files
            
            if results['duration'] > 0:
                results['average_speed_fps'] = self.converted_files / results['duration']
            
            self.logger.info(f"Conversion completed in {results['duration']:.2f} seconds")
            self.logger.info(f"Results: {results['converted_files']} files converted, "
                           f"{results['failed_files']} failed")
            if results['average_speed_fps'] > 0:
                self.logger.info(f"Average speed: {results['average_speed_fps']:.1f} files/second")
        
        return results
    
    def cancel_operation(self) -> None:
        """Cancel the current operation."""
        self.is_cancelled = True
        self.logger.info("Conversion cancelled by user")


class WEBPConverterTab:
    """WEBP to JPG Converter tab for File Commander Ubuntu."""
    
    def __init__(self, parent, main_app):
        self.parent = parent
        self.main_app = main_app
        self.core = WEBPConverterCore()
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
        
        # Source directory selection
        self.source_frame = ttk.LabelFrame(self.main_frame, text="Source Directory", padding="5")
        self.source_var = tk.StringVar()
        self.source_entry = ttk.Entry(self.source_frame, textvariable=self.source_var, width=60)
        self.source_browse_btn = ttk.Button(self.source_frame, text="Browse", command=self.browse_source)
        
        # Destination directory selection
        self.dest_frame = ttk.LabelFrame(self.main_frame, text="Destination Directory", padding="5")
        self.dest_var = tk.StringVar()
        self.dest_entry = ttk.Entry(self.dest_frame, textvariable=self.dest_var, width=60)
        self.dest_browse_btn = ttk.Button(self.dest_frame, text="Browse", command=self.browse_destination)
        
        # Settings frame
        self.settings_frame = ttk.LabelFrame(self.main_frame, text="Settings", padding="5")
        
        # Quality setting
        self.quality_frame = ttk.Frame(self.settings_frame)
        ttk.Label(self.quality_frame, text="JPEG Quality:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        
        self.quality_var = tk.IntVar(value=95)
        self.quality_scale = ttk.Scale(
            self.quality_frame, 
            from_=1, 
            to=100, 
            variable=self.quality_var, 
            orient=tk.HORIZONTAL,
            length=200
        )
        self.quality_value_label = ttk.Label(self.quality_frame, text="95")
        
        self.quality_scale.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(0, 10))
        self.quality_value_label.grid(row=0, column=2, sticky=tk.W)
        
        # Update quality label when scale changes
        self.quality_scale.configure(command=self.update_quality_label)
        
        # Recursive option
        self.recursive_var = tk.BooleanVar(value=True)
        self.recursive_check = ttk.Checkbutton(
            self.settings_frame, 
            text="Process subdirectories recursively", 
            variable=self.recursive_var,
            command=self.on_recursive_changed
        )
        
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
        self.speed_var = tk.StringVar(value="0.0 files/s")
        ttk.Label(self.progress_info_frame, textvariable=self.speed_var, font=('Arial', 9)).grid(row=0, column=2, sticky=tk.W, padx=(5, 0))
        
        # Control buttons
        self.control_frame = ttk.Frame(self.progress_frame)
        self.start_btn = ttk.Button(self.control_frame, text="Start Conversion", command=self.start_conversion)
        self.cancel_btn = ttk.Button(self.control_frame, text="Cancel", command=self.cancel_conversion, state='disabled')
        
        self.start_btn.grid(row=0, column=0, padx=(0, 5))
        self.cancel_btn.grid(row=0, column=1, padx=(5, 0))
    
    def setup_layout(self):
        """Setup widget layout."""
        # Configure grid weights
        self.frame.columnconfigure(0, weight=1)
        self.frame.rowconfigure(0, weight=1)
        self.main_frame.columnconfigure(0, weight=1)
        self.main_frame.rowconfigure(3, weight=1)
        
        # Pack main components
        self.main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Source directory
        self.source_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        self.source_frame.columnconfigure(0, weight=1)
        
        self.source_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))
        self.source_browse_btn.grid(row=0, column=1, padx=(5, 0))
        
        # Destination directory
        self.dest_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        self.dest_frame.columnconfigure(0, weight=1)
        
        self.dest_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))
        self.dest_browse_btn.grid(row=0, column=1, padx=(5, 0))
        
        # Settings
        self.settings_frame.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        self.settings_frame.columnconfigure(0, weight=1)
        
        self.quality_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        self.quality_frame.columnconfigure(1, weight=1)
        
        self.recursive_check.grid(row=1, column=0, sticky=tk.W)
        
        # Progress
        self.progress_frame.grid(row=3, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.progress_frame.columnconfigure(0, weight=1)
        self.progress_frame.rowconfigure(1, weight=1)
        
        self.progress_label.grid(row=0, column=0, sticky=tk.W)
        self.progress_bar.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(5, 0))
        self.progress_info_frame.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=(5, 0))
        self.control_frame.grid(row=3, column=0, pady=(10, 0))
    
    def browse_source(self):
        """Browse for source directory."""
        directory = filedialog.askdirectory(title="Select Source Directory")
        if directory:
            self.source_var.set(directory)
            self.main_app.update_status(f"Source directory selected: {directory}")
    
    def browse_destination(self):
        """Browse for destination directory."""
        directory = filedialog.askdirectory(title="Select Destination Directory")
        if directory:
            self.dest_var.set(directory)
            self.main_app.update_status(f"Destination directory selected: {directory}")
    
    def update_quality_label(self, value):
        """Update quality label when scale changes."""
        quality = int(float(value))
        self.quality_value_label.config(text=str(quality))
        self.core.quality = quality
    
    def on_recursive_changed(self):
        """Handle recursive option change."""
        self.core.recursive = self.recursive_var.get()
    
    def update_progress(self, percentage: int, status: str):
        """Update progress bar and status."""
        def update():
            self.progress_bar['value'] = percentage
            self.progress_var.set(status)
        
        self.frame.after(0, update)
    
    def update_status(self, status: str):
        """Update status text."""
        def update():
            self.progress_var.set(status)
        
        self.frame.after(0, update)
    
    def start_conversion(self):
        """Start the conversion process."""
        if self.is_operation_running:
            return
        
        # Validate inputs
        if not self.source_var.get():
            messagebox.showerror("Error", "Please select a source directory")
            return
        
        if not self.dest_var.get():
            messagebox.showerror("Error", "Please select a destination directory")
            return
        
        # Update UI
        self.start_btn.config(state='disabled')
        self.cancel_btn.config(state='normal')
        self.is_operation_running = True
        
        # Start conversion in thread
        self.operation_thread = threading.Thread(target=self.run_conversion)
        self.operation_thread.daemon = True
        self.operation_thread.start()
    
    def run_conversion(self):
        """Run the conversion process in a separate thread."""
        try:
            results = self.core.convert_files(self.source_var.get(), self.dest_var.get())
            
            # Show completion message
            if results['success']:
                message = f"Conversion completed successfully!\n\n"
                message += f"Converted: {results['converted_files']} files\n"
                if results['failed_files'] > 0:
                    message += f"Failed: {results['failed_files']} files\n"
                message += f"Duration: {results['duration']:.2f} seconds\n"
                if results['average_speed_fps'] > 0:
                    message += f"Speed: {results['average_speed_fps']:.1f} files/second"
                
                self.frame.after(0, lambda: messagebox.showinfo("Success", message))
            else:
                error_msg = "Conversion failed:\n" + "\n".join(results['errors'])
                self.frame.after(0, lambda: messagebox.showerror("Error", error_msg))
                
        except Exception as e:
            self.frame.after(0, lambda: messagebox.showerror("Error", f"Conversion failed: {e}"))
        
        finally:
            # Reset UI
            self.frame.after(0, self.conversion_completed)
    
    def conversion_completed(self):
        """Called when conversion is completed."""
        self.start_btn.config(state='normal')
        self.cancel_btn.config(state='disabled')
        self.is_operation_running = False
        self.progress_bar['value'] = 0
        self.progress_var.set("Ready")
        self.file_count_var.set("0 / 0")
        self.speed_var.set("0.0 files/s")
        self.main_app.operation_completed()
    
    def cancel_conversion(self):
        """Cancel the current conversion."""
        if self.is_operation_running:
            self.core.cancel_operation()
            self.main_app.update_status("Cancelling conversion...")
    
    def start_operation(self):
        """Start operation (placeholder for main app integration)."""
        self.start_conversion()
    
    def cancel_operation(self):
        """Cancel current operation."""
        self.cancel_conversion()
    
    def refresh(self):
        """Refresh the tab."""
        self.progress_var.set("Ready")
        self.progress_bar['value'] = 0
    
    def reset(self):
        """Reset tab to default state."""
        self.source_var.set("")
        self.dest_var.set("")
        self.quality_var.set(95)
        self.core.quality = 95
        self.recursive_var.set(True)
        self.core.recursive = True
        self.progress_var.set("Ready")
        self.progress_bar['value'] = 0
        self.file_count_var.set("0 / 0")
        self.speed_var.set("0.0 files/s")
    
    def load_config(self, config: dict):
        """Load configuration for this tab."""
        if 'source_directory' in config:
            self.source_var.set(config['source_directory'])
        if 'destination_directory' in config:
            self.dest_var.set(config['destination_directory'])
        if 'quality' in config:
            self.quality_var.set(config['quality'])
            self.core.quality = config['quality']
            self.update_quality_label(config['quality'])
        if 'recursive' in config:
            self.recursive_var.set(config['recursive'])
            self.core.recursive = config['recursive']
    
    def get_config(self) -> dict:
        """Get current configuration for this tab."""
        return {
            'source_directory': self.source_var.get(),
            'destination_directory': self.dest_var.get(),
            'quality': self.quality_var.get(),
            'recursive': self.recursive_var.get()
        }
