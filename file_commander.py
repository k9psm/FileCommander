#!/usr/bin/env python3
"""
File Commander - Unified File Management Application
A comprehensive tool that integrates Filename Matcher, File Mover, and WEBP to JPG Converter
into a single application with a tabbed interface.
"""

import os
import sys
import json
import logging
import threading
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, filedialog
import argparse

# Import the individual application modules
from filename_matcher_tab import FilenameMatcherTab
from file_mover_tab import FileMoverTab
from webp_converter_tab import WEBPConverterTab
from video_renamer_tab import VideoRenamerTab

# Import web interface
from web_interface import create_web_interface


class FileCommanderApp:
    """Main application class for File Commander."""
    
    def __init__(self, root):
        self.root = root
        self.root.title("File Commander v1.0")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 700)
        
        # Application state
        self.config_file = Path.home() / '.file_commander_config.json'
        self.is_operation_running = False
        self.current_operation = None
        
        # Web interface
        self.web_interface = None
        self.web_interface_enabled = False
        
        # Setup logging
        self.setup_logging()
        
        # Create GUI
        self.create_widgets()
        self.setup_layout()
        self.load_config()
        
        # Center window
        self.center_window()
        
        # Setup window close handler
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def setup_logging(self):
        """Setup unified logging system."""
        self.logger = logging.getLogger('FileCommander')
        self.logger.setLevel(logging.DEBUG)
        
        # Clear existing handlers
        for handler in self.logger.handlers[:]:
            self.logger.removeHandler(handler)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%H:%M:%S'
        )
        console_handler.setFormatter(console_formatter)
        self.logger.addHandler(console_handler)
        
        # File handler
        log_file = Path.home() / '.file_commander.log'
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_formatter)
        self.logger.addHandler(file_handler)
    
    def create_widgets(self):
        """Create all GUI widgets."""
        # Main frame
        self.main_frame = ttk.Frame(self.root)
        
        # Create menu bar
        self.create_menu()
        
        # Create toolbar
        self.create_toolbar()
        
        # Create notebook for tabs
        self.notebook = ttk.Notebook(self.main_frame)
        
        # Create tabs
        self.filename_matcher_tab = FilenameMatcherTab(self.notebook, self)
        self.file_mover_tab = FileMoverTab(self.notebook, self)
        self.webp_converter_tab = WEBPConverterTab(self.notebook, self)
        self.video_renamer_tab = VideoRenamerTab(self.notebook, self)
        
        # Add tabs to notebook
        self.notebook.add(self.filename_matcher_tab.frame, text="Filename Matcher")
        self.notebook.add(self.file_mover_tab.frame, text="File Mover")
        self.notebook.add(self.webp_converter_tab.frame, text="WEBP Converter")
        self.notebook.add(self.video_renamer_tab.frame, text="Video Renamer")
        
        # Create status bar
        self.create_status_bar()
        
        # Create log viewer
        self.create_log_viewer()
    
    def create_menu(self):
        """Create menu bar."""
        self.menubar = tk.Menu(self.root)
        self.root.config(menu=self.menubar)
        
        # File menu
        self.file_menu = tk.Menu(self.menubar, tearoff=0)
        self.menubar.add_cascade(label="File", menu=self.file_menu)
        self.file_menu.add_command(label="New", command=self.new_config)
        self.file_menu.add_command(label="Open Configuration", command=self.open_config)
        self.file_menu.add_command(label="Save Configuration", command=self.save_config)
        self.file_menu.add_command(label="Save As...", command=self.save_config_as)
        self.file_menu.add_separator()
        self.file_menu.add_command(label="Recent Files", state='disabled')
        self.file_menu.add_separator()
        self.file_menu.add_command(label="Exit", command=self.on_closing)
        
        # Edit menu
        self.edit_menu = tk.Menu(self.menubar, tearoff=0)
        self.menubar.add_cascade(label="Edit", menu=self.edit_menu)
        self.edit_menu.add_command(label="Undo", state='disabled')
        self.edit_menu.add_command(label="Redo", state='disabled')
        self.edit_menu.add_separator()
        self.edit_menu.add_command(label="Cut", state='disabled')
        self.edit_menu.add_command(label="Copy", state='disabled')
        self.edit_menu.add_command(label="Paste", state='disabled')
        self.edit_menu.add_separator()
        self.edit_menu.add_command(label="Select All", state='disabled')
        self.edit_menu.add_command(label="Find", state='disabled')
        
        # View menu
        self.view_menu = tk.Menu(self.menubar, tearoff=0)
        self.menubar.add_cascade(label="View", menu=self.view_menu)
        self.view_menu.add_command(label="Show Status Bar", command=self.toggle_status_bar)
        self.view_menu.add_command(label="Show Log Viewer", command=self.toggle_log_viewer)
        self.view_menu.add_separator()
        self.view_menu.add_command(label="Refresh", command=self.refresh_current_tab)
        self.view_menu.add_command(label="Zoom In", command=self.zoom_in)
        self.view_menu.add_command(label="Zoom Out", command=self.zoom_out)
        
        # Tools menu
        self.tools_menu = tk.Menu(self.menubar, tearoff=0)
        self.menubar.add_cascade(label="Tools", menu=self.tools_menu)
        self.tools_menu.add_command(label="Options", command=self.show_options)
        self.tools_menu.add_command(label="Preferences", command=self.show_preferences)
        self.tools_menu.add_separator()
        self.tools_menu.add_command(label="Web Interface", command=self.toggle_web_interface)
        self.tools_menu.add_separator()
        self.tools_menu.add_command(label="Clear Logs", command=self.clear_logs)
        self.tools_menu.add_command(label="Export Logs", command=self.export_logs)
        
        # Help menu
        self.help_menu = tk.Menu(self.menubar, tearoff=0)
        self.menubar.add_cascade(label="Help", menu=self.help_menu)
        self.help_menu.add_command(label="About", command=self.show_about)
        self.help_menu.add_command(label="User Guide", command=self.show_user_guide)
        self.help_menu.add_command(label="Check for Updates", command=self.check_updates)
        self.help_menu.add_command(label="Report Issue", command=self.report_issue)
    
    def create_toolbar(self):
        """Create toolbar."""
        self.toolbar = ttk.Frame(self.main_frame)
        
        # Toolbar buttons
        self.new_btn = ttk.Button(self.toolbar, text="New", command=self.new_config)
        self.open_btn = ttk.Button(self.toolbar, text="Open", command=self.open_config)
        self.save_btn = ttk.Button(self.toolbar, text="Save", command=self.save_config)
        
        # Separator
        ttk.Separator(self.toolbar, orient='vertical').pack(side=tk.LEFT, padx=5)
        
        # Tab navigation
        self.prev_tab_btn = ttk.Button(self.toolbar, text="◀", command=self.prev_tab)
        self.next_tab_btn = ttk.Button(self.toolbar, text="▶", command=self.next_tab)
        
        # Separator
        ttk.Separator(self.toolbar, orient='vertical').pack(side=tk.LEFT, padx=5)
        
        # Operation controls
        self.start_btn = ttk.Button(self.toolbar, text="Start", command=self.start_operation, state='disabled')
        self.cancel_btn = ttk.Button(self.toolbar, text="Cancel", command=self.cancel_operation, state='disabled')
        
        # Pack toolbar buttons
        self.new_btn.pack(side=tk.LEFT, padx=2)
        self.open_btn.pack(side=tk.LEFT, padx=2)
        self.save_btn.pack(side=tk.LEFT, padx=2)
        self.prev_tab_btn.pack(side=tk.LEFT, padx=2)
        self.next_tab_btn.pack(side=tk.LEFT, padx=2)
        self.start_btn.pack(side=tk.LEFT, padx=2)
        self.cancel_btn.pack(side=tk.LEFT, padx=2)
    
    def create_status_bar(self):
        """Create status bar."""
        self.status_frame = ttk.Frame(self.main_frame)
        
        # Status text
        self.status_var = tk.StringVar(value="Ready")
        self.status_label = ttk.Label(self.status_frame, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        
        # Progress bar
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(self.status_frame, variable=self.progress_var, mode='determinate')
        
        # Pack status bar
        self.status_label.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.progress_bar.pack(side=tk.RIGHT, padx=(5, 0))
    
    def create_log_viewer(self):
        """Create log viewer."""
        self.log_frame = ttk.LabelFrame(self.main_frame, text="Operation Log", padding="5")
        
        # Log text widget
        self.log_text = scrolledtext.ScrolledText(self.log_frame, height=8, state=tk.DISABLED)
        
        # Log controls
        self.log_controls = ttk.Frame(self.log_frame)
        self.clear_log_btn = ttk.Button(self.log_controls, text="Clear", command=self.clear_log)
        self.export_log_btn = ttk.Button(self.log_controls, text="Export", command=self.export_log)
        self.auto_scroll_var = tk.BooleanVar(value=True)
        self.auto_scroll_check = ttk.Checkbutton(self.log_controls, text="Auto-scroll", variable=self.auto_scroll_var)
        
        # Pack log controls
        self.clear_log_btn.pack(side=tk.LEFT, padx=(0, 5))
        self.export_log_btn.pack(side=tk.LEFT, padx=(0, 5))
        self.auto_scroll_check.pack(side=tk.LEFT, padx=(0, 5))
        
        # Pack log viewer
        self.log_text.pack(fill=tk.BOTH, expand=True)
        self.log_controls.pack(fill=tk.X, pady=(5, 0))
        
        # Setup log handler
        self.setup_log_handler()
    
    def setup_log_handler(self):
        """Setup log handler for GUI display."""
        class GUILogHandler(logging.Handler):
            def __init__(self, text_widget, auto_scroll_var):
                super().__init__()
                self.text_widget = text_widget
                self.auto_scroll_var = auto_scroll_var
            
            def emit(self, record):
                msg = self.format(record)
                def append():
                    self.text_widget.config(state=tk.NORMAL)
                    self.text_widget.insert(tk.END, msg + '\n')
                    if self.auto_scroll_var.get():
                        self.text_widget.see(tk.END)
                    self.text_widget.config(state=tk.DISABLED)
                self.text_widget.after(0, append)
        
        gui_handler = GUILogHandler(self.log_text, self.auto_scroll_var)
        gui_handler.setLevel(logging.INFO)
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        gui_handler.setFormatter(formatter)
        self.logger.addHandler(gui_handler)
    
    def setup_layout(self):
        """Setup widget layout."""
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        self.main_frame.columnconfigure(0, weight=1)
        self.main_frame.rowconfigure(1, weight=1)
        
        # Pack main components
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.toolbar.pack(fill=tk.X, pady=(0, 5))
        self.notebook.pack(fill=tk.BOTH, expand=True, pady=(0, 5))
        self.status_frame.pack(fill=tk.X, pady=(0, 5))
        self.log_frame.pack(fill=tk.BOTH, expand=True)
    
    def center_window(self):
        """Center the window on screen."""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
    
    def get_current_tab(self):
        """Get the currently active tab."""
        current_tab = self.notebook.select()
        if current_tab == self.filename_matcher_tab.frame:
            return self.filename_matcher_tab
        elif current_tab == self.file_mover_tab.frame:
            return self.file_mover_tab
        elif current_tab == self.webp_converter_tab.frame:
            return self.webp_converter_tab
        return None
    
    def update_status(self, message: str):
        """Update status bar message."""
        self.status_var.set(message)
        self.logger.info(message)
        
        # Broadcast status update to web interface
        if self.web_interface:
            self.web_interface.broadcast_status_update()
    
    def update_progress(self, value: float):
        """Update progress bar."""
        self.progress_var.set(value)
        
        # Broadcast status update to web interface
        if self.web_interface:
            self.web_interface.broadcast_status_update()
    
    def start_operation(self):
        """Start operation in current tab."""
        current_tab = self.get_current_tab()
        if current_tab and hasattr(current_tab, 'start_operation'):
            self.is_operation_running = True
            self.start_btn.config(state='disabled')
            self.cancel_btn.config(state='normal')
            self.current_operation = current_tab
            current_tab.start_operation()
    
    def cancel_operation(self):
        """Cancel current operation."""
        if self.current_operation and hasattr(self.current_operation, 'cancel_operation'):
            self.current_operation.cancel_operation()
        self.operation_completed()
    
    def operation_completed(self):
        """Called when operation is completed."""
        self.is_operation_running = False
        self.start_btn.config(state='normal')
        self.cancel_btn.config(state='disabled')
        self.current_operation = None
        self.update_progress(0)
        self.update_status("Ready")
        
        # Broadcast status update to web interface
        if self.web_interface:
            self.web_interface.broadcast_status_update()
    
    def prev_tab(self):
        """Switch to previous tab."""
        current = self.notebook.index(self.notebook.select())
        if current > 0:
            self.notebook.select(current - 1)
    
    def next_tab(self):
        """Switch to next tab."""
        current = self.notebook.index(self.notebook.select())
        if current < self.notebook.index("end") - 1:
            self.notebook.select(current + 1)
    
    def refresh_current_tab(self):
        """Refresh current tab."""
        current_tab = self.get_current_tab()
        if current_tab and hasattr(current_tab, 'refresh'):
            current_tab.refresh()
    
    def zoom_in(self):
        """Zoom in (placeholder)."""
        self.update_status("Zoom in not implemented")
    
    def zoom_out(self):
        """Zoom out (placeholder)."""
        self.update_status("Zoom out not implemented")
    
    def toggle_status_bar(self):
        """Toggle status bar visibility."""
        if self.status_frame.winfo_viewable():
            self.status_frame.pack_forget()
        else:
            self.status_frame.pack(fill=tk.X, pady=(0, 5))
    
    def toggle_log_viewer(self):
        """Toggle log viewer visibility."""
        if self.log_frame.winfo_viewable():
            self.log_frame.pack_forget()
        else:
            self.log_frame.pack(fill=tk.BOTH, expand=True)
    
    def clear_log(self):
        """Clear log viewer."""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)
    
    def export_log(self):
        """Export log to file."""
        file_path = filedialog.asksaveasfilename(
            title="Export Log",
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(self.log_text.get(1.0, tk.END))
                self.update_status(f"Log exported to {file_path}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to export log: {e}")
    
    def clear_logs(self):
        """Clear all logs."""
        self.clear_log()
        self.update_status("Logs cleared")
    
    def export_logs(self):
        """Export all logs."""
        self.export_log()
    
    def new_config(self):
        """Create new configuration."""
        if messagebox.askyesno("New Configuration", "Create new configuration? Current settings will be lost."):
            self.reset_all_tabs()
            self.update_status("New configuration created")
    
    def open_config(self):
        """Open configuration file."""
        file_path = filedialog.askopenfilename(
            title="Open Configuration",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                self.load_config_data(config)
                self.update_status(f"Configuration loaded from {file_path}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load configuration: {e}")
    
    def save_config(self):
        """Save current configuration."""
        try:
            config = self.get_config_data()
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2)
            self.update_status("Configuration saved")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save configuration: {e}")
    
    def save_config_as(self):
        """Save configuration as new file."""
        file_path = filedialog.asksaveasfilename(
            title="Save Configuration As",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if file_path:
            try:
                config = self.get_config_data()
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(config, f, indent=2)
                self.update_status(f"Configuration saved to {file_path}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save configuration: {e}")
    
    def load_config(self):
        """Load configuration from file."""
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                self.load_config_data(config)
            except Exception as e:
                self.logger.warning(f"Failed to load config: {e}")
    
    def load_config_data(self, config: Dict[str, Any]):
        """Load configuration data into tabs."""
        # Load window state
        if 'window' in config:
            window_config = config['window']
            if 'geometry' in window_config:
                self.root.geometry(window_config['geometry'])
            if 'state' in window_config and window_config['state'] == 'maximized':
                self.root.state('zoomed')
        
        # Load tab configurations
        if 'filename_matcher' in config:
            self.filename_matcher_tab.load_config(config['filename_matcher'])
        if 'file_mover' in config:
            self.file_mover_tab.load_config(config['file_mover'])
        if 'webp_converter' in config:
            self.webp_converter_tab.load_config(config['webp_converter'])
    
    def get_config_data(self) -> Dict[str, Any]:
        """Get current configuration data."""
        config = {
            'version': '1.0',
            'last_saved': datetime.now().isoformat(),
            'window': {
                'geometry': self.root.geometry(),
                'state': 'maximized' if self.root.state() == 'zoomed' else 'normal'
            },
            'filename_matcher': self.filename_matcher_tab.get_config(),
            'file_mover': self.file_mover_tab.get_config(),
            'webp_converter': self.webp_converter_tab.get_config()
        }
        return config
    
    def reset_all_tabs(self):
        """Reset all tabs to default state."""
        self.filename_matcher_tab.reset()
        self.file_mover_tab.reset()
        self.webp_converter_tab.reset()
    
    def show_options(self):
        """Show options dialog (placeholder)."""
        messagebox.showinfo("Options", "Options dialog not implemented yet")
    
    def show_preferences(self):
        """Show preferences dialog (placeholder)."""
        messagebox.showinfo("Preferences", "Preferences dialog not implemented yet")
    
    def toggle_web_interface(self):
        """Toggle web interface on/off."""
        if not self.web_interface_enabled:
            self.start_web_interface()
        else:
            self.stop_web_interface()
    
    def start_web_interface(self):
        """Start the web interface."""
        try:
            if not self.web_interface:
                self.web_interface = create_web_interface(self)
            
            self.web_interface.start_server()
            self.web_interface_enabled = True
            
            # Update menu item
            self.tools_menu.entryconfig("Web Interface", label="Stop Web Interface")
            
            self.update_status("Web interface started")
            messagebox.showinfo(
                "Web Interface Started",
                f"Web interface is now running on:\n"
                f"http://localhost:5000\n\n"
                f"Access from other devices on your network using your computer's IP address."
            )
        except Exception as e:
            self.logger.error(f"Failed to start web interface: {e}")
            messagebox.showerror("Error", f"Failed to start web interface: {e}")
    
    def stop_web_interface(self):
        """Stop the web interface."""
        try:
            if self.web_interface:
                self.web_interface.stop_server()
                self.web_interface_enabled = False
                
                # Update menu item
                self.tools_menu.entryconfig("Web Interface", label="Web Interface")
                
                self.update_status("Web interface stopped")
                messagebox.showinfo("Web Interface", "Web interface has been stopped.")
        except Exception as e:
            self.logger.error(f"Failed to stop web interface: {e}")
            messagebox.showerror("Error", f"Failed to stop web interface: {e}")
    
    def show_about(self):
        """Show about dialog."""
        about_text = """File Commander v1.0

A unified file management application that combines:
• Filename Matcher - Smart file matching and renaming
• File Mover - Recursive file copying with exclusion rules
• WEBP to JPG Converter - Batch image conversion

Built with Python and tkinter.
All rights reserved."""
        
        messagebox.showinfo("About File Commander", about_text)
    
    def show_user_guide(self):
        """Show user guide (placeholder)."""
        messagebox.showinfo("User Guide", "User guide not implemented yet")
    
    def check_updates(self):
        """Check for updates (placeholder)."""
        messagebox.showinfo("Check for Updates", "Update check not implemented yet")
    
    def report_issue(self):
        """Report issue (placeholder)."""
        messagebox.showinfo("Report Issue", "Issue reporting not implemented yet")
    
    def on_closing(self):
        """Handle application closing."""
        if self.is_operation_running:
            if messagebox.askokcancel("Quit", "Operation is running. Do you want to cancel and quit?"):
                self.cancel_operation()
                self.save_config()
                self.cleanup()
                self.root.destroy()
        else:
            self.save_config()
            self.cleanup()
            self.root.destroy()
    
    def cleanup(self):
        """Cleanup resources before closing."""
        # Stop web interface if running
        if self.web_interface_enabled and self.web_interface:
            try:
                self.web_interface.stop_server()
            except Exception as e:
                self.logger.error(f"Error stopping web interface: {e}")
    
    def run(self):
        """Run the application."""
        self.root.mainloop()


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description='File Commander - Unified File Management')
    parser.add_argument('--gui', action='store_true', help='Launch GUI interface (default)')
    parser.add_argument('--version', action='version', version='File Commander v1.0')
    
    args = parser.parse_args()
    
    # Create and run application
    root = tk.Tk()
    app = FileCommanderApp(root)
    app.run()


if __name__ == '__main__':
    main()

