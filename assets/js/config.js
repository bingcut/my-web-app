/**
 * 海南岛漂移预测系统 - 配置常量模块
 * Configuration Constants Module
 */

const AppConfig = {
    APP_NAME: '海南岛周围遇险人员漂移预测系统',
    APP_VERSION: '2.1.0',
    
    HAINAN_CENTER: [19.0, 110.0],
    HAINAN_BOUNDS: [[17.5, 108.3], [20.5, 111.7]],
    
    MAP_DEFAULTS: {
        zoom: 9,
        minZoom: 7,
        maxZoom: 14
    },
    
    BASEMAPS: {
        satellite: {
            name: '高清卫星影像',
            url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
            options: { attribution: '© Esri, Maxar, GeoEye' }
        },
        enc: {
            name: 'IHO电子航海图',
            url: 'https://tiles.openseamap.org/seamark/{z}/{x}/{y}.png',
            options: { attribution: '© OpenSeaMap / IHO ENC' }
        },
        osm: {
            name: 'OpenStreetMap',
            url: 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
            options: { attribution: '© OpenStreetMap' }
        },
        stadiaSatellite: {
            name: 'Stadia卫星图',
            url: 'https://tiles.stadiamaps.com/tiles/alidade_satellite/{z}/{x}/{y}{r}.jpg',
            options: { attribution: '© Stadia Maps' }
        }
    },
    
    DEFAULT_BASEMAP: 'satellite',
    
    API_ENDPOINTS: {
        predict: '/api/v1/predict',
        aiChat: '/api/v1/ai/chat',
        health: '/api/v1/health',
        history: '/api/v1/history',
        environmentalData: '/api/v1/environmental-data'
    },
    
    PREDICTION: {
        MIN_HOURS: 1,
        MAX_HOURS: 168,
        DEFAULT_HOURS: 24,
        STEP_HOURS: 1
    },
    
    STORAGE_KEYS: {
        HISTORY: 'drift_prediction_history',
        FAVORITES: 'drift_prediction_favorites',
        AI_HISTORY: 'ai_conversation_history',
        SETTINGS: 'drift_prediction_settings'
    },
    
    HISTORY_LIMIT: 10,
    AI_HISTORY_LIMIT: 20,
    
    UPDATE_INTERVALS: {
        BASEMAP: 30000,
        OCEAN_DATA: 30000,
        STATUS_CHECK: 10000
    },
    
    TIMEOUT: {
        API_REQUEST: 30000,
        MAP_LOAD: 10000
    },
    
    ANIMATION: {
        DURATION: 500,
        TRAJECTORY_SPEED: 2000
    }
};

if (typeof module !== 'undefined' && module.exports) {
    module.exports = AppConfig;
}