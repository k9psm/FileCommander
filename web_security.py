#!/usr/bin/env python3
"""
Web Security Module for File Commander
Provides basic security features for the web interface.
"""

import os
import hashlib
import secrets
import ipaddress
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import logging


class WebSecurityManager:
    """Manages security features for the web interface."""
    
    def __init__(self):
        self.logger = logging.getLogger('FileCommander.WebSecurity')
        self.allowed_ips = set()
        self.blocked_ips = set()
        self.access_tokens = {}
        self.rate_limits = {}
        self.max_requests_per_minute = 60
        self.token_expiry_hours = 24
        
        # Load security configuration
        self.load_security_config()
    
    def load_security_config(self):
        """Load security configuration from file."""
        config_file = os.path.expanduser('~/.file_commander_web_security.json')
        
        if os.path.exists(config_file):
            try:
                import json
                with open(config_file, 'r') as f:
                    config = json.load(f)
                
                self.allowed_ips = set(config.get('allowed_ips', []))
                self.blocked_ips = set(config.get('blocked_ips', []))
                self.max_requests_per_minute = config.get('max_requests_per_minute', 60)
                self.token_expiry_hours = config.get('token_expiry_hours', 24)
                
                self.logger.info("Security configuration loaded")
            except Exception as e:
                self.logger.error(f"Error loading security config: {e}")
    
    def save_security_config(self):
        """Save security configuration to file."""
        config_file = os.path.expanduser('~/.file_commander_web_security.json')
        
        try:
            import json
            config = {
                'allowed_ips': list(self.allowed_ips),
                'blocked_ips': list(self.blocked_ips),
                'max_requests_per_minute': self.max_requests_per_minute,
                'token_expiry_hours': self.token_expiry_hours,
                'last_updated': datetime.now().isoformat()
            }
            
            with open(config_file, 'w') as f:
                json.dump(config, f, indent=2)
            
            self.logger.info("Security configuration saved")
        except Exception as e:
            self.logger.error(f"Error saving security config: {e}")
    
    def is_ip_allowed(self, ip_address: str) -> bool:
        """Check if an IP address is allowed to access the web interface."""
        try:
            # Parse IP address
            ip = ipaddress.ip_address(ip_address)
            
            # Check if explicitly blocked
            if ip_address in self.blocked_ips:
                self.logger.warning(f"Blocked IP attempted access: {ip_address}")
                return False
            
            # Check if explicitly allowed
            if ip_address in self.allowed_ips:
                return True
            
            # Check if in allowed network ranges
            for allowed_ip in self.allowed_ips:
                try:
                    if '/' in allowed_ip:  # CIDR notation
                        network = ipaddress.ip_network(allowed_ip, strict=False)
                        if ip in network:
                            return True
                    elif allowed_ip == ip_address:
                        return True
                except Exception as e:
                    self.logger.error(f"Error checking IP range {allowed_ip}: {e}")
            
            # Default: allow localhost and private networks
            if self.is_local_or_private_ip(ip):
                return True
            
            # Block everything else
            self.logger.warning(f"External IP attempted access: {ip_address}")
            return False
            
        except Exception as e:
            self.logger.error(f"Error validating IP {ip_address}: {e}")
            return False
    
    def is_local_or_private_ip(self, ip: ipaddress.IPv4Address) -> bool:
        """Check if IP is localhost or private network."""
        return (
            ip.is_loopback or
            ip.is_private or
            ip.is_link_local or
            str(ip).startswith('127.') or
            str(ip).startswith('169.254.')
        )
    
    def add_allowed_ip(self, ip_address: str):
        """Add an IP address to the allowed list."""
        try:
            # Validate IP address
            ipaddress.ip_address(ip_address)
            self.allowed_ips.add(ip_address)
            self.save_security_config()
            self.logger.info(f"Added allowed IP: {ip_address}")
        except Exception as e:
            self.logger.error(f"Error adding allowed IP {ip_address}: {e}")
            raise
    
    def add_blocked_ip(self, ip_address: str):
        """Add an IP address to the blocked list."""
        try:
            # Validate IP address
            ipaddress.ip_address(ip_address)
            self.blocked_ips.add(ip_address)
            self.save_security_config()
            self.logger.info(f"Added blocked IP: {ip_address}")
        except Exception as e:
            self.logger.error(f"Error adding blocked IP {ip_address}: {e}")
            raise
    
    def remove_allowed_ip(self, ip_address: str):
        """Remove an IP address from the allowed list."""
        self.allowed_ips.discard(ip_address)
        self.save_security_config()
        self.logger.info(f"Removed allowed IP: {ip_address}")
    
    def remove_blocked_ip(self, ip_address: str):
        """Remove an IP address from the blocked list."""
        self.blocked_ips.discard(ip_address)
        self.save_security_config()
        self.logger.info(f"Removed blocked IP: {ip_address}")
    
    def generate_access_token(self, ip_address: str) -> str:
        """Generate a secure access token for an IP address."""
        token = secrets.token_urlsafe(32)
        expiry = datetime.now() + timedelta(hours=self.token_expiry_hours)
        
        self.access_tokens[token] = {
            'ip_address': ip_address,
            'created': datetime.now(),
            'expires': expiry,
            'last_used': datetime.now()
        }
        
        self.logger.info(f"Generated access token for {ip_address}")
        return token
    
    def validate_access_token(self, token: str, ip_address: str) -> bool:
        """Validate an access token."""
        if token not in self.access_tokens:
            return False
        
        token_data = self.access_tokens[token]
        
        # Check if token has expired
        if datetime.now() > token_data['expires']:
            del self.access_tokens[token]
            return False
        
        # Check if IP matches
        if token_data['ip_address'] != ip_address:
            return False
        
        # Update last used time
        token_data['last_used'] = datetime.now()
        return True
    
    def check_rate_limit(self, ip_address: str) -> bool:
        """Check if IP address is within rate limits."""
        now = datetime.now()
        minute_key = now.strftime('%Y-%m-%d-%H-%M')
        
        if minute_key not in self.rate_limits:
            self.rate_limits[minute_key] = {}
        
        if ip_address not in self.rate_limits[minute_key]:
            self.rate_limits[minute_key][ip_address] = 0
        
        self.rate_limits[minute_key][ip_address] += 1
        
        # Clean up old rate limit data
        self.cleanup_rate_limits()
        
        return self.rate_limits[minute_key][ip_address] <= self.max_requests_per_minute
    
    def cleanup_rate_limits(self):
        """Clean up old rate limit data."""
        now = datetime.now()
        cutoff = now - timedelta(minutes=5)
        cutoff_key = cutoff.strftime('%Y-%m-%d-%H-%M')
        
        # Remove old rate limit entries
        keys_to_remove = []
        for key in self.rate_limits:
            if key < cutoff_key:
                keys_to_remove.append(key)
        
        for key in keys_to_remove:
            del self.rate_limits[key]
        
        # Clean up expired tokens
        expired_tokens = []
        for token, data in self.access_tokens.items():
            if datetime.now() > data['expires']:
                expired_tokens.append(token)
        
        for token in expired_tokens:
            del self.access_tokens[token]
    
    def get_security_status(self) -> Dict[str, Any]:
        """Get current security status."""
        return {
            'allowed_ips': list(self.allowed_ips),
            'blocked_ips': list(self.blocked_ips),
            'active_tokens': len(self.access_tokens),
            'rate_limit': self.max_requests_per_minute,
            'token_expiry_hours': self.token_expiry_hours,
            'last_cleanup': datetime.now().isoformat()
        }
    
    def log_access_attempt(self, ip_address: str, success: bool, endpoint: str = None):
        """Log an access attempt."""
        status = "ALLOWED" if success else "BLOCKED"
        endpoint_info = f" to {endpoint}" if endpoint else ""
        self.logger.info(f"Access {status}: {ip_address}{endpoint_info}")


class NetworkDiscovery:
    """Handles network discovery for the web interface."""
    
    def __init__(self):
        self.logger = logging.getLogger('FileCommander.NetworkDiscovery')
    
    def get_local_network_info(self) -> Dict[str, Any]:
        """Get information about the local network."""
        import socket
        import psutil
        
        network_info = {
            'hostname': socket.gethostname(),
            'interfaces': [],
            'local_ips': [],
            'gateway': None,
            'network_range': None
        }
        
        try:
            # Get network interfaces
            interfaces = psutil.net_if_addrs()
            for interface, addresses in interfaces.items():
                interface_info = {
                    'name': interface,
                    'addresses': []
                }
                
                for addr in addresses:
                    if addr.family == socket.AF_INET:  # IPv4
                        addr_info = {
                            'address': addr.address,
                            'netmask': addr.netmask,
                            'broadcast': addr.broadcast
                        }
                        interface_info['addresses'].append(addr_info)
                        
                        # Add to local IPs if not loopback
                        if not addr.address.startswith('127.'):
                            network_info['local_ips'].append(addr.address)
                
                if interface_info['addresses']:
                    network_info['interfaces'].append(interface_info)
            
            # Try to get gateway (simplified)
            try:
                # This is a simplified approach - in practice you'd use netstat or similar
                network_info['gateway'] = '192.168.1.1'  # Common default
            except:
                pass
            
            # Determine network range
            if network_info['local_ips']:
                main_ip = network_info['local_ips'][0]
                if main_ip.startswith('192.168.'):
                    network_info['network_range'] = '192.168.0.0/16'
                elif main_ip.startswith('10.'):
                    network_info['network_range'] = '10.0.0.0/8'
                elif main_ip.startswith('172.'):
                    network_info['network_range'] = '172.16.0.0/12'
            
        except Exception as e:
            self.logger.error(f"Error getting network info: {e}")
        
        return network_info
    
    def generate_network_access_urls(self, port: int = 5000) -> List[str]:
        """Generate URLs for accessing the web interface from the network."""
        urls = []
        network_info = self.get_local_network_info()
        
        # Add localhost
        urls.append(f"http://localhost:{port}")
        
        # Add local IPs
        for ip in network_info['local_ips']:
            urls.append(f"http://{ip}:{port}")
        
        return urls
    
    def suggest_firewall_rules(self, port: int = 5000) -> List[str]:
        """Suggest firewall rules for allowing access to the web interface."""
        rules = []
        network_info = self.get_local_network_info()
        
        if network_info['network_range']:
            rules.extend([
                f"# Windows Firewall (Run as Administrator)",
                f"netsh advfirewall firewall add rule name=\"File Commander Web Interface\" dir=in action=allow protocol=TCP localport={port}",
                f"",
                f"# Linux iptables",
                f"iptables -A INPUT -p tcp --dport {port} -j ACCEPT",
                f"",
                f"# Allow access from local network only:",
                f"iptables -A INPUT -p tcp --dport {port} -s {network_info['network_range']} -j ACCEPT",
                f"iptables -A INPUT -p tcp --dport {port} -j DROP",
            ])
        
        return rules


# Security decorator for Flask routes
def require_security(security_manager: WebSecurityManager):
    """Decorator to add security checks to Flask routes."""
    from functools import wraps
    from flask import request, jsonify
    
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Get client IP
            client_ip = request.environ.get('HTTP_X_FORWARDED_FOR', request.remote_addr)
            if ',' in client_ip:
                client_ip = client_ip.split(',')[0].strip()
            
            # Check IP access
            if not security_manager.is_ip_allowed(client_ip):
                security_manager.log_access_attempt(client_ip, False, request.endpoint)
                return jsonify({'error': 'Access denied'}), 403
            
            # Check rate limit
            if not security_manager.check_rate_limit(client_ip):
                security_manager.log_access_attempt(client_ip, False, request.endpoint)
                return jsonify({'error': 'Rate limit exceeded'}), 429
            
            # Log successful access
            security_manager.log_access_attempt(client_ip, True, request.endpoint)
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator
