#!/usr/bin/env python3
"""
Filename Matcher Tab for File Commander Ubuntu
Adapted from the original Filename Matcher application with Linux-specific optimizations.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import difflib
import re
import threading
from pathlib import Path
from typing import List, Dict, Tuple, Optional, Any


class FileMatcher:
    """Core file matching logic optimized for Linux."""
    
    def __init__(self):
        self.source_files = []
        self.reference_files = []
        self.matches = []
        self.confidence_threshold = 0.2
        
        # Pre-compile regex patterns for better performance
        self.number_pattern = re.compile(r'\d+')
        self.letter_pattern = re.compile(r'[a-zA-Z]+')
        self.ppv_pattern = re.compile(r'ppv\s*(\d+)', re.IGNORECASE)
        self.fc2_pattern = re.compile(r'fc2[-_]?ppv[-_]?(\d+)', re.IGNORECASE)
        self.code_pattern = re.compile(r'[a-zA-Z]+[-_]?\d+')
        
    def load_files(self, source_folder: str, reference_folder: str) -> Tuple[List, List]:
        """Load files from both folders."""
        self.source_files = self._get_files(source_folder)
        self.reference_files = self._get_files(reference_folder)
        return self.source_files, self.reference_files
    
    def _get_files(self, folder_path: str) -> List[Dict]:
        """Get list of files with metadata."""
        files = []
        try:
            for file_path in Path(folder_path).rglob('*'):
                if file_path.is_file():
                    files.append({
                        'name': file_path.name,
                        'path': str(file_path),
                        'stem': file_path.stem,
                        'suffix': file_path.suffix,
                        'size': 0
                    })
        except Exception as e:
            print(f"Error loading files from {folder_path}: {e}")
        return files
    
    def find_matches(self) -> List[Dict]:
        """Find matches between source and reference files."""
        self.matches = []
        
        for source_file in self.source_files:
            best_match = self._find_best_match(source_file)
            if best_match:
                self.matches.append({
                    'source': source_file,
                    'reference': best_match['file'],
                    'confidence': best_match['confidence'],
                    'proposed_name': self._generate_proposed_name(source_file, best_match['file']),
                    'status': 'pending'
                })
            else:
                self.matches.append({
                    'source': source_file,
                    'reference': None,
                    'confidence': 0.0,
                    'proposed_name': source_file['name'],
                    'status': 'no_match'
                })
        
        return self.matches
    
    def _find_best_match(self, source_file: Dict) -> Optional[Dict]:
        """Find the best matching reference file."""
        best_match = None
        best_confidence = 0.0
        
        for ref_file in self.reference_files:
            confidence = self._calculate_confidence(source_file, ref_file)
            
            if confidence < self.confidence_threshold:
                continue
                
            if confidence >= 0.9:
                if confidence > best_confidence:
                    best_confidence = confidence
                    best_match = {
                        'file': ref_file,
                        'confidence': confidence
                    }
                continue
                
            if confidence > best_confidence:
                best_confidence = confidence
                best_match = {
                    'file': ref_file,
                    'confidence': confidence
                }
        
        return best_match
    
    def _calculate_confidence(self, source_file: Dict, ref_file: Dict) -> float:
        """Calculate confidence score between source and reference files."""
        source_name = source_file['name'].lower()
        ref_name = ref_file['name'].lower()
        
        # Direct name match
        if source_name == ref_name:
            return 1.0
        
        # Stem match
        if source_file['stem'].lower() == ref_file['stem'].lower():
            return 0.95
        
        # Basic similarity
        basic_similarity = difflib.SequenceMatcher(None, source_name, ref_name).ratio()
        
        # Pattern-based matching
        pattern_score = self._calculate_pattern_score(source_file, ref_file)
        
        # Combine scores
        final_score = (basic_similarity * 0.6) + (pattern_score * 0.4)
        
        return min(final_score, 1.0)
    
    def _calculate_pattern_score(self, source_file: Dict, ref_file: Dict) -> float:
        """Calculate pattern-based matching score."""
        source_stem = source_file['stem'].lower()
        ref_stem = ref_file['stem'].lower()
        
        score = 0.0
        
        # Extract numbers
        source_numbers = self.number_pattern.findall(source_stem)
        ref_numbers = self.number_pattern.findall(ref_stem)
        
        if source_numbers and ref_numbers:
            if source_numbers == ref_numbers:
                score += 0.4
            elif any(num in ref_numbers for num in source_numbers):
                score += 0.2
        
        # Extract letters
        source_letters = self.letter_pattern.findall(source_stem)
        ref_letters = self.letter_pattern.findall(ref_stem)
        
        if source_letters and ref_letters:
            if source_letters == ref_letters:
                score += 0.3
            elif any(letter in ref_letters for letter in source_letters):
                score += 0.15
        
        # PPV pattern matching
        source_ppv = self.ppv_pattern.search(source_stem)
        ref_ppv = self.ppv_pattern.search(ref_stem)
        
        if source_ppv and ref_ppv:
            if source_ppv.group(1) == ref_ppv.group(1):
                score += 0.3
        
        # FC2 pattern matching
        source_fc2 = self.fc2_pattern.search(source_stem)
        ref_fc2 = self.fc2_pattern.search(ref_stem)
        
        if source_fc2 and ref_fc2:
            if source_fc2.group(1) == ref_fc2.group(1):
                score += 0.3
        
        # Code pattern matching
        source_codes = self.code_pattern.findall(source_stem)
        ref_codes = self.code_pattern.findall(ref_stem)
        
        if source_codes and ref_codes:
            if source_codes == ref_codes:
                score += 0.2
            elif any(code in ref_codes for code in source_codes):
                score += 0.1
        
        return min(score, 1.0)
    
    def _generate_proposed_name(self, source_file: Dict, ref_file: Dict) -> str:
        """Generate proposed filename based on reference file."""
        return ref_file['name']
    
    def apply_renames(self, matches: List[Dict]) -> Dict[str, Any]:
        """Apply the selected renames."""
        results = {
            'success': True,
            'renamed_files': 0,
            'failed_files': 0,
            'errors': []
        }
        
        for match in matches:
            if match['status'] != 'pending':
                continue
            
            try:
                source_path = Path(match['source']['path'])
                new_name = match['proposed_name']
                new_path = source_path.parent / new_name
                
                # Check if target already exists
                if new_path.exists():
                    # Generate unique name
                    stem = new_path.stem
                    suffix = new_path.suffix
                    counter = 1
                    while new_path.exists():
                        new_name = f"{stem}_{counter}{suffix}"
                        new_path = source_path.parent / new_name
                        counter += 1
                
                # Rename the file
                source_path.rename(new_path)
                results['renamed_files'] += 1
                
            except Exception as e:
                results['failed_files'] += 1
                results['errors'].append(f"Failed to rename {match['source']['name']}: {e}")
        
        return results


class FilenameMatcherTab:
    """Filename Matcher tab for File Commander Ubuntu."""
    
    def __init__(self, parent, main_app):
        self.parent = parent
        self.main_app = main_app
        self.matcher = FileMatcher()
        self.matches = []
        self.operation_thread = None
        self.is_operation_running = False
        
        # Create tab frame
        self.frame = ttk.Frame(parent)
        self.create_widgets()
        self.setup_layout()
    
    def create_widgets(self):
        """Create all GUI widgets for this tab."""
        # Main frame
        self.main_frame = ttk.Frame(self.frame, padding="10")
        
        # Source folder selection
        self.source_frame = ttk.LabelFrame(self.main_frame, text="Source Folder", padding="5")
        self.source_var = tk.StringVar()
        self.source_entry = ttk.Entry(self.source_frame, textvariable=self.source_var, width=60)
        self.source_browse_btn = ttk.Button(self.source_frame, text="Browse", command=self.browse_source)
        
        # Reference folder selection
        self.reference_frame = ttk.LabelFrame(self.main_frame, text="Reference Folder", padding="5")
        self.reference_var = tk.StringVar()
        self.reference_entry = ttk.Entry(self.reference_frame, textvariable=self.reference_var, width=60)
        self.reference_browse_btn = ttk.Button(self.reference_frame, text="Browse", command=self.browse_reference)
        
        # Settings frame
        self.settings_frame = ttk.LabelFrame(self.main_frame, text="Settings", padding="5")
        
        # Confidence threshold
        self.confidence_frame = ttk.Frame(self.settings_frame)
        ttk.Label(self.confidence_frame, text="Confidence Threshold:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        
        self.confidence_var = tk.DoubleVar(value=0.2)
        self.confidence_scale = ttk.Scale(
            self.confidence_frame, 
            from_=0.0, 
            to=1.0, 
            variable=self.confidence_var, 
            orient=tk.HORIZONTAL,
            length=200
        )
        self.confidence_value_label = ttk.Label(self.confidence_frame, text="0.2")
        
        self.confidence_scale.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(0, 10))
        self.confidence_value_label.grid(row=0, column=2, sticky=tk.W)
        
        # Update confidence label when scale changes
        self.confidence_scale.configure(command=self.update_confidence_label)
        
        # Results frame
        self.results_frame = ttk.LabelFrame(self.main_frame, text="Matching Results", padding="5")
        
        # Treeview for results
        self.tree_frame = ttk.Frame(self.results_frame)
        self.tree = ttk.Treeview(self.tree_frame, columns=('confidence', 'proposed_name', 'status'), show='tree headings', height=10)
        
        # Define columns
        self.tree.heading('#0', text='Source File')
        self.tree.heading('confidence', text='Confidence')
        self.tree.heading('proposed_name', text='Proposed Name')
        self.tree.heading('status', text='Status')
        
        # Configure column widths
        self.tree.column('#0', width=300)
        self.tree.column('confidence', width=100)
        self.tree.column('proposed_name', width=300)
        self.tree.column('status', width=100)
        
        # Scrollbars
        tree_scrollbar_y = ttk.Scrollbar(self.tree_frame, orient=tk.VERTICAL, command=self.tree.yview)
        tree_scrollbar_x = ttk.Scrollbar(self.tree_frame, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=tree_scrollbar_y.set, xscrollcommand=tree_scrollbar_x.set)
        
        # Pack treeview and scrollbars
        self.tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        tree_scrollbar_y.grid(row=0, column=1, sticky=(tk.N, tk.S))
        tree_scrollbar_x.grid(row=1, column=0, sticky=(tk.W, tk.E))
        
        # Configure grid weights
        self.tree_frame.columnconfigure(0, weight=1)
        self.tree_frame.rowconfigure(0, weight=1)
        
        # Results controls
        self.results_controls = ttk.Frame(self.results_frame)
        self.analyze_btn = ttk.Button(self.results_controls, text="Analyze Files", command=self.analyze_files)
        self.apply_btn = ttk.Button(self.results_controls, text="Apply Selected", command=self.apply_renames, state='disabled')
        self.select_all_btn = ttk.Button(self.results_controls, text="Select All", command=self.select_all)
        self.deselect_all_btn = ttk.Button(self.results_controls, text="Deselect All", command=self.deselect_all)
        
        self.analyze_btn.grid(row=0, column=0, padx=(0, 5))
        self.apply_btn.grid(row=0, column=1, padx=(5, 5))
        self.select_all_btn.grid(row=0, column=2, padx=(5, 5))
        self.deselect_all_btn.grid(row=0, column=3, padx=(5, 0))
        
        # Progress frame
        self.progress_frame = ttk.LabelFrame(self.main_frame, text="Progress", padding="5")
        
        # Status text
        self.progress_var = tk.StringVar(value="Ready")
        self.progress_label = ttk.Label(self.progress_frame, textvariable=self.progress_var)
        
        # Progress bar
        self.progress_bar = ttk.Progressbar(self.progress_frame, mode='determinate')
        
        # Pack progress components
        self.progress_label.grid(row=0, column=0, sticky=tk.W)
        self.progress_bar.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(5, 0))
        
        # Configure progress frame grid
        self.progress_frame.columnconfigure(0, weight=1)
    
    def setup_layout(self):
        """Setup widget layout."""
        # Configure grid weights
        self.frame.columnconfigure(0, weight=1)
        self.frame.rowconfigure(0, weight=1)
        self.main_frame.columnconfigure(0, weight=1)
        self.main_frame.rowconfigure(3, weight=1)
        
        # Pack main components
        self.main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Source folder
        self.source_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        self.source_frame.columnconfigure(0, weight=1)
        
        self.source_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))
        self.source_browse_btn.grid(row=0, column=1, padx=(5, 0))
        
        # Reference folder
        self.reference_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        self.reference_frame.columnconfigure(0, weight=1)
        
        self.reference_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))
        self.reference_browse_btn.grid(row=0, column=1, padx=(5, 0))
        
        # Settings
        self.settings_frame.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        self.settings_frame.columnconfigure(0, weight=1)
        
        self.confidence_frame.grid(row=0, column=0, sticky=(tk.W, tk.E))
        self.confidence_frame.columnconfigure(1, weight=1)
        
        # Results
        self.results_frame.grid(row=3, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        self.results_frame.columnconfigure(0, weight=1)
        self.results_frame.rowconfigure(0, weight=1)
        
        self.tree_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 5))
        self.results_controls.grid(row=1, column=0, sticky=(tk.W, tk.E))
        
        # Progress
        self.progress_frame.grid(row=4, column=0, sticky=(tk.W, tk.E))
    
    def browse_source(self):
        """Browse for source folder."""
        folder = filedialog.askdirectory(title="Select Source Folder")
        if folder:
            self.source_var.set(folder)
            self.main_app.update_status(f"Source folder selected: {folder}")
    
    def browse_reference(self):
        """Browse for reference folder."""
        folder = filedialog.askdirectory(title="Select Reference Folder")
        if folder:
            self.reference_var.set(folder)
            self.main_app.update_status(f"Reference folder selected: {folder}")
    
    def update_confidence_label(self, value):
        """Update confidence threshold label."""
        self.confidence_value_label.config(text=f"{float(value):.2f}")
        self.matcher.confidence_threshold = float(value)
    
    def analyze_files(self):
        """Analyze files and find matches."""
        if not self.source_var.get() or not self.reference_var.get():
            messagebox.showerror("Error", "Please select both source and reference folders")
            return
        
        # Update UI
        self.analyze_btn.config(state='disabled')
        self.apply_btn.config(state='disabled')
        self.progress_var.set("Analyzing files...")
        self.progress_bar['value'] = 0
        
        # Start analysis in thread
        self.operation_thread = threading.Thread(target=self.run_analysis)
        self.operation_thread.daemon = True
        self.operation_thread.start()
    
    def run_analysis(self):
        """Run file analysis in a separate thread."""
        try:
            # Load files
            self.frame.after(0, lambda: self.progress_var.set("Loading files..."))
            self.frame.after(0, lambda: self.progress_bar.config(value=25))
            
            source_files, reference_files = self.matcher.load_files(
                self.source_var.get(), 
                self.reference_var.get()
            )
            
            if not source_files:
                self.frame.after(0, lambda: messagebox.showerror("Error", "No files found in source folder"))
                return
            
            if not reference_files:
                self.frame.after(0, lambda: messagebox.showerror("Error", "No files found in reference folder"))
                return
            
            # Find matches
            self.frame.after(0, lambda: self.progress_var.set("Finding matches..."))
            self.frame.after(0, lambda: self.progress_bar.config(value=50))
            
            self.matches = self.matcher.find_matches()
            
            # Update UI with results
            self.frame.after(0, lambda: self.progress_var.set("Updating results..."))
            self.frame.after(0, lambda: self.progress_bar.config(value=75))
            
            self.frame.after(0, self.update_results_display)
            
            # Complete
            self.frame.after(0, lambda: self.progress_var.set("Analysis complete"))
            self.frame.after(0, lambda: self.progress_bar.config(value=100))
            self.frame.after(0, lambda: self.analyze_btn.config(state='normal'))
            self.frame.after(0, lambda: self.apply_btn.config(state='normal'))
            
        except Exception as e:
            self.frame.after(0, lambda: messagebox.showerror("Error", f"Analysis failed: {e}"))
            self.frame.after(0, lambda: self.analyze_btn.config(state='normal'))
            self.frame.after(0, lambda: self.progress_var.set("Ready"))
            self.frame.after(0, lambda: self.progress_bar.config(value=0))
    
    def update_results_display(self):
        """Update the results display."""
        # Clear existing items
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Add matches to tree
        for i, match in enumerate(self.matches):
            status = "Pending" if match['status'] == 'pending' else "No Match"
            confidence = f"{match['confidence']:.2f}"
            
            item = self.tree.insert('', 'end', text=match['source']['name'])
            self.tree.set(item, 'confidence', confidence)
            self.tree.set(item, 'proposed_name', match['proposed_name'])
            self.tree.set(item, 'status', status)
            
            # Store match index in item
            self.tree.set(item, 'match_index', str(i))
        
        # Enable apply button if there are pending matches
        pending_count = sum(1 for match in self.matches if match['status'] == 'pending')
        if pending_count > 0:
            self.apply_btn.config(state='normal')
    
    def select_all(self):
        """Select all pending matches."""
        for match in self.matches:
            if match['status'] == 'pending':
                match['status'] = 'selected'
        
        self.update_results_display()
        self.main_app.update_status("All pending matches selected")
    
    def deselect_all(self):
        """Deselect all matches."""
        for match in self.matches:
            if match['status'] == 'selected':
                match['status'] = 'pending'
        
        self.update_results_display()
        self.main_app.update_status("All matches deselected")
    
    def apply_renames(self):
        """Apply the selected renames."""
        selected_matches = [match for match in self.matches if match['status'] == 'selected']
        
        if not selected_matches:
            messagebox.showinfo("Info", "No matches selected for renaming")
            return
        
        if not messagebox.askyesno("Confirm", f"Rename {len(selected_matches)} files?"):
            return
        
        # Update UI
        self.apply_btn.config(state='disabled')
        self.progress_var.set("Applying renames...")
        self.progress_bar['value'] = 0
        
        # Start rename operation in thread
        self.operation_thread = threading.Thread(target=self.run_rename_operation, args=(selected_matches,))
        self.operation_thread.daemon = True
        self.operation_thread.start()
    
    def run_rename_operation(self, selected_matches):
        """Run rename operation in a separate thread."""
        try:
            results = self.matcher.apply_renames(selected_matches)
            
            # Show results
            if results['success']:
                message = f"Rename operation completed!\n\n"
                message += f"Renamed: {results['renamed_files']} files\n"
                if results['failed_files'] > 0:
                    message += f"Failed: {results['failed_files']} files\n"
                
                self.frame.after(0, lambda: messagebox.showinfo("Success", message))
                
                # Refresh the display
                self.frame.after(0, self.analyze_files)
            else:
                error_msg = "Rename operation failed:\n" + "\n".join(results['errors'])
                self.frame.after(0, lambda: messagebox.showerror("Error", error_msg))
                
        except Exception as e:
            self.frame.after(0, lambda: messagebox.showerror("Error", f"Rename operation failed: {e}"))
        
        finally:
            self.frame.after(0, lambda: self.apply_btn.config(state='normal'))
            self.frame.after(0, lambda: self.progress_var.set("Ready"))
            self.frame.after(0, lambda: self.progress_bar.config(value=0))
    
    def start_operation(self):
        """Start operation (placeholder for main app integration)."""
        self.analyze_files()
    
    def cancel_operation(self):
        """Cancel current operation."""
        if self.operation_thread and self.operation_thread.is_alive():
            self.main_app.update_status("Cancelling operation...")
    
    def refresh(self):
        """Refresh the tab."""
        self.progress_var.set("Ready")
        self.progress_bar['value'] = 0
    
    def reset(self):
        """Reset tab to default state."""
        self.source_var.set("")
        self.reference_var.set("")
        self.confidence_var.set(0.2)
        self.matcher.confidence_threshold = 0.2
        self.matches = []
        self.progress_var.set("Ready")
        self.progress_bar['value'] = 0
        
        # Clear tree
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Reset buttons
        self.analyze_btn.config(state='normal')
        self.apply_btn.config(state='disabled')
    
    def load_config(self, config: dict):
        """Load configuration for this tab."""
        if 'source_folder' in config:
            self.source_var.set(config['source_folder'])
        if 'reference_folder' in config:
            self.reference_var.set(config['reference_folder'])
        if 'confidence_threshold' in config:
            self.confidence_var.set(config['confidence_threshold'])
            self.matcher.confidence_threshold = config['confidence_threshold']
            self.update_confidence_label(config['confidence_threshold'])
    
    def get_config(self) -> dict:
        """Get current configuration for this tab."""
        return {
            'source_folder': self.source_var.get(),
            'reference_folder': self.reference_var.get(),
            'confidence_threshold': self.confidence_var.get()
        }
