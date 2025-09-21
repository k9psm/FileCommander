#!/usr/bin/env python3
"""
WEBP to JPG Converter Tab for File Commander
Adapted from the original WEBP to JPG Converter application.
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
    """Core WEBP to JPEG conversion operations and logic."""
    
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
        logger = logging.getLogger('WEBPConverter')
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
            self._log_and_print(logging.WARNING, f"Permission denied accessing {directory}: {e}")
        except Exception as e:
            self._log_and_print(logging.ERROR, f"Error scanning directory {directory}: {e}")
        
        return webp_files
    
    def convert_webp_to_jpeg(self, webp_path: Path, jpeg_path: Path) -> bool:
        """Convert a single WEBP file to JPEG format."""
        try:
            # Ensure destination directory exists
            jpeg_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Open WEBP image
            with Image.open(webp_path) as img:
                # Convert RGBA to RGB if necessary
                if img.mode == 'RGBA':
                    # Create white background
                    background = Image.new('RGB', img.size, (255, 255, 255))
                    background.paste(img, mask=img.split()[-1])  # Use alpha channel as mask
                    img = background
                elif img.mode not in ('RGB', 'L'):
                    # Convert other modes to RGB
                    img = img.convert('RGB')
                
                # Save as JPEG with specified quality
                img.save(jpeg_path, 'JPEG', quality=self.quality, optimize=True)
                
                self._log_and_print(logging.DEBUG, f"Converted: {webp_path.name} -> {jpeg_path.name}")
                return True
                
        except Exception as e:
            self._log_and_print(logging.ERROR, f"Failed to convert {webp_path.name}: {e}")
            return False
    
    def convert_files(self, dry_run: bool = False) -> Dict[str, Any]:
        """Convert all WEBP files in source directory to destination directory."""
        if not self.source_dir or not self.destination_dir:
            raise ValueError("Source and destination directories must be set")
        
        if not self.source_dir.exists():
            raise FileNotFoundError(f"Source directory does not exist: {self.source_dir}")
        
        # Create destination directory if it doesn't exist
        if not dry_run:
            self.destination_dir.mkdir(parents=True, exist_ok=True)
        
        # Reset statistics
        self.total_files = 0
        self.converted_files = 0
        self.failed_files = 0
        self.start_time = time.time()
        self.is_cancelled = False
        
        # Scan for WEBP files
        self._log_and_print(logging.INFO, f"Scanning for WEBP files in: {self.source_dir}")
        webp_files = self.scan_webp_files(self.source_dir)
        self.total_files = len(webp_files)
        
        if self.total_files == 0:
            self._log_and_print(logging.WARNING, "No WEBP files found in source directory")
            return {
                'total_files': 0,
                'converted_files': 0,
                'failed_files': 0,
                'processing_time': 0,
                'success_rate': 0.0
            }
        
        self._log_and_print(logging.INFO, f"Found {self.total_files} WEBP files to convert")
        
        if dry_run:
            self._log_and_print(logging.INFO, "DRY RUN MODE - No files will be converted")
            for webp_file in webp_files:
                jpeg_file = self.destination_dir / (webp_file.stem + '.jpg')
                self._log_and_print(logging.INFO, f"Would convert: {webp_file.name} -> {jpeg_file.name}")
            return {
                'total_files': self.total_files,
                'converted_files': 0,
                'failed_files': 0,
                'processing_time': 0,
                'success_rate': 0.0
            }
        
        # Convert files
        self._log_and_print(logging.INFO, f"Starting conversion with quality: {self.quality}")
        
        for i, webp_file in enumerate(webp_files):
            if self.is_cancelled:
                self._log_and_print(logging.INFO, "Conversion cancelled by user")
                break
            
            # Update progress
            status = f"Converting {webp_file.name}..."
            self._update_progress(i, self.total_files, status)
            
            # Calculate relative path for destination
            try:
                relative_path = webp_file.relative_to(self.source_dir)
                jpeg_file = self.destination_dir / relative_path.with_suffix('.jpg')
            except ValueError:
                # If file is not relative to source, use just the filename
                jpeg_file = self.destination_dir / (webp_file.stem + '.jpg')
            
            # Convert file
            success = self.convert_webp_to_jpeg(webp_file, jpeg_file)
            
            with self.lock:
                if success:
                    self.converted_files += 1
                else:
                    self.failed_files += 1
        
        # Final progress update
        processing_time = time.time() - self.start_time if self.start_time else 0
        success_rate = (self.converted_files / self.total_files * 100) if self.total_files > 0 else 0
        
        self._update_progress(self.total_files, self.total_files, 
                            f"Conversion complete: {self.converted_files}/{self.total_files} files")
        
        # Log summary
        self._log_and_print(logging.INFO, f"Conversion completed in {processing_time:.2f} seconds")
        self._log_and_print(logging.INFO, f"Successfully converted: {self.converted_files} files")
        self._log_and_print(logging.INFO, f"Failed conversions: {self.failed_files} files")
        self._log_and_print(logging.INFO, f"Success rate: {success_rate:.1f}%")
        
        return {
            'total_files': self.total_files,
            'converted_files': self.converted_files,
            'failed_files': self.failed_files,
            'processing_time': processing_time,
            'success_rate': success_rate
        }
    
    def cancel_operation(self) -> None:
        """Cancel the current conversion operation."""
        self.is_cancelled = True
        self._log_and_print(logging.INFO, "Cancellation requested...")


class WEBPConverterTab:
    """WEBP to JPG Converter tab for File Commander."""
    
    def __init__(self, parent, main_app):
        self.parent = parent
        self.main_app = main_app
        self.converter = WEBPConverterCore()
        self.source_directory = ""
        self.destination_directory = ""
        self.conversion_thread = None
        self.is_converting = False
        
        # Create tab frame
        self.frame = ttk.Frame(parent)
        self.create_widgets()
        self.setup_layout()
        
        # Setup callbacks
        self.converter.set_progress_callback(self.update_progress)
        self.converter.set_status_callback(self.update_status)
    
    def create_widgets(self):
        """Create all GUI widgets for this tab."""
        # Main frame
        self.main_frame = ttk.Frame(self.frame, padding="10")
        
        # Title
        self.title_label = ttk.Label(self.main_frame, text="WEBP to JPEG Converter", 
                                   font=('Arial', 16, 'bold'))
        
        # Source directory frame
        self.source_frame = ttk.LabelFrame(self.main_frame, text="Source Directory", padding="5")
        self.source_var = tk.StringVar()
        self.source_entry = ttk.Entry(self.source_frame, textvariable=self.source_var, width=60)
        self.source_browse_btn = ttk.Button(self.source_frame, text="Browse...", 
                                          command=self.browse_source)
        
        # Destination directory frame
        self.dest_frame = ttk.LabelFrame(self.main_frame, text="Destination Directory", padding="5")
        self.dest_var = tk.StringVar()
        self.dest_entry = ttk.Entry(self.dest_frame, textvariable=self.dest_var, width=60)
        self.dest_browse_btn = ttk.Button(self.dest_frame, text="Browse...", 
                                        command=self.browse_destination)
        
        # Settings frame
        self.settings_frame = ttk.LabelFrame(self.main_frame, text="Settings", padding="5")
        
        # Quality setting
        self.quality_label = ttk.Label(self.settings_frame, text="JPEG Quality:")
        self.quality_var = tk.IntVar(value=95)
        self.quality_scale = ttk.Scale(self.settings_frame, from_=1, to=100, 
                                     variable=self.quality_var, orient='horizontal')
        self.quality_value_label = ttk.Label(self.settings_frame, text="95")
        self.quality_var.trace('w', self.update_quality_label)
        
        # Recursive checkbox
        self.recursive_var = tk.BooleanVar(value=True)
        self.recursive_check = ttk.Checkbutton(self.settings_frame, text="Process subdirectories", 
                                             variable=self.recursive_var)
        
        # Progress frame
        self.progress_frame = ttk.LabelFrame(self.main_frame, text="Progress", padding="5")
        self.progress_bar = ttk.Progressbar(self.progress_frame, mode='determinate')
        self.progress_label = ttk.Label(self.progress_frame, text="Ready")
        self.files_label = ttk.Label(self.progress_frame, text="Files: 0/0")
        
        # Control buttons
        self.control_frame = ttk.Frame(self.progress_frame)
        self.start_btn = ttk.Button(self.control_frame, text="Start Conversion", 
                                  command=self.start_conversion)
        self.cancel_btn = ttk.Button(self.control_frame, text="Cancel", 
                                   command=self.cancel_conversion, state='disabled')
        
        self.start_btn.grid(row=0, column=0, padx=(0, 10))
        self.cancel_btn.grid(row=0, column=1)
    
    def setup_layout(self):
        """Setup widget layout."""
        # Configure grid weights
        self.frame.columnconfigure(0, weight=1)
        self.frame.rowconfigure(0, weight=1)
        self.main_frame.columnconfigure(0, weight=1)
        self.main_frame.rowconfigure(5, weight=1)
        
        # Pack main components
        self.main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Title
        self.title_label.grid(row=0, column=0, pady=(0, 10))
        
        # Source directory
        self.source_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=5)
        self.source_frame.columnconfigure(0, weight=1)
        self.source_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))
        self.source_browse_btn.grid(row=0, column=1)
        
        # Destination directory
        self.dest_frame.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=5)
        self.dest_frame.columnconfigure(0, weight=1)
        self.dest_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))
        self.dest_browse_btn.grid(row=0, column=1)
        
        # Settings
        self.settings_frame.grid(row=3, column=0, sticky=(tk.W, tk.E), pady=5)
        self.settings_frame.columnconfigure(1, weight=1)
        
        # Quality setting
        self.quality_label.grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        self.quality_scale.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(0, 10))
        self.quality_value_label.grid(row=0, column=2)
        
        # Recursive checkbox
        self.recursive_check.grid(row=1, column=0, columnspan=3, sticky=tk.W, pady=(10, 0))
        
        # Progress
        self.progress_frame.grid(row=4, column=0, sticky=(tk.W, tk.E), pady=5)
        self.progress_frame.columnconfigure(0, weight=1)
        self.progress_bar.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 5))
        self.progress_label.grid(row=1, column=0, sticky=tk.W)
        self.files_label.grid(row=2, column=0, sticky=tk.W)
        self.control_frame.grid(row=3, column=0, pady=(10, 0))
    
    def browse_source(self):
        """Browse for source directory."""
        directory = filedialog.askdirectory(title="Select Source Directory")
        if directory:
            self.source_directory = directory
            self.source_var.set(directory)
            self.main_app.update_status(f"Source directory selected: {directory}")
    
    def browse_destination(self):
        """Browse for destination directory."""
        directory = filedialog.askdirectory(title="Select Destination Directory")
        if directory:
            self.destination_directory = directory
            self.dest_var.set(directory)
            self.main_app.update_status(f"Destination directory selected: {directory}")
    
    def update_quality_label(self, *args):
        """Update quality value label."""
        self.quality_value_label.config(text=str(int(self.quality_var.get())))
    
    def update_progress(self, percentage: int, status: str):
        """Update progress bar and status."""
        def update():
            self.progress_bar['value'] = percentage
            self.progress_label.config(text=status)
            
            # Update files counter
            if hasattr(self.converter, 'converted_files') and hasattr(self.converter, 'total_files'):
                self.files_label.config(text=f"Files: {self.converter.converted_files}/{self.converter.total_files}")
        
        self.frame.after(0, update)
    
    def update_status(self, status: str):
        """Update status text."""
        def update():
            self.progress_label.config(text=status)
        
        self.frame.after(0, update)
    
    def start_conversion(self):
        """Start conversion process."""
        if self.is_converting:
            return
        
        # Validate inputs
        if not self.source_directory:
            messagebox.showerror("Error", "Please select a source directory")
            return
        
        if not self.destination_directory:
            messagebox.showerror("Error", "Please select a destination directory")
            return
        
        source_path = Path(self.source_directory)
        if not source_path.exists():
            messagebox.showerror("Error", "Source directory does not exist")
            return
        
        # Configure converter
        self.converter.source_dir = source_path
        self.converter.destination_dir = Path(self.destination_directory)
        self.converter.quality = int(self.quality_var.get())
        self.converter.recursive = self.recursive_var.get()
        
        # Update UI state
        self.is_converting = True
        self.start_btn.config(state='disabled')
        self.cancel_btn.config(state='normal')
        self.progress_bar['value'] = 0
        
        # Start conversion in separate thread
        self.conversion_thread = threading.Thread(target=self.run_conversion, daemon=True)
        self.conversion_thread.start()
    
    def run_conversion(self):
        """Run conversion in separate thread."""
        try:
            self.main_app.update_status("Starting WEBP to JPEG conversion...")
            
            result = self.converter.convert_files()
            
            # Update UI on main thread
            self.frame.after(0, self.conversion_complete, result)
            
        except Exception as e:
            self.frame.after(0, self.conversion_error, str(e))
    
    def conversion_complete(self, result):
        """Handle conversion completion."""
        self.is_converting = False
        self.start_btn.config(state='normal')
        self.cancel_btn.config(state='disabled')
        
        # Log summary
        self.main_app.update_status("Conversion completed!")
        
        # Show completion message
        message = f"Conversion completed!\n\n"
        message += f"Files converted: {result['converted_files']}/{result['total_files']}\n"
        message += f"Success rate: {result['success_rate']:.1f}%\n"
        message += f"Time: {result['processing_time']:.2f} seconds"
        
        self.frame.after(0, lambda: messagebox.showinfo("Conversion Complete", message))
        self.frame.after(0, self.main_app.operation_completed)
    
    def conversion_error(self, error_message):
        """Handle conversion error."""
        self.is_converting = False
        self.start_btn.config(state='normal')
        self.cancel_btn.config(state='disabled')
        
        self.main_app.update_status(f"Conversion error: {error_message}")
        self.frame.after(0, lambda: messagebox.showerror("Conversion Error", f"An error occurred:\n{error_message}"))
        self.frame.after(0, self.main_app.operation_completed)
    
    def cancel_conversion(self):
        """Cancel conversion process."""
        if self.is_converting:
            self.converter.cancel_operation()
            self.main_app.update_status("Cancelling conversion...")
    
    def start_operation(self):
        """Start operation (called from main app)."""
        self.start_conversion()
    
    def cancel_operation(self):
        """Cancel operation (called from main app)."""
        self.cancel_conversion()
    
    def refresh(self):
        """Refresh the tab."""
        self.progress_label.config(text="Ready")
        self.progress_bar['value'] = 0
    
    def reset(self):
        """Reset tab to default state."""
        self.source_directory = ""
        self.destination_directory = ""
        self.source_var.set("")
        self.dest_var.set("")
        self.quality_var.set(95)
        self.recursive_var.set(True)
        self.progress_label.config(text="Ready")
        self.progress_bar['value'] = 0
        self.files_label.config(text="Files: 0/0")
        
        # Reset converter
        self.converter.quality = 95
        self.converter.recursive = True
    
    def load_config(self, config: dict):
        """Load configuration for this tab."""
        if 'source_directory' in config:
            self.source_directory = config['source_directory']
            self.source_var.set(self.source_directory)
        if 'destination_directory' in config:
            self.destination_directory = config['destination_directory']
            self.dest_var.set(self.destination_directory)
        if 'quality' in config:
            self.quality_var.set(config['quality'])
            self.converter.quality = config['quality']
        if 'recursive' in config:
            self.recursive_var.set(config['recursive'])
            self.converter.recursive = config['recursive']
    
    def get_config(self) -> dict:
        """Get current configuration for this tab."""
        return {
            'source_directory': self.source_directory,
            'destination_directory': self.destination_directory,
            'quality': self.quality_var.get(),
            'recursive': self.recursive_var.get()
        }






