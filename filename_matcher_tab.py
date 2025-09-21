#!/usr/bin/env python3
"""
Filename Matcher Tab for File Commander
Adapted from the original Filename Matcher application.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import difflib
import re
import threading
from pathlib import Path
from typing import List, Dict, Tuple, Optional


class FileMatcher:
    """Core file matching logic focused on performer name matching"""
    
    def __init__(self):
        self.source_files = []
        self.reference_files = []
        self.matches = []
        self.confidence_threshold = 0.3
        
        # Performer name extraction patterns (most important)
        self.performer_patterns = [
            # Standard capitalized names: "Madi Collins", "Alexia Anders"
            re.compile(r'\b[A-Z][a-z]+\s+[A-Z][a-z]+\b'),
            # Names with middle initials: "Madi L Collins"
            re.compile(r'\b[A-Z][a-z]+\s+[A-Z]\.?\s+[A-Z][a-z]+\b'),
            # Names with apostrophes: "O'Connor", "D'Angelo"
            re.compile(r'\b[A-Z][a-z]*\'[A-Z][a-z]+\b'),
            # Names with hyphens: "Mary-Jane", "Anne-Marie"
            re.compile(r'\b[A-Z][a-z]+-[A-Z][a-z]+\b'),
            # Alternative capitalization patterns
            re.compile(r'\b[A-Za-z]+\s+[A-Za-z]+\b')
        ]
        
        # Studio patterns for context
        self.studio_patterns = [
            re.compile(r'\b(Tushy|Blacked|Vixen|Deeper|TushyRaw|BlackedRaw|VixenAngel)\b', re.IGNORECASE),
            re.compile(r'\b(Brazzers|RealityKings|NaughtyAmerica|EvilAngel|JulesJordan|Kink|HardX)\b', re.IGNORECASE),
            re.compile(r'\b(FakeTaxi|PublicAgent|TeenFidelity|MomsTeachSex|FamilyStrokes|MyDirtyHobby)\b', re.IGNORECASE),
            re.compile(r'\b(CzechVR|VirtualTaboo|VRBangers|WankzVR|BaDoinkVR|VRConk|VirtualRealPorn)\b', re.IGNORECASE)
        ]
        
        # Common words to exclude from performer names
        self.exclude_words = {
            'all', 'natural', 'gets', 'ass', 'stretched', 'xxx', 'mp4', 'p2p', 'web', 'rip', 
            'scene', 'part', 'episode', 'full', 'movie', 'video', 'hd', '4k', '1080p', '2160p',
            'uncut', 'extended', 'director', 'cut', 'special', 'edition', 'version', 'release',
            'premium', 'exclusive', 'onlyfans', 'pornhub', 'xhamster', 'redtube', 'youporn',
            'bangbros', 'reality', 'kings', 'teamskeet', 'puretaboo', 'girlsway', 'lesbian',
            'anal', 'blowjob', 'handjob', 'titjob', 'facial', 'creampie', 'squirt', 'orgasm',
            'teen', 'milf', 'mature', 'young', 'old', 'big', 'small', 'huge', 'tiny', 'thick',
            'skinny', 'fat', 'chubby', 'bbw', 'petite', 'tall', 'short', 'blonde', 'brunette',
            'redhead', 'ginger', 'black', 'white', 'latina', 'asian', 'ebony', 'indian',
            'amateur', 'professional', 'pornstar', 'model', 'actress', 'performer', 'star',
            # Studio names that might be confused with performers
            'tushy', 'blacked', 'vixen', 'deeper', 'tushyraw', 'blackedraw', 'vixenangel',
            'brazzers', 'realitykings', 'naughtyamerica', 'evilangel', 'julesjordan', 'kink',
            'hardx', 'faketaxi', 'publicagent', 'teenfidelity', 'momsteachsex', 'familystrokes',
            'mydirtyhobby', 'czechvr', 'virtualtaboo', 'vrbangers', 'wankzvr', 'badoinkvr',
            'vrconk', 'virtualrealporn', 'raw', 'angel', 'vr', 'hardcore', 'anal'
        }
        
        # Quality and technical patterns
        self.quality_pattern = re.compile(r'\b(4K|2160p|1080p|720p|HD|SD|UHD|FHD|HDR|DV)\b', re.IGNORECASE)
        self.date_pattern = re.compile(r'\b(\d{1,2}[-/]\d{1,2}[-/]\d{2,4}|\d{4}[-/]\d{1,2}[-/]\d{1,2})\b')
        self.code_pattern = re.compile(r'\b[A-Z]{2,6}[-_]?\d{3,6}\b')
        
        # Performer name database for fuzzy matching
        self.performer_database = {}
        
    def load_files(self, source_folder: str, reference_folder: str) -> Tuple[List, List]:
        """Load files from both folders"""
        self.source_files = self._get_files(source_folder)
        self.reference_files = self._get_files(reference_folder)
        return self.source_files, self.reference_files
    
    def _get_files(self, folder_path: str) -> List[Dict]:
        """Get list of files with metadata and extracted performer information"""
        files = []
        try:
            for file_path in Path(folder_path).rglob('*'):
                if file_path.is_file():
                    file_info = {
                        'name': file_path.name,
                        'path': str(file_path),
                        'stem': file_path.stem,
                        'suffix': file_path.suffix,
                        'size': 0,
                        'performers': self._extract_performers(file_path.stem),
                        'studios': self._extract_studios(file_path.stem),
                        'quality': self._extract_quality(file_path.stem),
                        'codes': self._extract_codes(file_path.stem)
                    }
                    files.append(file_info)
        except Exception as e:
            print(f"Error loading files from {folder_path}: {e}")
        return files
    
    def _extract_performers(self, filename: str) -> List[str]:
        """Extract performer names from filename"""
        performers = []
        
        for pattern in self.performer_patterns:
            matches = pattern.findall(filename)
            for match in matches:
                # Clean and validate the performer name
                clean_name = self._clean_performer_name(match)
                if clean_name and clean_name not in performers:
                    performers.append(clean_name)
        
        return performers
    
    def _clean_performer_name(self, name: str) -> str:
        """Clean and validate a performer name"""
        # Convert to lowercase for processing
        name_lower = name.lower().strip()
        
        # Split into words
        words = name_lower.split()
        
        # Filter out excluded words and short words
        clean_words = []
        for word in words:
            # Remove punctuation except apostrophes and hyphens
            clean_word = re.sub(r'[^\w\'-]', '', word)
            if (len(clean_word) >= 2 and 
                clean_word not in self.exclude_words and
                not clean_word.isdigit()):
                clean_words.append(clean_word)
        
        # Must have at least 2 words to be considered a performer name
        if len(clean_words) >= 2:
            return ' '.join(clean_words)
        
        return ""
    
    def _extract_studios(self, filename: str) -> List[str]:
        """Extract studio names from filename"""
        studios = []
        for pattern in self.studio_patterns:
            matches = pattern.findall(filename)
            for match in matches:
                clean_studio = match.lower().strip()
                if clean_studio not in studios:
                    studios.append(clean_studio)
        return studios
    
    def _extract_quality(self, filename: str) -> List[str]:
        """Extract quality indicators from filename"""
        matches = self.quality_pattern.findall(filename)
        return [match.lower() for match in matches]
    
    def _extract_codes(self, filename: str) -> List[str]:
        """Extract codes from filename"""
        matches = self.code_pattern.findall(filename)
        return [match.lower() for match in matches]
    
    def find_matches(self) -> List[Dict]:
        """Find matches between source and reference files with performer name focus"""
        self.matches = []
        
        # Build performer database from reference files for better matching
        self._build_performer_database()
        
        for source_file in self.source_files:
            best_match = self._find_best_performer_match(source_file)
            if best_match:
                self.matches.append({
                    'source': source_file,
                    'reference': best_match['file'],
                    'confidence': best_match['confidence'],
                    'proposed_name': self._generate_proposed_name(source_file, best_match['file']),
                    'status': 'pending',
                    'match_reason': best_match.get('reason', 'Unknown')
                })
            else:
                self.matches.append({
                    'source': source_file,
                    'reference': None,
                    'confidence': 0.0,
                    'proposed_name': source_file['name'],
                    'status': 'no_match',
                    'match_reason': 'No performer match found'
                })
        
        return self.matches
    
    def _build_performer_database(self):
        """Build a database of performers from reference files for fuzzy matching"""
        self.performer_database = {}
        
        for ref_file in self.reference_files:
            for performer in ref_file['performers']:
                if performer not in self.performer_database:
                    self.performer_database[performer] = []
                self.performer_database[performer].append(ref_file)
    
    def _find_best_performer_match(self, source_file: Dict) -> Optional[Dict]:
        """Find the best matching reference file based on performer names"""
        best_match = None
        best_confidence = 0.0
        
        # Debug output for specific files
        debug_mode = 'madi collins' in source_file['name'].lower()
        if debug_mode:
            print(f"\nDEBUG: Matching source file: {source_file['name']}")
            print(f"DEBUG: Source performers: {source_file['performers']}")
            print(f"DEBUG: Source studios: {source_file['studios']}")
        
        # First, try exact performer name matches
        for source_performer in source_file['performers']:
            if source_performer in self.performer_database:
                for ref_file in self.performer_database[source_performer]:
                    confidence = self._calculate_performer_confidence(source_file, ref_file, source_performer)
                    
                    if debug_mode:
                        print(f"DEBUG: Exact performer match - {ref_file['name']} (confidence: {confidence:.3f})")
                    
                    if confidence > best_confidence and confidence >= self.confidence_threshold:
                        best_confidence = confidence
                        best_match = {
                            'file': ref_file,
                            'confidence': confidence,
                            'reason': f'Exact performer match: {source_performer}'
                        }
        
        # If no exact match, try fuzzy performer matching
        if not best_match:
            for source_performer in source_file['performers']:
                fuzzy_matches = self._find_fuzzy_performer_matches(source_performer)
                for fuzzy_performer, ref_files in fuzzy_matches:
                    for ref_file in ref_files:
                        confidence = self._calculate_performer_confidence(source_file, ref_file, fuzzy_performer)
                        # Reduce confidence for fuzzy matches
                        confidence *= 0.8
                        
                        if debug_mode:
                            print(f"DEBUG: Fuzzy performer match - {ref_file['name']} ({source_performer} -> {fuzzy_performer}) (confidence: {confidence:.3f})")
                        
                        if confidence > best_confidence and confidence >= self.confidence_threshold:
                            best_confidence = confidence
                            best_match = {
                                'file': ref_file,
                                'confidence': confidence,
                                'reason': f'Fuzzy performer match: {source_performer} -> {fuzzy_performer}'
                            }
        
        # If still no match, try studio-based matching as fallback
        if not best_match:
            for source_studio in source_file['studios']:
                for ref_file in self.reference_files:
                    if source_studio in ref_file['studios']:
                        confidence = self._calculate_studio_confidence(source_file, ref_file, source_studio)
                        
                        if debug_mode:
                            print(f"DEBUG: Studio match - {ref_file['name']} (confidence: {confidence:.3f})")
                        
                        if confidence > best_confidence and confidence >= self.confidence_threshold:
                            best_confidence = confidence
                            best_match = {
                                'file': ref_file,
                                'confidence': confidence,
                                'reason': f'Studio match: {source_studio}'
                            }
        
        if debug_mode and best_match:
            print(f"DEBUG: Final match - {best_match['file']['name']} (confidence: {best_match['confidence']:.3f}) - {best_match['reason']}")
        elif debug_mode:
            print(f"DEBUG: No match found for {source_file['name']}")
        
        return best_match
    
    def _find_fuzzy_performer_matches(self, performer_name: str) -> List[Tuple[str, List[Dict]]]:
        """Find fuzzy matches for performer names using string similarity"""
        fuzzy_matches = []
        
        for ref_performer in self.performer_database.keys():
            similarity = difflib.SequenceMatcher(None, performer_name, ref_performer).ratio()
            if similarity >= 0.7:  # 70% similarity threshold
                fuzzy_matches.append((ref_performer, self.performer_database[ref_performer]))
        
        # Sort by similarity (highest first)
        fuzzy_matches.sort(key=lambda x: difflib.SequenceMatcher(None, performer_name, x[0]).ratio(), reverse=True)
        
        return fuzzy_matches
    
    def _calculate_performer_confidence(self, source_file: Dict, ref_file: Dict, matched_performer: str) -> float:
        """Calculate confidence based on performer match and other factors"""
        confidence = 0.9  # Base confidence for performer match
        
        # Studio match bonus
        common_studios = set(source_file['studios']) & set(ref_file['studios'])
        if common_studios:
            confidence += 0.1
        
        # Quality match bonus
        common_quality = set(source_file['quality']) & set(ref_file['quality'])
        if common_quality:
            confidence += 0.05
        
        # Code match bonus
        common_codes = set(source_file['codes']) & set(ref_file['codes'])
        if common_codes:
            confidence += 0.05
        
        return min(confidence, 1.0)  # Cap at 1.0
    
    def _calculate_studio_confidence(self, source_file: Dict, ref_file: Dict, matched_studio: str) -> float:
        """Calculate confidence based on studio match (fallback method)"""
        confidence = 0.6  # Lower base confidence for studio-only matches
        
        # Quality match bonus
        common_quality = set(source_file['quality']) & set(ref_file['quality'])
        if common_quality:
            confidence += 0.1
        
        # Code match bonus
        common_codes = set(source_file['codes']) & set(ref_file['codes'])
        if common_codes:
            confidence += 0.1
        
        # Performer overlap bonus (even if not exact match)
        if source_file['performers'] and ref_file['performers']:
            # Check for any word overlap in performer names
            source_words = set()
            ref_words = set()
            
            for performer in source_file['performers']:
                source_words.update(performer.split())
            for performer in ref_file['performers']:
                ref_words.update(performer.split())
            
            common_words = source_words & ref_words
            if common_words:
                confidence += 0.1
        
        return min(confidence, 0.8)  # Cap studio matches at 0.8
    
    def set_confidence_threshold(self, threshold: float):
        """Set minimum confidence threshold for matches"""
        self.confidence_threshold = threshold
    
    def _generate_proposed_name(self, source_file: Dict, ref_file: Dict) -> str:
        """Generate proposed filename based on reference file"""
        return ref_file['stem'] + source_file['suffix']
    
    def set_confidence_threshold(self, threshold: float):
        """Set minimum confidence threshold for matches"""
        self.confidence_threshold = threshold


class FilenameMatcherTab:
    """Filename Matcher tab for File Commander."""
    
    def __init__(self, parent, main_app):
        self.parent = parent
        self.main_app = main_app
        self.file_matcher = FileMatcher()
        self.source_folder = ""
        self.reference_folder = ""
        self.matches = []
        
        # Create tab frame
        self.frame = ttk.Frame(parent)
        self.create_widgets()
        self.setup_layout()
    
    def create_widgets(self):
        """Create all GUI widgets for this tab."""
        # Main frame
        self.main_frame = ttk.Frame(self.frame, padding="10")
        
        # Folder selection frame
        self.folder_frame = ttk.LabelFrame(self.main_frame, text="Folder Selection", padding="10")
        
        # Source folder
        self.source_label = ttk.Label(self.folder_frame, text="Source Folder:")
        self.source_var = tk.StringVar()
        self.source_entry = ttk.Entry(self.folder_frame, textvariable=self.source_var, width=50)
        self.source_button = ttk.Button(self.folder_frame, text="Browse", command=self.select_source_folder)
        
        # Reference folder
        self.ref_label = ttk.Label(self.folder_frame, text="Reference Folder:")
        self.ref_var = tk.StringVar()
        self.ref_entry = ttk.Entry(self.folder_frame, textvariable=self.ref_var, width=50)
        self.ref_button = ttk.Button(self.folder_frame, text="Browse", command=self.select_reference_folder)
        
        # Control buttons
        self.control_frame = ttk.Frame(self.main_frame)
        self.analyze_button = ttk.Button(self.control_frame, text="Analyze Files", command=self.analyze_files)
        self.apply_button = ttk.Button(self.control_frame, text="Apply Selected", command=self.apply_changes, state='disabled')
        self.reset_button = ttk.Button(self.control_frame, text="Reset Matches", command=self.reset_matches, state='disabled')
        
        # Selection control buttons
        self.selection_frame = ttk.Frame(self.control_frame)
        self.select_all_button = ttk.Button(self.selection_frame, text="Select All", command=self.select_all)
        self.deselect_all_button = ttk.Button(self.selection_frame, text="Deselect All", command=self.deselect_all)
        
        # Settings frame
        self.settings_frame = ttk.LabelFrame(self.main_frame, text="Settings", padding="10")
        self.confidence_label = ttk.Label(self.settings_frame, text="Confidence Threshold:")
        self.confidence_var = tk.DoubleVar(value=0.2)
        self.confidence_scale = ttk.Scale(self.settings_frame, from_=0.1, to=1.0, variable=self.confidence_var, orient='horizontal')
        self.confidence_value_label = ttk.Label(self.settings_frame, text="0.2")
        
        # Results frame
        self.results_frame = ttk.LabelFrame(self.main_frame, text="File Matches (Click checkboxes to select items for renaming)", padding="10")
        
        # Treeview for results
        columns = ('Select', 'Source', 'Proposed', 'Reference', 'Confidence', 'Status', 'Match Reason')
        self.tree = ttk.Treeview(self.results_frame, columns=columns, show='headings', height=15)
        
        # Configure columns
        self.tree.heading('Select', text='Select')
        self.tree.heading('Source', text='Original Filename')
        self.tree.heading('Proposed', text='Proposed Filename')
        self.tree.heading('Reference', text='Reference Filename')
        self.tree.heading('Confidence', text='Confidence')
        self.tree.heading('Status', text='Status')
        self.tree.heading('Match Reason', text='Match Reason')
        
        self.tree.column('Select', width=60)
        self.tree.column('Source', width=180)
        self.tree.column('Proposed', width=180)
        self.tree.column('Reference', width=180)
        self.tree.column('Confidence', width=80)
        self.tree.column('Status', width=80)
        self.tree.column('Match Reason', width=150)
        
        # Scrollbar for treeview
        self.tree_scrollbar = ttk.Scrollbar(self.results_frame, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=self.tree_scrollbar.set)
        
        # Progress bar
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(self.main_frame, variable=self.progress_var, mode='determinate')
        
        # Status label
        self.status_var = tk.StringVar(value="Ready")
        self.status_label = ttk.Label(self.main_frame, textvariable=self.status_var)
        
        # Bind events
        self.confidence_scale.configure(command=self.update_confidence_label)
        self.tree.bind('<Button-1>', self.on_tree_click)
        self.tree.bind('<Double-1>', self.on_tree_double_click)
    
    def setup_layout(self):
        """Arrange widgets in the tab."""
        self.main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.frame.columnconfigure(0, weight=1)
        self.frame.rowconfigure(0, weight=1)
        self.main_frame.columnconfigure(1, weight=1)
        
        # Folder selection
        self.folder_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        self.source_label.grid(row=0, column=0, sticky=tk.W, pady=2)
        self.source_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(10, 5))
        self.source_button.grid(row=0, column=2, padx=(5, 0))
        
        self.ref_label.grid(row=1, column=0, sticky=tk.W, pady=2)
        self.ref_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), padx=(10, 5))
        self.ref_button.grid(row=1, column=2, padx=(5, 0))
        
        # Settings
        self.settings_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        self.confidence_label.grid(row=0, column=0, sticky=tk.W)
        self.confidence_scale.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(10, 5))
        self.confidence_value_label.grid(row=0, column=2, padx=(5, 0))
        
        # Control buttons
        self.control_frame.grid(row=2, column=0, columnspan=2, pady=(0, 10))
        self.analyze_button.pack(side=tk.LEFT, padx=(0, 10))
        self.apply_button.pack(side=tk.LEFT, padx=(0, 10))
        self.reset_button.pack(side=tk.LEFT, padx=(0, 20))
        
        # Selection buttons
        self.selection_frame.pack(side=tk.LEFT)
        self.select_all_button.pack(side=tk.LEFT, padx=(0, 5))
        self.deselect_all_button.pack(side=tk.LEFT)
        
        # Results
        self.results_frame.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        self.results_frame.columnconfigure(0, weight=1)
        self.results_frame.rowconfigure(0, weight=1)
        
        self.tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.tree_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        # Progress and status
        self.progress_bar.grid(row=4, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 5))
        self.status_label.grid(row=5, column=0, columnspan=2, sticky=tk.W)
        
        # Configure grid weights for resizing
        self.main_frame.rowconfigure(3, weight=1)
    
    def update_confidence_label(self, value):
        """Update confidence threshold label"""
        self.confidence_value_label.config(text=f"{float(value):.1f}")
    
    def select_source_folder(self):
        """Select source folder"""
        folder = filedialog.askdirectory(title="Select Source Folder")
        if folder:
            self.source_folder = folder
            self.source_var.set(folder)
            self.main_app.update_status(f"Source folder selected: {folder}")
    
    def select_reference_folder(self):
        """Select reference folder"""
        folder = filedialog.askdirectory(title="Select Reference Folder")
        if folder:
            self.reference_folder = folder
            self.ref_var.set(folder)
            self.main_app.update_status(f"Reference folder selected: {folder}")
    
    def analyze_files(self):
        """Analyze files and find matches"""
        if not self.source_folder or not self.reference_folder:
            messagebox.showerror("Error", "Please select both source and reference folders.")
            return
        
        self.status_var.set("Analyzing files...")
        self.progress_var.set(0)
        
        # Run analysis in separate thread
        thread = threading.Thread(target=self._analyze_files_thread)
        thread.daemon = True
        thread.start()
    
    def _analyze_files_thread(self):
        """Thread function for file analysis"""
        try:
            # Load files
            self.file_matcher.load_files(self.source_folder, self.reference_folder)
            self.frame.after(0, lambda: self.progress_var.set(25))
            
            # Set confidence threshold
            self.file_matcher.set_confidence_threshold(self.confidence_var.get())
            self.frame.after(0, lambda: self.progress_var.set(50))
            
            # Find matches
            self.matches = self.file_matcher.find_matches()
            self.frame.after(0, lambda: self.progress_var.set(75))
            
            # Update GUI
            self.frame.after(0, self._update_results_display)
            self.frame.after(0, lambda: self.progress_var.set(100))
            
            # Count different types of matches for status
            total_matches = len(self.matches)
            successful_matches = len([m for m in self.matches if m['status'] != 'no_match'])
            no_matches = len([m for m in self.matches if m['status'] == 'no_match'])
            
            status_msg = f"Analysis complete. {total_matches} files processed: {successful_matches} matches found, {no_matches} no matches."
            self.frame.after(0, lambda: self.status_var.set(status_msg))
            self.frame.after(0, lambda: self.apply_button.config(state='normal'))
            self.frame.after(0, lambda: self.reset_button.config(state='normal'))
            self.frame.after(0, lambda: self.main_app.update_status(status_msg))
            
        except Exception as e:
            self.frame.after(0, lambda: messagebox.showerror("Error", f"Analysis failed: {str(e)}"))
            self.frame.after(0, lambda: self.status_var.set("Analysis failed."))
    
    def _update_results_display(self):
        """Update the results display"""
        # Clear existing items
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        # Add matches to tree
        for match in self.matches:
            status = "No Match" if match['status'] == 'no_match' else "Pending"
            ref_name = match['reference']['name'] if match['reference'] else "N/A"
            selected = "☑" if match.get('selected', False) else "☐"
            match_reason = match.get('match_reason', 'Unknown')
            
            self.tree.insert('', 'end', values=(
                selected,
                match['source']['name'],
                match['proposed_name'],
                ref_name,
                f"{match['confidence']:.2f}",
                status,
                match_reason
            ))
    
    def on_tree_click(self, event):
        """Handle tree item selection"""
        item = self.tree.selection()[0] if self.tree.selection() else None
        if item:
            region = self.tree.identify_region(event.x, event.y)
            if region == "cell":
                column = self.tree.identify_column(event.x, event.y)
                if column == "#1":  # Select column
                    self.toggle_selection(item)
                elif column == "#6":  # Status column
                    self.toggle_status(item)
    
    def on_tree_double_click(self, event):
        """Handle tree item double-click"""
        item = self.tree.selection()[0] if self.tree.selection() else None
        if item:
            self.toggle_selection(item)
    
    def toggle_selection(self, item):
        """Toggle the selection state of an item"""
        values = list(self.tree.item(item, 'values'))
        if values[0] == "☐":
            values[0] = "☑"
            item_index = self.tree.index(item)
            if item_index < len(self.matches):
                self.matches[item_index]['selected'] = True
        else:
            values[0] = "☐"
            item_index = self.tree.index(item)
            if item_index < len(self.matches):
                self.matches[item_index]['selected'] = False
        self.tree.item(item, values=values)
    
    def toggle_status(self, item):
        """Toggle the status between pending and approved"""
        values = list(self.tree.item(item, 'values'))
        if values[5] == "Pending":
            values[5] = "Approved"
        elif values[5] == "Approved":
            values[5] = "Pending"
        self.tree.item(item, values=values)
    
    def select_all(self):
        """Select all items for processing"""
        for i, item in enumerate(self.tree.get_children()):
            values = list(self.tree.item(item, 'values'))
            if values[5] != "No Match":
                values[0] = "☑"
                self.tree.item(item, values=values)
                if i < len(self.matches):
                    self.matches[i]['selected'] = True
    
    def deselect_all(self):
        """Deselect all items"""
        for i, item in enumerate(self.tree.get_children()):
            values = list(self.tree.item(item, 'values'))
            values[0] = "☐"
            self.tree.item(item, values=values)
            if i < len(self.matches):
                self.matches[i]['selected'] = False
    
    def apply_changes(self):
        """Apply selected filename changes"""
        if not self.matches:
            messagebox.showwarning("Warning", "No matches to process.")
            return
        
        # Get selected changes
        selected_changes = []
        for i, match in enumerate(self.matches):
            if match.get('selected', False):
                selected_changes.append(match)
        
        if not selected_changes:
            messagebox.showwarning("Warning", "No items selected for application.\n\nClick the checkboxes or use 'Select All' to choose items for renaming.")
            return
        
        # Show confirmation with details
        total_matches = len(self.matches)
        no_match_count = len([m for m in self.matches if m['status'] == 'no_match'])
        
        message = f"Apply {len(selected_changes)} filename changes?\n\n"
        message += f"Total files: {total_matches}\n"
        message += f"Selected: {len(selected_changes)}\n"
        message += f"No matches: {no_match_count}"
        
        result = messagebox.askyesno("Confirm Changes", message)
        if not result:
            return
        
        # Apply changes
        self.status_var.set("Applying changes...")
        self.progress_var.set(0)
        self.main_app.update_status("Applying filename changes...")
        
        # Run in separate thread
        thread = threading.Thread(target=self._apply_changes_thread, args=(selected_changes,))
        thread.daemon = True
        thread.start()
    
    def _apply_changes_thread(self, changes):
        """Thread function for applying changes"""
        try:
            success_count = 0
            error_count = 0
            
            for i, change in enumerate(changes):
                try:
                    source_path = change['source']['path']
                    new_path = os.path.dirname(source_path) + os.sep + change['proposed_name']
                    os.rename(source_path, new_path)
                    success_count += 1
                    
                except Exception as e:
                    print(f"Error renaming {change['source']['name']}: {e}")
                    error_count += 1
                
                # Update progress
                if (i + 1) % 10 == 0 or (i + 1) == len(changes):
                    progress = ((i + 1) / len(changes)) * 100
                    self.frame.after(0, lambda p=progress: self.progress_var.set(p))
            
            # Update status
            status_msg = f"Changes applied: {success_count} successful, {error_count} errors."
            self.frame.after(0, lambda: self.status_var.set(status_msg))
            self.frame.after(0, lambda: self.progress_var.set(100))
            self.frame.after(0, lambda: self.main_app.update_status(status_msg))
            self.frame.after(0, lambda: self.main_app.operation_completed())
            
        except Exception as e:
            self.frame.after(0, lambda: messagebox.showerror("Error", f"Failed to apply changes: {str(e)}"))
            self.frame.after(0, lambda: self.status_var.set("Failed to apply changes."))
            self.frame.after(0, lambda: self.main_app.operation_completed())
    
    def start_operation(self):
        """Start the analysis operation."""
        self.analyze_files()
    
    def cancel_operation(self):
        """Cancel current operation."""
        # Filename matcher operations are typically quick, so no cancellation needed
        pass
    
    def refresh(self):
        """Refresh the tab."""
        self.status_var.set("Ready")
        self.progress_var.set(0)
    
    def reset(self):
        """Reset tab to default state."""
        self.source_var.set("")
        self.ref_var.set("")
        self.confidence_var.set(0.2)
        self.status_var.set("Ready")
        self.progress_var.set(0)
        self.apply_button.config(state='disabled')
        self.reset_button.config(state='disabled')
        
        # Clear tree
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        self.matches = []
        self.source_folder = ""
        self.reference_folder = ""
    
    def reset_matches(self):
        """Reset the file matches list and clear the display."""
        # Clear matches list
        self.matches = []
        
        # Clear the tree display
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Reset UI elements
        self.status_var.set("Matches cleared. Ready for new analysis.")
        self.progress_var.set(0)
        self.apply_button.config(state='disabled')
        self.reset_button.config(state='disabled')
        
        # Update main app status
        self.main_app.update_status("File matches have been reset.")
    
    def load_config(self, config: dict):
        """Load configuration for this tab."""
        if 'source_folder' in config:
            self.source_var.set(config['source_folder'])
            self.source_folder = config['source_folder']
        if 'reference_folder' in config:
            self.ref_var.set(config['reference_folder'])
            self.reference_folder = config['reference_folder']
        if 'confidence_threshold' in config:
            self.confidence_var.set(config['confidence_threshold'])
    
    def get_config(self) -> dict:
        """Get current configuration for this tab."""
        return {
            'source_folder': self.source_folder,
            'reference_folder': self.reference_folder,
            'confidence_threshold': self.confidence_var.get()
        }


