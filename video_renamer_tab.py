#!/usr/bin/env python3
"""
Video Renamer Tab for File Commander
Adapted from the original Video Filename Cleaner application.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import os
import re
import threading
from pathlib import Path
from typing import List, Tuple, Optional


class VideoRenamerCore:
    """Core video renaming logic"""
    
    def __init__(self):
        self.video_extensions = {'.mkv', '.mp4', '.avi', '.mov', '.flv', '.wmv', '.jpg', '.jpeg', '.png'}
        
    def get_video_files(self, directory: str) -> List[Path]:
        """Get list of video files in directory."""
        files = []
        
        try:
            for file_path in Path(directory).iterdir():
                if file_path.is_file() and file_path.suffix.lower() in self.video_extensions:
                    files.append(file_path)
        except Exception as e:
            raise Exception(f"Error reading directory: {e}")
        
        return files
    
    def clean_filename(self, filename: str, prefix_to_remove: str, suffix_to_remove: str, 
                      information_to_retain: str, remove_periods: bool = True, 
                      title_case: bool = True, remove_technical_codes: bool = True,
                      remove_underscores: bool = True) -> str:
        """
        Clean up a filename based on the specified settings.
        """
        # Get the base name without extension
        path = Path(filename)
        name = path.stem
        extension = path.suffix
        
        # Start with the original name
        cleaned_name = name
        
        # Special handling for adult content filenames with pattern: studio.date.performer.name
        # Example: "breedme.23.06.27.amber.moore.mp4" -> "Breedme - Amber Moore"
        if '.' in cleaned_name and not information_to_retain.strip():
            # Check if this matches the pattern: word.date.date.date.word.word
            parts = cleaned_name.split('.')
            if len(parts) >= 4:
                studio_name = parts[0]
                
                # Look for consecutive parts that form a date pattern (YY.MM.DD or YYYY.MM.DD)
                date_index = -1
                for i in range(1, len(parts) - 2):  # Need at least 3 parts for date
                    # Check if current part and next two parts form a date
                    if (re.match(r'^\d{2,4}$', parts[i]) and 
                        re.match(r'^\d{2}$', parts[i+1]) and 
                        re.match(r'^\d{2}$', parts[i+2])):
                        date_index = i
                        break
                
                # If we found a date and have parts after it, this is likely performer name
                if date_index != -1 and date_index + 3 < len(parts):
                    performer_parts = parts[date_index + 3:]  # Skip the 3 date parts
                    performer_name = ' '.join(performer_parts)
                    
                    # Format as "Studio - Performer Name"
                    cleaned_name = f"{studio_name} - {performer_name}"
                    
                    # Apply title case
                    if title_case:
                        cleaned_name = self.title_case_text(cleaned_name)
                    
                    return f"{cleaned_name}{extension}"
        
        # Remove specified prefix (case insensitive)
        if prefix_to_remove.strip():
            # Remove the prefix if it exists
            if cleaned_name.lower().startswith(prefix_to_remove.lower()):
                cleaned_name = cleaned_name[len(prefix_to_remove):]
            
            # Also try with " - " separator
            prefix_with_sep = f"{prefix_to_remove} - "
            if cleaned_name.lower().startswith(prefix_with_sep.lower()):
                cleaned_name = cleaned_name[len(prefix_with_sep):]
            
            # Also try with "_" separator
            prefix_with_underscore = f"{prefix_to_remove}_"
            if cleaned_name.lower().startswith(prefix_with_underscore.lower()):
                cleaned_name = cleaned_name[len(prefix_with_underscore):]
        
        # Remove specified suffix (case insensitive) - do this early before other processing
        if suffix_to_remove.strip():
            # Remove the suffix if it exists
            if cleaned_name.lower().endswith(suffix_to_remove.lower()):
                cleaned_name = cleaned_name[:-len(suffix_to_remove)]
            
            # Also try with " - " separator
            suffix_with_sep = f" - {suffix_to_remove}"
            if cleaned_name.lower().endswith(suffix_with_sep.lower()):
                cleaned_name = cleaned_name[:-len(suffix_with_sep)]
            
            # Also try with "_" separator
            suffix_with_underscore = f"_{suffix_to_remove}"
            if cleaned_name.lower().endswith(suffix_with_underscore.lower()):
                cleaned_name = cleaned_name[:-len(suffix_with_underscore)]
        
        # Ensure the retained information is at the beginning
        if information_to_retain.strip():
            if not cleaned_name.startswith(information_to_retain):
                # Remove any existing instance of the retained information
                cleaned_name = re.sub(rf'^{re.escape(information_to_retain)}\s*[-_]\s*', '', cleaned_name, flags=re.IGNORECASE)
                cleaned_name = f"{information_to_retain} - {cleaned_name}"
        
        # Remove technical codes if enabled
        if remove_technical_codes:
            # Remove common technical patterns
            patterns_to_remove = [
                r'\d{4}p',   # Resolution codes
                r'\d{4}K',   # Bitrate codes
                r'xxx\d{3}p', # xxx1080p, xxx720p
                r'MP4-[A-Z0-9]+', # Release group codes
                r'-[A-Z0-9]+$', # Release groups at end
                r'\(\d+\)', # Duplicate numbers
                r'\bINTERNAL\b',
                r'\bREPACK\b',
                r'\bPROPER\b',
                r'\bUNRATED\b',
                r'\bEXTENDED\b',
                r'\bDIRECTORS\b',
                r'\bCUT\b',
                r'\bDC\b',
                r'\bUNCUT\b',
                r'\bFINAL\b',
                r'\bCOMPLETE\b',
                r'\bFULL\b',
                r'\bPART\d+\b',
                r'\bEP\d+\b',
                r'\bSEASON\d+\b',
                r'\bS\d+E\d+\b',
                r'\b\d+x\d+\b',
                r'\b[A-Z]{2,}\d+\b',
                r'\b\d+GB\b',
                r'\b\d+MB\b',
                r'\bHD\b',
                r'\bSD\b',
                r'\bDVD\b',
                r'\bBLURAY\b',
                r'\bBRRIP\b',
                r'\bWEBRIP\b',
                r'\bHDTV\b',
                r'\bPDTV\b',
                r'\bCAM\b',
                r'\bTS\b',
                r'\bTC\b',
                r'\bSCR\b',
                r'\bR5\b',
                r'\bR6\b'
            ]
            
            for pattern in patterns_to_remove:
                cleaned_name = re.sub(pattern, '', cleaned_name, flags=re.IGNORECASE)
        
        # Remove periods if enabled
        if remove_periods:
            cleaned_name = cleaned_name.replace('.', ' ')
        
        # Remove underscores if enabled
        if remove_underscores:
            cleaned_name = cleaned_name.replace('_', ' ')
        
        # Clean up multiple spaces
        cleaned_name = re.sub(r'\s+', ' ', cleaned_name).strip()
        
        # Apply title case if enabled
        if title_case:
            cleaned_name = self.title_case_text(cleaned_name)
        
        # Clean up common separators
        cleaned_name = re.sub(r'\s*-\s*', ' - ', cleaned_name)
        cleaned_name = re.sub(r'\s*_\s*', ' - ', cleaned_name)
        
        # Remove leading/trailing separators
        cleaned_name = re.sub(r'^[-_\s]+|[-_\s]+$', '', cleaned_name)
        
        # Return the cleaned filename with extension
        return f"{cleaned_name}{extension}"
    
    def title_case_text(self, text):
        """Apply title case to text."""
        lowercase_words = {
            'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 
            'of', 'with', 'by', 'the', 's', 'is', 'are', 'was', 'were',
            'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did',
            'will', 'would', 'could', 'should', 'may', 'might', 'can'
        }
        
        words = text.split()
        result = []
        
        for i, word in enumerate(words):
            clean_word = word.strip()
            if not clean_word:
                continue
                
            if i == 0:
                result.append(clean_word.capitalize())
            elif clean_word.lower() in lowercase_words:
                result.append(clean_word.lower())
            elif clean_word.upper() in ['POV', 'HD', 'XXX', '4K', 'MP4', 'MKV']:
                result.append(clean_word.upper())
            else:
                result.append(clean_word.capitalize())
        
        return ' '.join(result)
    
    def get_unique_filename(self, base_path, filename):
        """Get a unique filename by appending -01, -02, etc. if needed."""
        path = Path(base_path)
        name = Path(filename)
        stem = name.stem
        extension = name.suffix
        
        # Check if the original filename is available
        original_path = path / filename
        if not original_path.exists():
            return filename
        
        # Try -01, -02, etc. until we find an available filename
        counter = 1
        while True:
            new_filename = f"{stem}-{counter:02d}{extension}"
            new_path = path / new_filename
            if not new_path.exists():
                return new_filename
            counter += 1
            
            # Safety check to prevent infinite loop
            if counter > 999:
                return f"{stem}-{counter}{extension}"


class PreviewWindow:
    """Preview window for video renaming changes"""
    
    def __init__(self, parent, files_to_change: List[Tuple]):
        self.parent = parent
        self.files_to_change = files_to_change
        self.checkboxes = []
        
        # Create window
        self.window = tk.Toplevel(parent.parent)
        self.window.title("Preview Changes - Select Files to Rename")
        self.window.geometry("800x600")
        self.window.resizable(True, True)
        
        # Center window
        self.center_window()
        
        # Create GUI
        self.create_widgets()
        
        # Make window modal
        self.window.transient(parent.parent)
        self.window.grab_set()
    
    def center_window(self):
        """Center the window on the screen."""
        self.window.update_idletasks()
        width = self.window.winfo_width()
        height = self.window.winfo_height()
        x = (self.window.winfo_screenwidth() // 2) - (width // 2)
        y = (self.window.winfo_screenheight() // 2) - (height // 2)
        self.window.geometry(f'{width}x{height}+{x}+{y}')
    
    def create_widgets(self):
        """Create all GUI widgets for preview window."""
        # Main frame
        main_frame = ttk.Frame(self.window, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.window.columnconfigure(0, weight=1)
        self.window.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(3, weight=1)
        
        # Title
        title_label = ttk.Label(main_frame, text="Preview Changes - Select Files to Rename", 
                               font=("Arial", 14, "bold"))
        title_label.grid(row=0, column=0, pady=(0, 10))
        
        # Info label
        info_label = ttk.Label(main_frame, 
                              text=f"Found {len(self.files_to_change)} files that can be renamed. "
                                   f"Select which files you want to rename and click 'Apply Selected Changes'.")
        info_label.grid(row=1, column=0, pady=(0, 10))
        
        # Select all/none buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=2, column=0, pady=(0, 10))
        
        ttk.Button(button_frame, text="Select All", command=self.select_all).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Select None", command=self.select_none).pack(side=tk.LEFT, padx=5)
        
        # Create scrollable frame for file list
        canvas = tk.Canvas(main_frame)
        scrollbar = ttk.Scrollbar(main_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.grid(row=3, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=3, column=1, sticky=(tk.N, tk.S))
        
        # Create checkboxes for each file
        self.create_file_checkboxes(scrollable_frame)
        
        # Action buttons
        action_frame = ttk.Frame(main_frame)
        action_frame.grid(row=4, column=0, pady=(10, 0))
        
        ttk.Button(action_frame, text="Apply Selected Changes", 
                  command=self.apply_selected).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="Cancel", 
                  command=self.window.destroy).pack(side=tk.LEFT, padx=5)
    
    def create_file_checkboxes(self, parent_frame):
        """Create checkboxes for each file that can be changed."""
        for i, (file_path, original_name, cleaned_name) in enumerate(self.files_to_change):
            # Create frame for each file
            file_frame = ttk.Frame(parent_frame)
            file_frame.grid(row=i, column=0, sticky=(tk.W, tk.E), pady=2, padx=5)
            file_frame.columnconfigure(1, weight=1)
            
            # Checkbox (selected by default)
            var = tk.BooleanVar(value=True)
            self.checkboxes.append(var)
            checkbox = ttk.Checkbutton(file_frame, variable=var)
            checkbox.grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
            
            # Original filename
            original_label = ttk.Label(file_frame, text=original_name, 
                                     font=("Arial", 9), foreground="gray")
            original_label.grid(row=0, column=1, sticky=tk.W)
            
            # Arrow
            arrow_label = ttk.Label(file_frame, text="→", font=("Arial", 10, "bold"))
            arrow_label.grid(row=1, column=0, sticky=tk.W, padx=(20, 10))
            
            # New filename
            new_label = ttk.Label(file_frame, text=cleaned_name, 
                                font=("Arial", 9, "bold"), foreground="blue")
            new_label.grid(row=1, column=1, sticky=tk.W)
    
    def select_all(self):
        """Select all files."""
        for var in self.checkboxes:
            var.set(True)
    
    def select_none(self):
        """Deselect all files."""
        for var in self.checkboxes:
            var.set(False)
    
    def apply_selected(self):
        """Apply changes to selected files."""
        selected_files = []
        for i, var in enumerate(self.checkboxes):
            if var.get():
                selected_files.append(self.files_to_change[i])
        
        if not selected_files:
            messagebox.showwarning("No Selection", "Please select at least one file to rename.")
            return
        
        # Close preview window
        self.window.destroy()
        
        # Apply changes to selected files
        self.parent.apply_selected_changes(selected_files)


class VideoRenamerTab:
    """Video Renamer tab for File Commander."""
    
    def __init__(self, parent, main_app):
        self.parent = parent
        self.main_app = main_app
        self.video_renamer = VideoRenamerCore()
        self.directory_path = ""
        
        # Create tab frame
        self.frame = ttk.Frame(parent)
        self.create_widgets()
        self.setup_layout()
    
    def create_widgets(self):
        """Create all GUI widgets for this tab."""
        # Main frame
        self.main_frame = ttk.Frame(self.frame, padding="10")
        
        # Directory selection frame
        self.directory_frame = ttk.LabelFrame(self.main_frame, text="Directory Selection", padding="10")
        
        # Directory selection
        self.directory_label = ttk.Label(self.directory_frame, text="Directory:")
        self.directory_var = tk.StringVar()
        self.directory_entry = ttk.Entry(self.directory_frame, textvariable=self.directory_var, width=50)
        self.directory_button = ttk.Button(self.directory_frame, text="Browse", command=self.browse_directory)
        
        # Settings frame
        self.settings_frame = ttk.LabelFrame(self.main_frame, text="Cleaning Settings", padding="10")
        
        # Prefix to remove
        self.prefix_label = ttk.Label(self.settings_frame, text="Prefix to Remove:")
        self.prefix_var = tk.StringVar()
        self.prefix_entry = ttk.Entry(self.settings_frame, textvariable=self.prefix_var, width=30)
        self.prefix_hint = ttk.Label(self.settings_frame, text="(e.g., 'www.site.com')")
        
        # Suffix to remove
        self.suffix_label = ttk.Label(self.settings_frame, text="Suffix to Remove:")
        self.suffix_var = tk.StringVar()
        self.suffix_entry = ttk.Entry(self.settings_frame, textvariable=self.suffix_var, width=30)
        self.suffix_hint = ttk.Label(self.settings_frame, text="(e.g., 'sample')")
        
        # Information to retain
        self.retain_label = ttk.Label(self.settings_frame, text="Information to Retain at Start:")
        self.retain_var = tk.StringVar()
        self.retain_entry = ttk.Entry(self.settings_frame, textvariable=self.retain_var, width=30)
        self.retain_hint = ttk.Label(self.settings_frame, text="(e.g., 'Movie Title')")
        
        # Options frame
        self.options_frame = ttk.LabelFrame(self.settings_frame, text="Options", padding="10")
        
        # Boolean options
        self.remove_periods_var = tk.BooleanVar(value=True)
        self.title_case_var = tk.BooleanVar(value=True)
        self.remove_technical_codes_var = tk.BooleanVar(value=True)
        self.remove_underscores_var = tk.BooleanVar(value=True)
        
        self.remove_periods_check = ttk.Checkbutton(self.options_frame, text="Remove periods", 
                                                   variable=self.remove_periods_var)
        self.title_case_check = ttk.Checkbutton(self.options_frame, text="Convert to title case", 
                                               variable=self.title_case_var)
        self.remove_technical_codes_check = ttk.Checkbutton(self.options_frame, text="Remove technical codes", 
                                                           variable=self.remove_technical_codes_var)
        self.remove_underscores_check = ttk.Checkbutton(self.options_frame, text="Remove underscores", 
                                                       variable=self.remove_underscores_var)
        
        # Control buttons
        self.control_frame = ttk.Frame(self.main_frame)
        self.preview_button = ttk.Button(self.control_frame, text="Preview Changes", command=self.preview_changes)
        self.apply_button = ttk.Button(self.control_frame, text="Apply Changes", command=self.apply_changes, state='disabled')
        
        # Progress bar
        self.progress = ttk.Progressbar(self.main_frame, mode='indeterminate')
        
        # Log area
        self.log_frame = ttk.LabelFrame(self.main_frame, text="Log", padding="10")
        self.log_text = scrolledtext.ScrolledText(self.log_frame, height=10, width=80)
        self.clear_log_button = ttk.Button(self.log_frame, text="Clear Log", command=self.clear_log)
    
    def setup_layout(self):
        """Setup the layout of widgets."""
        # Configure grid weights
        self.frame.columnconfigure(0, weight=1)
        self.frame.rowconfigure(0, weight=1)
        self.main_frame.columnconfigure(0, weight=1)
        self.main_frame.rowconfigure(6, weight=1)
        
        # Directory frame
        self.directory_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        self.directory_frame.columnconfigure(1, weight=1)
        
        self.directory_label.grid(row=0, column=0, sticky=tk.W, pady=5)
        self.directory_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(5, 5), pady=5)
        self.directory_button.grid(row=0, column=2, pady=5)
        
        # Settings frame
        self.settings_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        self.settings_frame.columnconfigure(1, weight=1)
        
        # Settings fields
        self.prefix_label.grid(row=0, column=0, sticky=tk.W, pady=5)
        self.prefix_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(5, 5), pady=5)
        self.prefix_hint.grid(row=0, column=2, sticky=tk.W, pady=5)
        
        self.suffix_label.grid(row=1, column=0, sticky=tk.W, pady=5)
        self.suffix_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), padx=(5, 5), pady=5)
        self.suffix_hint.grid(row=1, column=2, sticky=tk.W, pady=5)
        
        self.retain_label.grid(row=2, column=0, sticky=tk.W, pady=5)
        self.retain_entry.grid(row=2, column=1, sticky=(tk.W, tk.E), padx=(5, 5), pady=5)
        self.retain_hint.grid(row=2, column=2, sticky=tk.W, pady=5)
        
        # Options frame
        self.options_frame.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(10, 0))
        
        self.remove_periods_check.grid(row=0, column=0, sticky=tk.W, padx=(0, 20), pady=2)
        self.title_case_check.grid(row=0, column=1, sticky=tk.W, padx=(0, 20), pady=2)
        self.remove_technical_codes_check.grid(row=1, column=0, sticky=tk.W, padx=(0, 20), pady=2)
        self.remove_underscores_check.grid(row=1, column=1, sticky=tk.W, padx=(0, 20), pady=2)
        
        # Control frame
        self.control_frame.grid(row=2, column=0, pady=10)
        
        self.preview_button.pack(side=tk.LEFT, padx=(0, 10))
        self.apply_button.pack(side=tk.LEFT)
        
        # Progress bar
        self.progress.grid(row=3, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Log frame
        self.log_frame.grid(row=4, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        self.log_frame.columnconfigure(0, weight=1)
        self.log_frame.rowconfigure(0, weight=1)
        
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 5))
        self.clear_log_button.grid(row=1, column=0, sticky=tk.W)
        
        # Pack main frame
        self.main_frame.pack(fill=tk.BOTH, expand=True)
    
    def browse_directory(self):
        """Open directory browser dialog."""
        directory = filedialog.askdirectory(
            title="Select Directory Containing Video Files",
            initialdir=self.directory_var.get() if self.directory_var.get() else "C:\\"
        )
        if directory:
            self.directory_var.set(directory)
            self.directory_path = directory
            self.log(f"Selected directory: {directory}")
    
    def log(self, message):
        """Add message to log area."""
        self.log_text.insert(tk.END, f"{message}\n")
        self.log_text.see(tk.END)
        self.main_app.root.update_idletasks()
    
    def clear_log(self):
        """Clear the log area."""
        self.log_text.delete(1.0, tk.END)
    
    def preview_changes(self):
        """Preview filename changes without applying them."""
        if not self.directory_var.get():
            messagebox.showerror("Error", "Please select a directory first.")
            return
        
        # Run in separate thread to prevent GUI freezing
        thread = threading.Thread(target=self.preview_changes_thread)
        thread.daemon = True
        thread.start()
    
    def preview_changes_thread(self):
        """Preview changes in a separate thread."""
        self.progress.start()
        
        try:
            self.clear_log()
            self.log("Analyzing Files for Changes")
            self.log("=" * 50)
            
            # Get video files
            files = self.video_renamer.get_video_files(self.directory_var.get())
            
            if not files:
                self.log("No video files found in the selected directory.")
                return
            
            self.log(f"Found {len(files)} video files")
            self.log("")
            
            # Get settings
            prefix_to_remove = self.prefix_var.get()
            suffix_to_remove = self.suffix_var.get()
            information_to_retain = self.retain_var.get()
            
            # Find files that will be changed
            changed_files = []
            
            # First pass: identify which files will be changed
            for file_path in files:
                original_name = file_path.name
                cleaned_name = self.video_renamer.clean_filename(
                    original_name, 
                    prefix_to_remove, 
                    suffix_to_remove, 
                    information_to_retain,
                    self.remove_periods_var.get(),
                    self.title_case_var.get(),
                    self.remove_technical_codes_var.get(),
                    self.remove_underscores_var.get()
                )
                
                if original_name != cleaned_name:
                    changed_files.append((file_path, original_name, cleaned_name))
            
            if not changed_files:
                self.log("No files need to be renamed with the current settings.")
                return
            
            # Open preview window
            self.main_app.root.after(0, lambda: PreviewWindow(self, changed_files))
            
        except Exception as e:
            self.log(f"Error: {e}")
            self.main_app.root.after(0, lambda: messagebox.showerror("Error", f"An error occurred: {e}"))
        finally:
            self.progress.stop()
    
    def apply_selected_changes(self, selected_files):
        """Apply changes to selected files from preview window."""
        if not selected_files:
            return
        
        # Run in separate thread to prevent GUI freezing
        thread = threading.Thread(target=self.apply_selected_changes_thread, args=(selected_files,))
        thread.daemon = True
        thread.start()
    
    def apply_selected_changes_thread(self, selected_files):
        """Apply changes to selected files in a separate thread."""
        self.progress.start()
        
        try:
            self.clear_log()
            self.log("Applying Selected Changes")
            self.log("=" * 50)
            
            self.log(f"Processing {len(selected_files)} selected files")
            self.log("")
            
            processed_count = 0
            skipped_count = 0
            
            for i, (file_path, original_name, cleaned_name) in enumerate(selected_files, 1):
                self.log(f"[{i}/{len(selected_files)}] {original_name}")
                self.log(f"  → {cleaned_name}")
                
                # Get unique filename to avoid duplicates
                unique_filename = self.video_renamer.get_unique_filename(file_path.parent, cleaned_name)
                if unique_filename != cleaned_name:
                    self.log(f"  → Using unique name: {unique_filename}")
                
                new_path = file_path.parent / unique_filename
                if new_path.exists() and new_path != file_path:
                    self.log("  ⚠ Target file already exists, skipping")
                    skipped_count += 1
                else:
                    try:
                        file_path.rename(new_path)
                        self.log("  ✓ Renamed successfully")
                        processed_count += 1
                    except Exception as e:
                        self.log(f"  ✗ Error renaming: {e}")
                        skipped_count += 1
                self.log("")
            
            self.log("=" * 50)
            self.log("Processing complete!")
            self.log(f"✓ Processed: {processed_count}")
            self.log(f"⚠ Skipped: {skipped_count}")
            
            self.main_app.root.after(0, lambda: messagebox.showinfo("Complete", 
                f"Processing complete!\n\nProcessed: {processed_count}\nSkipped: {skipped_count}"))
            
        except Exception as e:
            self.log(f"Error: {e}")
            self.main_app.root.after(0, lambda: messagebox.showerror("Error", f"An error occurred: {e}"))
        finally:
            self.progress.stop()
    
    def apply_changes(self):
        """Apply filename changes to all files."""
        if not self.directory_var.get():
            messagebox.showerror("Error", "Please select a directory first.")
            return
        
        # Confirm with user
        result = messagebox.askyesno(
            "Confirm Changes", 
            "Are you sure you want to rename all files? This action cannot be undone.\n\n"
            "Consider running Preview first to see what changes will be made."
        )
        if not result:
            return
        
        # Run in separate thread to prevent GUI freezing
        thread = threading.Thread(target=self.apply_changes_thread)
        thread.daemon = True
        thread.start()
    
    def apply_changes_thread(self):
        """Apply changes in a separate thread."""
        self.progress.start()
        
        try:
            self.clear_log()
            self.log("Applying Changes")
            self.log("=" * 50)
            
            # Get video files
            files = self.video_renamer.get_video_files(self.directory_var.get())
            
            if not files:
                self.log("No video files found in the selected directory.")
                return
            
            self.log(f"Found {len(files)} video files")
            self.log("")
            
            # Get settings
            prefix_to_remove = self.prefix_var.get()
            suffix_to_remove = self.suffix_var.get()
            information_to_retain = self.retain_var.get()
            
            processed_count = 0
            skipped_count = 0
            
            for i, file_path in enumerate(files, 1):
                original_name = file_path.name
                cleaned_name = self.video_renamer.clean_filename(
                    original_name, 
                    prefix_to_remove, 
                    suffix_to_remove, 
                    information_to_retain,
                    self.remove_periods_var.get(),
                    self.title_case_var.get(),
                    self.remove_technical_codes_var.get(),
                    self.remove_underscores_var.get()
                )
                
                if original_name != cleaned_name:
                    self.log(f"[{i}/{len(files)}] {original_name}")
                    self.log(f"  → {cleaned_name}")
                    
                    # Get unique filename to avoid duplicates
                    unique_filename = self.video_renamer.get_unique_filename(file_path.parent, cleaned_name)
                    if unique_filename != cleaned_name:
                        self.log(f"  → Using unique name: {unique_filename}")
                    
                    new_path = file_path.parent / unique_filename
                    if new_path.exists() and new_path != file_path:
                        self.log("  ⚠ Target file already exists, skipping")
                        skipped_count += 1
                    else:
                        try:
                            file_path.rename(new_path)
                            self.log("  ✓ Renamed successfully")
                            processed_count += 1
                        except Exception as e:
                            self.log(f"  ✗ Error renaming: {e}")
                            skipped_count += 1
                    self.log("")
            
            self.log("=" * 50)
            self.log("Processing complete!")
            self.log(f"✓ Processed: {processed_count}")
            self.log(f"⚠ Skipped: {skipped_count}")
            
            self.main_app.root.after(0, lambda: messagebox.showinfo("Complete", 
                f"Processing complete!\n\nProcessed: {processed_count}\nSkipped: {skipped_count}"))
            
        except Exception as e:
            self.log(f"Error: {e}")
            self.main_app.root.after(0, lambda: messagebox.showerror("Error", f"An error occurred: {e}"))
        finally:
            self.progress.stop()
