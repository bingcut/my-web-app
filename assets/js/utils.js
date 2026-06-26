/**
 * 海南岛漂移预测系统 - 工具函数模块
 * Utility Functions Module
 */

const Utils = {
    formatNumber(num, decimals = 2) {
        if (isNaN(num)) return 'N/A';
        return Number(num).toFixed(decimals);
    },
    
    formatTimestamp(date) {
        if (!date) date = new Date();
        if (typeof date === 'string') date = new Date(date);
        const pad = n => n.toString().padStart(2, '0');
        return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}`;
    },
    
    formatTime(date) {
        if (!date) date = new Date();
        if (typeof date === 'string') date = new Date(date);
        const pad = n => n.toString().padStart(2, '0');
        return `${pad(date.getHours())}:${pad(date.getMinutes())}`;
    },
    
    degToRad(deg) {
        return deg * Math.PI / 180;
    },
    
    radToDeg(rad) {
        return rad * 180 / Math.PI;
    },
    
    calculateDistance(lat1, lon1, lat2, lon2) {
        const R = 6371;
        const dLat = this.degToRad(lat2 - lat1);
        const dLon = this.degToRad(lon2 - lon1);
        const a = 
            Math.sin(dLat / 2) * Math.sin(dLat / 2) +
            Math.cos(this.degToRad(lat1)) * Math.cos(this.degToRad(lat2)) *
            Math.sin(dLon / 2) * Math.sin(dLon / 2);
        const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
        return R * c;
    },
    
    kmToNauticalMiles(km) {
        return km * 0.539957;
    },
    
    nauticalMilesToKm(nm) {
        return nm / 0.539957;
    },
    
    degToCompass(deg) {
        const val = Math.floor((deg / 22.5) + 0.5);
        const arr = ['N', 'NNE', 'NE', 'ENE', 'E', 'ESE', 'SE', 'SSE', 'S', 'SSW', 'SW', 'WSW', 'W', 'WNW', 'NW', 'NNW'];
        return arr[(val % 16)];
    },
    
    isValidLon(lon) {
        return !isNaN(lon) && lon >= -180 && lon <= 180;
    },
    
    isValidLat(lat) {
        return !isNaN(lat) && lat >= -90 && lat <= 90;
    },
    
    isInBounds(lon, lat, bounds) {
        return lon >= bounds[0][1] && lon <= bounds[1][1] &&
               lat >= bounds[0][0] && lat <= bounds[1][0];
    },
    
    clamp(value, min, max) {
        return Math.min(Math.max(value, min), max);
    },
    
    lerp(start, end, t) {
        return start + (end - start) * t;
    },
    
    generateId(prefix = 'id') {
        return `${prefix}_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    },
    
    debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    },
    
    throttle(func, limit) {
        let inThrottle;
        return function(...args) {
            if (!inThrottle) {
                func.apply(this, args);
                inThrottle = true;
                setTimeout(() => inThrottle = false, limit);
            }
        };
    },
    
    escapeHtml(text) {
        const div = document.createElement('div');
        div.appendChild(document.createTextNode(text));
        return div.innerHTML;
    },
    
    sanitizeInput(input) {
        if (typeof input !== 'string') return input;
        return input
            .replace(/<script[^>]*>[\s\S]*?<\/script>/gi, '')
            .replace(/<iframe[^>]*>[\s\S]*?<\/iframe>/gi, '')
            .replace(/javascript:/gi, '')
            .replace(/on\w+\s*=/gi, '');
    },
    
    getQueryParam(name) {
        const params = new URLSearchParams(window.location.search);
        return params.get(name);
    },
    
    copyToClipboard(text) {
        return new Promise((resolve, reject) => {
            if (navigator.clipboard) {
                navigator.clipboard.writeText(text).then(resolve).catch(reject);
            } else {
                const textarea = document.createElement('textarea');
                textarea.value = text;
                document.body.appendChild(textarea);
                textarea.select();
                try {
                    document.execCommand('copy');
                    resolve();
                } catch (e) {
                    reject(e);
                }
                document.body.removeChild(textarea);
            }
        });
    },
    
    downloadFile(content, filename, type = 'text/plain') {
        const blob = new Blob([content], { type });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
    },
    
    showToast(message, type = 'info', duration = 3000) {
        const existing = document.querySelector('.app-toast-container');
        let container;
        if (existing) {
            container = existing;
        } else {
            container = document.createElement('div');
            container.className = 'app-toast-container';
            document.body.appendChild(container);
        }
        
        const toast = document.createElement('div');
        toast.className = `app-toast app-toast-${type}`;
        toast.innerHTML = `
            <div class="app-toast-icon">
                ${type === 'success' ? '<i class="fas fa-check-circle"></i>' : ''}
                ${type === 'error' ? '<i class="fas fa-exclamation-circle"></i>' : ''}
                ${type === 'warning' ? '<i class="fas fa-exclamation-triangle"></i>' : ''}
                ${type === 'info' ? '<i class="fas fa-info-circle"></i>' : ''}
            </div>
            <div class="app-toast-message">${Utils.escapeHtml(message)}</div>
        `;
        container.appendChild(toast);
        
        requestAnimationFrame(() => {
            toast.classList.add('show');
        });
        
        setTimeout(() => {
            toast.classList.remove('show');
            setTimeout(() => {
                toast.remove();
                if (container.children.length === 0) {
                    container.remove();
                }
            }, 300);
        }, duration);
    },
    
    showLoading(text = '加载中...') {
        let overlay = document.querySelector('.app-loading-overlay');
        if (overlay) {
            overlay.querySelector('.loading-text').textContent = text;
            overlay.style.display = 'flex';
            return;
        }
        
        overlay = document.createElement('div');
        overlay.className = 'app-loading-overlay';
        overlay.innerHTML = `
            <div class="loading-spinner">
                <div class="spinner"></div>
                <div class="loading-text">${Utils.escapeHtml(text)}</div>
            </div>
        `;
        document.body.appendChild(overlay);
    },
    
    hideLoading() {
        const overlay = document.querySelector('.app-loading-overlay');
        if (overlay) {
            overlay.style.display = 'none';
        }
    }
};

if (typeof module !== 'undefined' && module.exports) {
    module.exports = Utils;
}