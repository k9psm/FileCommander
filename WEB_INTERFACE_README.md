# File Commander Web Interface

The File Commander Web Interface provides a modern, responsive web-based monitoring and control dashboard that allows you to monitor and manage your File Commander application from any device on your local network.

## Features

### 🖥️ Real-time Dashboard
- **Live Status Monitoring**: Real-time application status, memory usage, CPU usage, and operation progress
- **Operation History**: Track all operations with timestamps and status information
- **System Information**: View detailed system information including network interfaces and hardware specs
- **Live Logs**: Real-time log viewing with auto-scroll and export capabilities

### 🔧 Remote Control
- **Start Operations**: Initiate operations on any tab remotely
- **Cancel Operations**: Stop running operations from the web interface
- **Configuration Management**: View and manage application configuration
- **Tab Management**: Access information about all application tabs

### 🔒 Security Features
- **IP Access Control**: Allow or block specific IP addresses or network ranges
- **Rate Limiting**: Prevent abuse with configurable request rate limits
- **Access Tokens**: Secure token-based authentication (optional)
- **Network Discovery**: Automatic detection of local network interfaces

### 📱 Responsive Design
- **Mobile Friendly**: Optimized for mobile devices and tablets
- **Modern UI**: Clean, intuitive interface with dark/light theme support
- **Real-time Updates**: WebSocket-based real-time updates
- **Keyboard Shortcuts**: Quick navigation with keyboard shortcuts

## Getting Started

### 1. Start the Web Interface

1. **Launch File Commander** as you normally would
2. **Go to Tools → Web Interface** in the menu bar
3. **Click "Web Interface"** to start the server
4. **Note the URLs** displayed in the dialog and console

### 2. Access the Web Interface

Open your web browser and navigate to one of the displayed URLs:

- **Local access**: `http://localhost:5000`
- **Network access**: `http://[YOUR_IP]:5000` (e.g., `http://192.168.1.100:5000`)

### 3. Using the Dashboard

#### Navigation
- **Overview**: Main dashboard with status cards and quick actions
- **Tabs**: View and manage application tabs
- **Operations**: Operation history and status
- **Logs**: Real-time application logs
- **System**: System information and network details

#### Keyboard Shortcuts
- **Ctrl+1**: Switch to Overview
- **Ctrl+2**: Switch to Tabs
- **Ctrl+3**: Switch to Operations
- **Ctrl+4**: Switch to Logs
- **Ctrl+5**: Switch to System
- **Ctrl+R**: Refresh current section

## Security Configuration

### Default Security Settings

By default, the web interface allows access from:
- **Localhost** (127.0.0.1)
- **Private networks** (192.168.x.x, 10.x.x.x, 172.16-31.x.x)
- **Link-local addresses** (169.254.x.x)

### Configuring Access Control

The security configuration is stored in `~/.file_commander_web_security.json`.

#### Adding Allowed IPs

```python
# Example: Allow specific IP
security_manager.add_allowed_ip("192.168.1.50")

# Example: Allow IP range
security_manager.add_allowed_ip("192.168.1.0/24")

# Example: Allow entire network
security_manager.add_allowed_ip("10.0.0.0/8")
```

#### Blocking IPs

```python
# Example: Block specific IP
security_manager.add_blocked_ip("192.168.1.100")
```

### Rate Limiting

Default rate limit: **60 requests per minute per IP**

This can be configured in the security settings file:
```json
{
    "max_requests_per_minute": 60,
    "token_expiry_hours": 24
}
```

## Network Discovery

The web interface automatically detects your local network configuration and provides:

- **Hostname**: Your computer's hostname
- **Local IPs**: All available local IP addresses
- **Network Interfaces**: Detailed network interface information
- **Network Range**: Detected network range (CIDR notation)
- **Access URLs**: Direct URLs for accessing from other devices

### Firewall Configuration

If you need to configure firewall rules, the system can suggest appropriate rules:

#### Windows Firewall
```cmd
netsh advfirewall firewall add rule name="File Commander Web Interface" dir=in action=allow protocol=TCP localport=5000
```

#### Linux iptables
```bash
# Allow all access
iptables -A INPUT -p tcp --dport 5000 -j ACCEPT

# Allow only local network access
iptables -A INPUT -p tcp --dport 5000 -s 192.168.1.0/24 -j ACCEPT
iptables -A INPUT -p tcp --dport 5000 -j DROP
```

## API Endpoints

The web interface provides a REST API for programmatic access:

### Status Endpoints
- `GET /api/status` - Application status and metrics
- `GET /api/tabs` - Tab information
- `GET /api/operations` - Operations history
- `GET /api/logs` - Recent logs
- `GET /api/system` - System information

### Control Endpoints
- `POST /api/operation/start` - Start an operation
- `POST /api/operation/cancel` - Cancel current operation
- `GET /api/tab/{name}` - Get specific tab details

### Security Endpoints
- `GET /api/security` - Security status (requires authentication)
- `GET /api/network` - Network information

### Configuration Endpoints
- `GET /api/config` - Get current configuration
- `POST /api/config` - Save configuration

## Troubleshooting

### Common Issues

#### 1. "Access Denied" Error
- **Cause**: IP address is blocked or not in allowed list
- **Solution**: Check security configuration or add your IP to allowed list

#### 2. "Connection Refused" Error
- **Cause**: Web interface is not running or port is blocked
- **Solution**: Start web interface from Tools menu, check firewall settings

#### 3. "Rate Limit Exceeded" Error
- **Cause**: Too many requests from your IP
- **Solution**: Wait a minute or adjust rate limit settings

#### 4. Slow Performance
- **Cause**: Network latency or high system load
- **Solution**: Use localhost for local access, check system resources

### Log Files

Check the following log files for detailed error information:
- **Application logs**: `~/.file_commander.log`
- **Security logs**: Check console output for security events

### Network Troubleshooting

1. **Verify Network Connectivity**:
   ```bash
   ping [YOUR_IP]
   telnet [YOUR_IP] 5000
   ```

2. **Check Firewall Settings**:
   - Windows: Windows Defender Firewall
   - Linux: iptables, ufw, or firewalld

3. **Test Local Access**:
   - Always test with `http://localhost:5000` first
   - If localhost works but network doesn't, it's a network/firewall issue

## Advanced Configuration

### Custom Port

To use a different port, modify the web interface initialization:

```python
web_interface = create_web_interface(file_commander_app, port=8080)
```

### Custom Host Binding

To bind to specific network interfaces:

```python
web_interface = create_web_interface(file_commander_app, host='192.168.1.100')
```

### SSL/HTTPS Support

For production use, consider adding SSL support:

```python
# In web_interface.py
self.socketio.run(self.app, host=self.host, port=self.port, 
                 ssl_context='adhoc')  # Self-signed certificate
```

## Development

### Adding New API Endpoints

1. Add route in `web_interface.py`:
```python
@self.app.route('/api/new-endpoint')
@require_security(self.security_manager)
def new_endpoint():
    return jsonify({'data': 'example'})
```

2. Update frontend in `dashboard.js`:
```javascript
async loadNewData() {
    const response = await fetch('/api/new-endpoint');
    const data = await response.json();
    // Handle data
}
```

### Customizing the UI

- **CSS**: Modify `static/css/dashboard.css`
- **JavaScript**: Modify `static/js/dashboard.js`
- **HTML**: Modify `templates/dashboard.html`

## Security Best Practices

1. **Use Strong Authentication**: Implement token-based authentication for production
2. **Limit Network Access**: Only allow access from trusted networks
3. **Regular Updates**: Keep dependencies updated
4. **Monitor Access**: Check logs regularly for suspicious activity
5. **Use HTTPS**: Enable SSL/TLS for encrypted communication
6. **Firewall Rules**: Configure firewall to restrict access

## Performance Optimization

1. **Rate Limiting**: Adjust rate limits based on usage patterns
2. **Connection Pooling**: Monitor and optimize database connections
3. **Caching**: Implement caching for frequently accessed data
4. **Resource Monitoring**: Monitor memory and CPU usage

## Support

For issues or questions about the web interface:

1. **Check Logs**: Review application and security logs
2. **Test Locally**: Verify functionality with localhost access
3. **Network Diagnostics**: Use network tools to diagnose connectivity
4. **Security Settings**: Review and adjust security configuration

The web interface is designed to be secure, efficient, and easy to use while providing comprehensive monitoring and control capabilities for your File Commander application.
