/**
 * 海南岛漂移预测系统 - 本地存储模块
 * Local Storage Module
 */

const Storage = {
    _prefix: 'drift_prediction_',
    
    get(key) {
        try {
            const fullKey = this._prefix + key;
            const value = localStorage.getItem(fullKey);
            if (value === null) return null;
            return JSON.parse(value);
        } catch (e) {
            console.warn('Storage get error:', e);
            return null;
        }
    },
    
    set(key, value) {
        try {
            const fullKey = this._prefix + key;
            localStorage.setItem(fullKey, JSON.stringify(value));
            return true;
        } catch (e) {
            console.warn('Storage set error:', e);
            return false;
        }
    },
    
    remove(key) {
        try {
            const fullKey = this._prefix + key;
            localStorage.removeItem(fullKey);
            return true;
        } catch (e) {
            console.warn('Storage remove error:', e);
            return false;
        }
    },
    
    clear() {
        try {
            const keys = Object.keys(localStorage);
            keys.forEach(key => {
                if (key.startsWith(this._prefix)) {
                    localStorage.removeItem(key);
                }
            });
            return true;
        } catch (e) {
            console.warn('Storage clear error:', e);
            return false;
        }
    },
    
    addToList(key, item, limit = 10) {
        const list = this.get(key) || [];
        list.unshift(item);
        if (limit && list.length > limit) {
            list.splice(limit);
        }
        this.set(key, list);
        return list;
    },
    
    removeFromList(key, index) {
        const list = this.get(key) || [];
        if (index >= 0 && index < list.length) {
            list.splice(index, 1);
            this.set(key, list);
        }
        return list;
    },
    
    getHistory() {
        return this.get('history') || [];
    },
    
    addHistory(item) {
        return this.addToList('history', item, AppConfig.HISTORY_LIMIT);
    },
    
    clearHistory() {
        return this.remove('history');
    },
    
    getFavorites() {
        return this.get('favorites') || [];
    },
    
    addFavorite(item) {
        const favorites = this.getFavorites();
        const exists = favorites.some(f => 
            Math.abs(f.lon - item.lon) < 0.001 && 
            Math.abs(f.lat - item.lat) < 0.001
        );
        if (!exists) {
            favorites.unshift(item);
            this.set('favorites', favorites);
            return true;
        }
        return false;
    },
    
    removeFavorite(index) {
        return this.removeFromList('favorites', index);
    },
    
    getSettings() {
        return this.get('settings') || {};
    },
    
    updateSettings(newSettings) {
        const current = this.getSettings();
        const merged = { ...current, ...newSettings };
        this.set('settings', merged);
        return merged;
    },
    
    getAIHistory() {
        return this.get('ai_history') || [];
    },
    
    addAIHistory(item) {
        return this.addToList('ai_history', item, AppConfig.AI_HISTORY_LIMIT);
    },
    
    clearAIHistory() {
        return this.remove('ai_history');
    }
};

if (typeof module !== 'undefined' && module.exports) {
    module.exports = Storage;
}