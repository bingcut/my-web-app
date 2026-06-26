/**
 * 海南岛漂移预测系统 - API请求模块
 * API Request Module
 */

const API = {
    _baseURL: '',
    
    setBaseURL(url) {
        this._baseURL = url;
    },
    
    async _request(endpoint, options = {}) {
        const url = this._baseURL + endpoint;
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), AppConfig.TIMEOUT.API_REQUEST);
        
        try {
            const response = await fetch(url, {
                ...options,
                signal: controller.signal,
                headers: {
                    'Content-Type': 'application/json',
                    ...(options.headers || {})
                }
            });
            
            clearTimeout(timeoutId);
            
            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                throw new Error(errorData.detail || errorData.message || `HTTP ${response.status}`);
            }
            
            return await response.json();
        } catch (error) {
            clearTimeout(timeoutId);
            
            if (error.name === 'AbortError') {
                throw new Error('请求超时，请检查网络连接');
            }
            
            throw error;
        }
    },
    
    async predict(params) {
        const { initial_lon, initial_lat, duration_hours, has_lifejacket = true, is_vertical = false } = params;
        
        if (!Utils.isValidLon(initial_lon)) {
            throw new Error('经度格式不正确');
        }
        if (!Utils.isValidLat(initial_lat)) {
            throw new Error('纬度格式不正确');
        }
        if (duration_hours < AppConfig.PREDICTION.MIN_HOURS || duration_hours > AppConfig.PREDICTION.MAX_HOURS) {
            throw new Error(`预测时长应在${AppConfig.PREDICTION.MIN_HOURS}到${AppConfig.PREDICTION.MAX_HOURS}小时之间`);
        }
        
        const result = await this._request(AppConfig.API_ENDPOINTS.predict, {
            method: 'POST',
            body: JSON.stringify({
                initial_lon,
                initial_lat,
                duration_hours: Number(duration_hours),
                has_lifejacket: Boolean(has_lifejacket),
                is_vertical: Boolean(is_vertical)
            })
        });
        
        if (!result.success) {
            throw new Error(result.message || '预测失败');
        }
        
        return result;
    },
    
    async aiChat(question, conversationId = null) {
        if (!question || !question.trim()) {
            throw new Error('请输入问题内容');
        }
        
        const sanitizedQuestion = Utils.sanitizeInput(question.trim());
        
        const result = await this._request(AppConfig.API_ENDPOINTS.aiChat, {
            method: 'POST',
            body: JSON.stringify({
                question: sanitizedQuestion,
                conversation_id: conversationId
            })
        });
        
        if (!result.success) {
            throw new Error(result.message || 'AI服务暂时不可用');
        }
        
        return result;
    },
    
    async getHealth() {
        try {
            const result = await this._request(AppConfig.API_ENDPOINTS.health);
            return result;
        } catch (e) {
            return { status: 'unhealthy', error: e.message };
        }
    },
    
    async getHistory() {
        const result = await this._request(AppConfig.API_ENDPOINTS.history);
        return result;
    },
    
    async getEnvironmentalData(lon, lat) {
        const result = await this._request(AppConfig.API_ENDPOINTS.environmentalData, {
            method: 'POST',
            body: JSON.stringify({ lon, lat })
        });
        return result;
    }
};

if (typeof module !== 'undefined' && module.exports) {
    module.exports = API;
}