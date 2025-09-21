// File Commander Web Interface - Dashboard JavaScript

class FileCommanderDashboard {
    constructor() {
        this.socket = null;
        this.currentSection = 'overview';
        this.updateInterval = null;
        this.isConnected = false;
        this.lastUpdate = null;
        
        this.init();
    }
    
    init() {
        this.setupEventListeners();
        this.connectSocket();
        this.startPeriodicUpdates();
        this.loadInitialData();
    }
    
    setupEventListeners() {
        // Navigation
        document.querySelectorAll('.nav-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const section = e.currentTarget.dataset.section;
                this.switchSection(section);
            });
        });
        
        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            if (e.ctrlKey || e.metaKey) {
                switch(e.key) {
                    case '1':
                        e.preventDefault();
                        this.switchSection('overview');
                        break;
                    case '2':
                        e.preventDefault();
                        this.switchSection('tabs');
                        break;
                    case '3':
                        e.preventDefault();
                        this.switchSection('operations');
                        break;
                    case '4':
                        e.preventDefault();
                        this.switchSection('logs');
                        break;
                    case '5':
                        e.preventDefault();
                        this.switchSection('system');
                        break;
                    case 'r':
                        e.preventDefault();
                        this.refreshData();
                        break;
                }
            }
        });
        
        // Auto-refresh toggle
        this.setupAutoRefresh();
    }
    
    connectSocket() {
        this.socket = io();
        
        this.socket.on('connect', () => {
            console.log('Connected to server');
            this.updateConnectionStatus(true);
            this.showToast('Connected to File Commander', 'success');
        });
        
        this.socket.on('disconnect', () => {
            console.log('Disconnected from server');
            this.updateConnectionStatus(false);
            this.showToast('Disconnected from File Commander', 'warning');
        });
        
        this.socket.on('status_update', (data) => {
            this.updateStatus(data);
        });
        
        this.socket.on('tabs_update', (data) => {
            this.updateTabs(data);
        });
        
        this.socket.on('operation_update', (data) => {
            this.addOperationToHistory(data);
            this.showToast(`Operation ${data.action}: ${data.tab}`, 'info');
        });
        
        this.socket.on('error', (error) => {
            console.error('Socket error:', error);
            this.showToast('Connection error', 'error');
        });
    }
    
    switchSection(sectionName) {
        // Update navigation
        document.querySelectorAll('.nav-btn').forEach(btn => {
            btn.classList.remove('active');
        });
        document.querySelector(`[data-section="${sectionName}"]`).classList.add('active');
        
        // Update content
        document.querySelectorAll('.content-section').forEach(section => {
            section.classList.remove('active');
        });
        document.getElementById(sectionName).classList.add('active');
        
        this.currentSection = sectionName;
        
        // Load section-specific data
        this.loadSectionData(sectionName);
    }
    
    loadSectionData(sectionName) {
        switch(sectionName) {
            case 'overview':
                this.loadOverviewData();
                break;
            case 'tabs':
                this.loadTabsData();
                break;
            case 'operations':
                this.loadOperationsData();
                break;
            case 'logs':
                this.loadLogsData();
                break;
            case 'system':
                this.loadSystemData();
                break;
        }
    }
    
    async loadInitialData() {
        try {
            await Promise.all([
                this.loadOverviewData(),
                this.loadTabsData(),
                this.loadOperationsData(),
                this.loadLogsData(),
                this.loadSystemData()
            ]);
        } catch (error) {
            console.error('Error loading initial data:', error);
            this.showToast('Error loading data', 'error');
        }
    }
    
    async loadOverviewData() {
        try {
            const response = await fetch('/api/status');
            const data = await response.json();
            this.updateStatus(data);
        } catch (error) {
            console.error('Error loading overview data:', error);
        }
    }
    
    async loadTabsData() {
        try {
            const response = await fetch('/api/tabs');
            const data = await response.json();
            this.updateTabs(data);
        } catch (error) {
            console.error('Error loading tabs data:', error);
        }
    }
    
    async loadOperationsData() {
        try {
            const response = await fetch('/api/operations');
            const data = await response.json();
            this.updateOperationsTable(data.operations);
        } catch (error) {
            console.error('Error loading operations data:', error);
        }
    }
    
    async loadLogsData() {
        try {
            const response = await fetch('/api/logs');
            const data = await response.json();
            this.updateLogs(data);
        } catch (error) {
            console.error('Error loading logs data:', error);
        }
    }
    
    async loadSystemData() {
        try {
            const response = await fetch('/api/system');
            const data = await response.json();
            this.updateSystemInfo(data);
        } catch (error) {
            console.error('Error loading system data:', error);
        }
    }
    
    updateStatus(data) {
        // Update status cards
        this.updateElement('app-status', data.running ? 'Running' : 'Stopped');
        this.updateElement('uptime', this.formatUptime(data.uptime));
        this.updateElement('current-operation', data.current_operation || 'None');
        this.updateElement('operation-progress', data.status_message);
        this.updateElement('memory-usage', `${Math.round(data.memory_usage)}%`);
        this.updateElement('cpu-usage', `${Math.round(data.cpu_usage)}%`);
        
        // Update progress bar
        if (data.operation_running) {
            document.getElementById('progress-section').style.display = 'block';
            this.updateProgress(data.progress);
        } else {
            document.getElementById('progress-section').style.display = 'none';
        }
        
        // Update last update time
        this.updateElement('last-update', new Date().toLocaleTimeString());
        this.lastUpdate = new Date();
    }
    
    updateTabs(data) {
        const tabsGrid = document.getElementById('tabs-grid');
        if (!tabsGrid) return;
        
        tabsGrid.innerHTML = '';
        
        Object.entries(data).forEach(([key, tab]) => {
            const tabCard = this.createTabCard(key, tab);
            tabsGrid.appendChild(tabCard);
        });
    }
    
    createTabCard(key, tab) {
        const card = document.createElement('div');
        card.className = 'tab-card';
        
        const icon = this.getTabIcon(key);
        
        card.innerHTML = `
            <h3>
                <i class="${icon}"></i>
                ${tab.name}
            </h3>
            <p>${tab.description}</p>
            <div class="tab-actions">
                <button class="btn btn-primary" onclick="dashboard.startOperation('${key}')">
                    <i class="fas fa-play"></i>
                    Start
                </button>
                <button class="btn btn-secondary" onclick="dashboard.viewTabDetails('${key}')">
                    <i class="fas fa-info-circle"></i>
                    Details
                </button>
            </div>
        `;
        
        return card;
    }
    
    getTabIcon(tabKey) {
        const icons = {
            'filename_matcher': 'fas fa-search',
            'file_mover': 'fas fa-arrows-alt',
            'webp_converter': 'fas fa-image',
            'video_renamer': 'fas fa-video'
        };
        return icons[tabKey] || 'fas fa-folder';
    }
    
    updateOperationsTable(operations) {
        const tbody = document.getElementById('operations-tbody');
        if (!tbody) return;
        
        tbody.innerHTML = '';
        
        operations.reverse().forEach(op => {
            const row = document.createElement('tr');
            
            const timestamp = new Date(op.timestamp).toLocaleString();
            const statusClass = this.getOperationStatusClass(op.action);
            
            row.innerHTML = `
                <td>${timestamp}</td>
                <td>${op.action}</td>
                <td>${op.tab}</td>
                <td><span class="badge ${statusClass}">${op.action}</span></td>
                <td>${op.error || 'Success'}</td>
            `;
            
            tbody.appendChild(row);
        });
    }
    
    getOperationStatusClass(action) {
        switch(action) {
            case 'started':
            case 'completed':
                return 'success';
            case 'failed':
                return 'error';
            case 'cancelled':
                return 'warning';
            default:
                return 'secondary';
        }
    }
    
    updateLogs(logs) {
        const logsContent = document.getElementById('logs-content');
        if (!logsContent) return;
        
        logsContent.innerHTML = '';
        
        logs.forEach(log => {
            const logEntry = document.createElement('div');
            logEntry.className = 'log-entry';
            
            logEntry.innerHTML = `
                <span class="log-timestamp">${new Date(log.timestamp).toLocaleTimeString()}</span>
                <span class="log-level ${log.level}">[${log.level.toUpperCase()}]</span>
                <span class="log-message">${this.escapeHtml(log.message)}</span>
            `;
            
            logsContent.appendChild(logEntry);
        });
        
        // Auto-scroll to bottom
        logsContent.scrollTop = logsContent.scrollHeight;
    }
    
    updateSystemInfo(systemInfo) {
        const systemInfoContainer = document.getElementById('system-info');
        if (!systemInfoContainer) return;
        
        const infoGrid = document.createElement('div');
        infoGrid.className = 'info-grid';
        
        const infoItems = [
            { label: 'Hostname', value: systemInfo.hostname },
            { label: 'Platform', value: systemInfo.platform },
            { label: 'Python Version', value: systemInfo.python_version },
            { label: 'CPU Cores', value: systemInfo.cpu_count },
            { label: 'Total Memory', value: this.formatBytes(systemInfo.memory_total) },
            { label: 'Available Memory', value: this.formatBytes(systemInfo.memory_available) },
            { label: 'Disk Usage', value: `${Math.round(systemInfo.disk_usage)}%` },
            { label: 'Network Interfaces', value: systemInfo.network_interfaces.join(', ') }
        ];
        
        infoItems.forEach(item => {
            const infoItem = document.createElement('div');
            infoItem.className = 'info-item';
            infoItem.innerHTML = `
                <span class="info-label">${item.label}</span>
                <span class="info-value">${item.value}</span>
            `;
            infoGrid.appendChild(infoItem);
        });
        
        systemInfoContainer.innerHTML = '';
        systemInfoContainer.appendChild(infoGrid);
    }
    
    async startOperation(tabName) {
        try {
            this.showToast(`Starting operation on ${tabName}...`, 'info');
            
            const response = await fetch('/api/operation/start', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ tab: tabName })
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.showToast(result.message, 'success');
                this.refreshData();
            } else {
                this.showToast(result.error, 'error');
            }
        } catch (error) {
            console.error('Error starting operation:', error);
            this.showToast('Error starting operation', 'error');
        }
    }
    
    async cancelOperation() {
        try {
            const response = await fetch('/api/operation/cancel', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                }
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.showToast(result.message, 'success');
                this.refreshData();
            } else {
                this.showToast(result.error, 'error');
            }
        } catch (error) {
            console.error('Error cancelling operation:', error);
            this.showToast('Error cancelling operation', 'error');
        }
    }
    
    async viewTabDetails(tabName) {
        try {
            const response = await fetch(`/api/tab/${tabName}`);
            const data = await response.json();
            
            if (data.error) {
                this.showToast(data.error, 'error');
                return;
            }
            
            // Create a modal or show details in a side panel
            this.showTabDetailsModal(tabName, data);
        } catch (error) {
            console.error('Error loading tab details:', error);
            this.showToast('Error loading tab details', 'error');
        }
    }
    
    showTabDetailsModal(tabName, data) {
        // Simple modal implementation
        const modal = document.createElement('div');
        modal.className = 'modal';
        modal.innerHTML = `
            <div class="modal-content">
                <div class="modal-header">
                    <h3>${data.name} Details</h3>
                    <button class="modal-close" onclick="this.closest('.modal').remove()">&times;</button>
                </div>
                <div class="modal-body">
                    <pre>${JSON.stringify(data, null, 2)}</pre>
                </div>
            </div>
        `;
        
        document.body.appendChild(modal);
    }
    
    updateProgress(progress) {
        const progressFill = document.getElementById('progress-fill');
        const progressText = document.getElementById('progress-text');
        
        if (progressFill) {
            progressFill.style.width = `${Math.round(progress)}%`;
        }
        
        if (progressText) {
            progressText.textContent = `${Math.round(progress)}%`;
        }
    }
    
    updateConnectionStatus(connected) {
        const statusDot = document.getElementById('status-dot');
        const connectionStatus = document.getElementById('connection-status');
        
        if (statusDot) {
            statusDot.className = `status-dot ${connected ? 'connected' : 'connecting'}`;
        }
        
        if (connectionStatus) {
            connectionStatus.textContent = connected ? 'Connected' : 'Connecting...';
        }
        
        this.isConnected = connected;
    }
    
    addOperationToHistory(operation) {
        const tbody = document.getElementById('operations-tbody');
        if (!tbody) return;
        
        const row = document.createElement('tr');
        const timestamp = new Date(operation.timestamp).toLocaleString();
        const statusClass = this.getOperationStatusClass(operation.action);
        
        row.innerHTML = `
            <td>${timestamp}</td>
            <td>${operation.action}</td>
            <td>${operation.tab}</td>
            <td><span class="badge ${statusClass}">${operation.action}</span></td>
            <td>${operation.error || 'Success'}</td>
        `;
        
        tbody.insertBefore(row, tbody.firstChild);
        
        // Limit to 50 operations
        while (tbody.children.length > 50) {
            tbody.removeChild(tbody.lastChild);
        }
    }
    
    refreshData() {
        this.loadSectionData(this.currentSection);
        this.showToast('Data refreshed', 'info');
    }
    
    startPeriodicUpdates() {
        // Update every 5 seconds
        this.updateInterval = setInterval(() => {
            if (this.isConnected) {
                this.loadOverviewData();
                if (this.currentSection === 'logs') {
                    this.loadLogsData();
                }
            }
        }, 5000);
    }
    
    setupAutoRefresh() {
        // Auto-refresh logs every 10 seconds when on logs tab
        setInterval(() => {
            if (this.currentSection === 'logs' && this.isConnected) {
                this.loadLogsData();
            }
        }, 10000);
    }
    
    clearLogs() {
        const logsContent = document.getElementById('logs-content');
        if (logsContent) {
            logsContent.innerHTML = '<div class="log-entry"><span class="log-message">Logs cleared</span></div>';
        }
        this.showToast('Logs cleared', 'info');
    }
    
    exportLogs() {
        const logsContent = document.getElementById('logs-content');
        if (!logsContent) return;
        
        const logs = logsContent.textContent;
        const blob = new Blob([logs], { type: 'text/plain' });
        const url = URL.createObjectURL(blob);
        
        const a = document.createElement('a');
        a.href = url;
        a.download = `file_commander_logs_${new Date().toISOString().split('T')[0]}.txt`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
        
        this.showToast('Logs exported', 'success');
    }
    
    showToast(message, type = 'info') {
        const container = document.getElementById('toast-container');
        if (!container) return;
        
        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        
        const icon = this.getToastIcon(type);
        
        toast.innerHTML = `
            <i class="${icon}"></i>
            <span>${message}</span>
        `;
        
        container.appendChild(toast);
        
        // Auto-remove after 5 seconds
        setTimeout(() => {
            if (toast.parentNode) {
                toast.parentNode.removeChild(toast);
            }
        }, 5000);
    }
    
    getToastIcon(type) {
        const icons = {
            'success': 'fas fa-check-circle',
            'warning': 'fas fa-exclamation-triangle',
            'error': 'fas fa-times-circle',
            'info': 'fas fa-info-circle'
        };
        return icons[type] || icons.info;
    }
    
    updateElement(id, value) {
        const element = document.getElementById(id);
        if (element) {
            element.textContent = value;
        }
    }
    
    formatUptime(seconds) {
        const hours = Math.floor(seconds / 3600);
        const minutes = Math.floor((seconds % 3600) / 60);
        const secs = Math.floor(seconds % 60);
        
        if (hours > 0) {
            return `${hours}h ${minutes}m ${secs}s`;
        } else if (minutes > 0) {
            return `${minutes}m ${secs}s`;
        } else {
            return `${secs}s`;
        }
    }
    
    formatBytes(bytes) {
        if (bytes === 0) return '0 Bytes';
        
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }
    
    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
}

// Initialize dashboard when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.dashboard = new FileCommanderDashboard();
});

// Global functions for HTML onclick handlers
function refreshData() {
    if (window.dashboard) {
        window.dashboard.refreshData();
    }
}

function startOperation(tabName) {
    if (window.dashboard) {
        window.dashboard.startOperation(tabName);
    }
}

function cancelOperation() {
    if (window.dashboard) {
        window.dashboard.cancelOperation();
    }
}

function clearLogs() {
    if (window.dashboard) {
        window.dashboard.clearLogs();
    }
}

function exportLogs() {
    if (window.dashboard) {
        window.dashboard.exportLogs();
    }
}

// Add CSS for modal (simple implementation)
const modalCSS = `
.modal {
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    background: rgba(0, 0, 0, 0.5);
    display: flex;
    align-items: center;
    justify-content: center;
    z-index: 1000;
}

.modal-content {
    background: var(--surface-color);
    border-radius: var(--border-radius);
    padding: 0;
    max-width: 80%;
    max-height: 80%;
    overflow: auto;
    box-shadow: var(--shadow-lg);
}

.modal-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 1rem 1.5rem;
    border-bottom: 1px solid var(--border-color);
}

.modal-header h3 {
    margin: 0;
    font-size: 1.25rem;
    font-weight: 600;
}

.modal-close {
    background: none;
    border: none;
    font-size: 1.5rem;
    cursor: pointer;
    color: var(--text-secondary);
    padding: 0;
    width: 30px;
    height: 30px;
    display: flex;
    align-items: center;
    justify-content: center;
}

.modal-close:hover {
    color: var(--text-primary);
}

.modal-body {
    padding: 1.5rem;
}

.modal-body pre {
    background: var(--background-color);
    padding: 1rem;
    border-radius: var(--border-radius);
    overflow: auto;
    font-size: 0.875rem;
    line-height: 1.4;
}

.badge {
    display: inline-block;
    padding: 0.25rem 0.5rem;
    border-radius: 4px;
    font-size: 0.75rem;
    font-weight: 500;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}

.badge.success {
    background: var(--success-color);
    color: white;
}

.badge.warning {
    background: var(--warning-color);
    color: white;
}

.badge.error {
    background: var(--error-color);
    color: white;
}

.badge.secondary {
    background: var(--secondary-color);
    color: white;
}
`;

// Inject modal CSS
const style = document.createElement('style');
style.textContent = modalCSS;
document.head.appendChild(style);
