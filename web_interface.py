#!/usr/bin/env python3
"""
Web Interface for File Commander
Provides HTTP monitoring and control interface for local network access.
"""

import os
import json
import threading
import logging
import socket
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, List
from flask import Flask, render_template, jsonify, request, send_from_directory
from flask_socketio import SocketIO, emit
import psutil

# Import security modules
from web_security import WebSecurityManager, NetworkDiscovery, require_security

class FileCommanderWebInterface:
    """Web interface for File Commander monitoring and control."""
    
    def __init__(self, file_commander_app, host='0.0.0.0', port=5000):
        self.file_commander = file_commander_app
        self.host = host
        self.port = port
        self.app = Flask(__name__, 
                        template_folder='templates',
                        static_folder='static')
        self.app.config['SECRET_KEY'] = 'file_commander_secret_key_2024'
        self.socketio = SocketIO(self.app, cors_allowed_origins="*")
        
        # Application state
        self.is_running = False
        self.server_thread = None
        self.start_time = None
        self.operations_history = []
        
        # Security and network discovery
        self.security_manager = WebSecurityManager()
        self.network_discovery = NetworkDiscovery()
        
        # Setup logging
        self.logger = logging.getLogger('FileCommander.WebInterface')
        
        # Setup routes
        self.setup_routes()
        self.setup_socket_events()
    
    def setup_routes(self):
        """Setup Flask routes."""
        
        @self.app.route('/')
        def index():
            """Main dashboard page."""
            return render_template('dashboard.html')
        
        @self.app.route('/api/status')
        @require_security(self.security_manager)
        def api_status():
            """Get application status."""
            return jsonify(self.get_status())
        
        @self.app.route('/api/tabs')
        def api_tabs():
            """Get current tab information."""
            return jsonify(self.get_tabs_info())
        
        @self.app.route('/api/operations')
        def api_operations():
            """Get operations history."""
            return jsonify({
                'operations': self.operations_history[-50:],  # Last 50 operations
                'total': len(self.operations_history)
            })
        
        @self.app.route('/api/logs')
        def api_logs():
            """Get recent logs."""
            return jsonify(self.get_recent_logs())
        
        @self.app.route('/api/system')
        def api_system():
            """Get system information."""
            return jsonify(self.get_system_info())
        
        @self.app.route('/api/config')
        def api_config():
            """Get current configuration."""
            try:
                config = self.file_commander.get_config_data()
                return jsonify({'success': True, 'config': config})
            except Exception as e:
                return jsonify({'success': False, 'error': str(e)})
        
        @self.app.route('/api/config', methods=['POST'])
        def api_save_config():
            """Save configuration."""
            try:
                config_data = request.json
                # Here you would implement config saving logic
                return jsonify({'success': True, 'message': 'Configuration saved'})
            except Exception as e:
                return jsonify({'success': False, 'error': str(e)})
        
        @self.app.route('/api/operation/start', methods=['POST'])
        def api_start_operation():
            """Start an operation."""
            try:
                operation_data = request.json
                tab_name = operation_data.get('tab')
                
                # Get the appropriate tab
                current_tab = self.get_tab_by_name(tab_name)
                if current_tab and hasattr(current_tab, 'start_operation'):
                    # Start operation in a separate thread
                    def run_operation():
                        try:
                            current_tab.start_operation()
                            self.record_operation('started', tab_name, operation_data)
                        except Exception as e:
                            self.logger.error(f"Operation failed: {e}")
                            self.record_operation('failed', tab_name, operation_data, str(e))
                    
                    threading.Thread(target=run_operation, daemon=True).start()
                    return jsonify({'success': True, 'message': f'Operation started on {tab_name}'})
                else:
                    return jsonify({'success': False, 'error': 'Tab not found or operation not supported'})
            except Exception as e:
                return jsonify({'success': False, 'error': str(e)})
        
        @self.app.route('/api/operation/cancel', methods=['POST'])
        def api_cancel_operation():
            """Cancel current operation."""
            try:
                if self.file_commander.current_operation and hasattr(self.file_commander.current_operation, 'cancel_operation'):
                    self.file_commander.current_operation.cancel_operation()
                    self.record_operation('cancelled', 'current', {})
                    return jsonify({'success': True, 'message': 'Operation cancelled'})
                else:
                    return jsonify({'success': False, 'error': 'No operation to cancel'})
            except Exception as e:
                return jsonify({'success': False, 'error': str(e)})
        
        @self.app.route('/api/tab/<tab_name>')
        def api_tab_info(tab_name):
            """Get specific tab information."""
            tab = self.get_tab_by_name(tab_name)
            if tab:
                return jsonify(self.get_tab_details(tab))
            else:
                return jsonify({'error': 'Tab not found'}), 404
        
        @self.app.route('/api/security')
        @require_security(self.security_manager)
        def api_security():
            """Get security status."""
            return jsonify(self.security_manager.get_security_status())
        
        @self.app.route('/api/network')
        def api_network():
            """Get network information."""
            return jsonify(self.network_discovery.get_local_network_info())
    
    def setup_socket_events(self):
        """Setup SocketIO events for real-time updates."""
        
        @self.socketio.on('connect')
        def handle_connect():
            """Handle client connection."""
            self.logger.info('Web client connected')
            emit('status', self.get_status())
        
        @self.socketio.on('disconnect')
        def handle_disconnect():
            """Handle client disconnection."""
            self.logger.info('Web client disconnected')
        
        @self.socketio.on('request_update')
        def handle_update_request():
            """Handle update request from client."""
            emit('status_update', self.get_status())
            emit('tabs_update', self.get_tabs_info())
    
    def get_tab_by_name(self, tab_name: str):
        """Get tab object by name."""
        tab_mapping = {
            'filename_matcher': self.file_commander.filename_matcher_tab,
            'file_mover': self.file_commander.file_mover_tab,
            'webp_converter': self.file_commander.webp_converter_tab,
            'video_renamer': self.file_commander.video_renamer_tab
        }
        return tab_mapping.get(tab_name)
    
    def get_tabs_info(self) -> Dict[str, Any]:
        """Get information about all tabs."""
        tabs = {}
        
        # Filename Matcher Tab
        if hasattr(self.file_commander, 'filename_matcher_tab'):
            tabs['filename_matcher'] = {
                'name': 'Filename Matcher',
                'description': 'Smart file matching and renaming',
                'status': 'ready',
                'has_config': True
            }
        
        # File Mover Tab
        if hasattr(self.file_commander, 'file_mover_tab'):
            tabs['file_mover'] = {
                'name': 'File Mover',
                'description': 'Recursive file copying with exclusion rules',
                'status': 'ready',
                'has_config': True
            }
        
        # WEBP Converter Tab
        if hasattr(self.file_commander, 'webp_converter_tab'):
            tabs['webp_converter'] = {
                'name': 'WEBP Converter',
                'description': 'Batch image conversion with quality control',
                'status': 'ready',
                'has_config': True
            }
        
        # Video Renamer Tab
        if hasattr(self.file_commander, 'video_renamer_tab'):
            tabs['video_renamer'] = {
                'name': 'Video Renamer',
                'description': 'Video file renaming and organization',
                'status': 'ready',
                'has_config': True
            }
        
        return tabs
    
    def get_tab_details(self, tab) -> Dict[str, Any]:
        """Get detailed information about a specific tab."""
        details = {
            'name': getattr(tab, 'name', 'Unknown'),
            'config': {},
            'status': 'ready',
            'last_operation': None
        }
        
        # Try to get configuration if available
        if hasattr(tab, 'get_config'):
            try:
                details['config'] = tab.get_config()
            except:
                pass
        
        return details
    
    def get_status(self) -> Dict[str, Any]:
        """Get overall application status."""
        uptime = 0
        if self.start_time:
            uptime = (datetime.now() - self.start_time).total_seconds()
        
        return {
            'running': self.is_running,
            'uptime': uptime,
            'operation_running': self.file_commander.is_operation_running,
            'current_operation': self.file_commander.current_operation.__class__.__name__ if self.file_commander.current_operation else None,
            'progress': self.file_commander.progress_var.get() if hasattr(self.file_commander, 'progress_var') else 0,
            'status_message': self.file_commander.status_var.get() if hasattr(self.file_commander, 'status_var') else 'Ready',
            'memory_usage': psutil.virtual_memory().percent,
            'cpu_usage': psutil.cpu_percent(),
            'timestamp': datetime.now().isoformat()
        }
    
    def get_system_info(self) -> Dict[str, Any]:
        """Get system information."""
        try:
            return {
                'hostname': socket.gethostname(),
                'platform': os.name,
                'python_version': f"{os.sys.version_info.major}.{os.sys.version_info.minor}.{os.sys.version_info.micro}",
                'cpu_count': psutil.cpu_count(),
                'memory_total': psutil.virtual_memory().total,
                'memory_available': psutil.virtual_memory().available,
                'disk_usage': psutil.disk_usage('/').percent if os.name == 'posix' else psutil.disk_usage('C:').percent,
                'network_interfaces': list(psutil.net_if_addrs().keys())
            }
        except Exception as e:
            self.logger.error(f"Error getting system info: {e}")
            return {'error': str(e)}
    
    def get_recent_logs(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get recent log entries."""
        logs = []
        try:
            # Try to read from the GUI log widget if available
            if hasattr(self.file_commander, 'log_text'):
                log_content = self.file_commander.log_text.get(1.0, tk.END)
                log_lines = log_content.strip().split('\n')
                
                for line in log_lines[-limit:]:
                    if line.strip():
                        logs.append({
                            'timestamp': datetime.now().isoformat(),
                            'level': 'INFO',
                            'message': line.strip()
                        })
            else:
                # Fallback to reading from log file
                log_file = Path.home() / '.file_commander.log'
                if log_file.exists():
                    with open(log_file, 'r', encoding='utf-8') as f:
                        lines = f.readlines()
                        for line in lines[-limit:]:
                            if line.strip():
                                logs.append({
                                    'timestamp': datetime.now().isoformat(),
                                    'level': 'INFO',
                                    'message': line.strip()
                                })
        except Exception as e:
            self.logger.error(f"Error reading logs: {e}")
            logs.append({
                'timestamp': datetime.now().isoformat(),
                'level': 'ERROR',
                'message': f"Error reading logs: {e}"
            })
        
        return logs
    
    def record_operation(self, action: str, tab: str, data: Dict, error: str = None):
        """Record an operation in history."""
        operation = {
            'id': len(self.operations_history) + 1,
            'timestamp': datetime.now().isoformat(),
            'action': action,
            'tab': tab,
            'data': data,
            'error': error
        }
        self.operations_history.append(operation)
        
        # Emit to connected clients
        self.socketio.emit('operation_update', operation)
    
    def start_server(self):
        """Start the web server."""
        if self.is_running:
            self.logger.warning("Web server is already running")
            return
        
        try:
            self.start_time = datetime.now()
            self.is_running = True
            
            def run_server():
                self.logger.info(f"Starting web server on {self.host}:{self.port}")
                self.socketio.run(self.app, host=self.host, port=self.port, debug=False)
            
            self.server_thread = threading.Thread(target=run_server, daemon=True)
            self.server_thread.start()
            
            # Get local IP addresses and network info
            local_ips = self.get_local_ips()
            network_urls = self.network_discovery.generate_network_access_urls(self.port)
            
            self.logger.info(f"Web interface available at:")
            self.logger.info(f"  http://localhost:{self.port}")
            for url in network_urls[1:]:  # Skip localhost as it's already shown
                self.logger.info(f"  {url}")
            
            # Show network discovery info
            network_info = self.network_discovery.get_local_network_info()
            self.logger.info(f"Network information:")
            self.logger.info(f"  Hostname: {network_info['hostname']}")
            self.logger.info(f"  Network range: {network_info['network_range'] or 'Unknown'}")
            self.logger.info(f"  Local IPs: {', '.join(network_info['local_ips'])}")
            
            # Show security status
            security_status = self.security_manager.get_security_status()
            self.logger.info(f"Security status:")
            self.logger.info(f"  Allowed IPs: {len(security_status['allowed_ips'])}")
            self.logger.info(f"  Blocked IPs: {len(security_status['blocked_ips'])}")
            self.logger.info(f"  Rate limit: {security_status['rate_limit']} requests/minute")
            
        except Exception as e:
            self.logger.error(f"Failed to start web server: {e}")
            self.is_running = False
    
    def stop_server(self):
        """Stop the web server."""
        if not self.is_running:
            return
        
        self.is_running = False
        self.logger.info("Web server stopped")
    
    def get_local_ips(self) -> List[str]:
        """Get local IP addresses."""
        ips = []
        try:
            # Get the local IP address
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            s.close()
            ips.append(local_ip)
            
            # Get all network interfaces
            for interface, addrs in psutil.net_if_addrs().items():
                for addr in addrs:
                    if addr.family == socket.AF_INET and not addr.address.startswith('127.'):
                        if addr.address not in ips:
                            ips.append(addr.address)
        except Exception as e:
            self.logger.error(f"Error getting local IPs: {e}")
        
        return ips
    
    def broadcast_status_update(self):
        """Broadcast status update to all connected clients."""
        if self.is_running:
            self.socketio.emit('status_update', self.get_status())
            self.socketio.emit('tabs_update', self.get_tabs_info())


def create_web_interface(file_commander_app, host='0.0.0.0', port=5000):
    """Factory function to create web interface."""
    return FileCommanderWebInterface(file_commander_app, host, port)
