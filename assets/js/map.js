/**
 * 海南岛漂移预测系统 - 地图管理模块
 * Map Manager Module
 */

const MapManager = {
    _map: null,
    _baseLayer: null,
    _currentBasemap: 'satellite',
    _markers: {},
    _layers: {},
    
    init(containerId, options = {}) {
        if (this._map) {
            this._map.remove();
        }
        
        this._map = L.map(containerId, {
            center: options.center || AppConfig.HAINAN_CENTER,
            zoom: options.zoom || AppConfig.MAP_DEFAULTS.zoom,
            minZoom: options.minZoom || AppConfig.MAP_DEFAULTS.minZoom,
            maxZoom: options.maxZoom || AppConfig.MAP_DEFAULTS.maxZoom,
            zoomControl: true,
            maxBounds: options.maxBounds || AppConfig.HAINAN_BOUNDS,
            maxBoundsViscosity: 0.5
        });
        
        this.setBasemap(AppConfig.DEFAULT_BASEMAP);
        
        L.control.scale({ position: 'bottomleft' }).addTo(this._map);
        
        return this._map;
    },
    
    getMap() {
        return this._map;
    },
    
    setBasemap(key) {
        if (!AppConfig.BASEMAPS[key]) {
            console.warn('Basemap not found:', key);
            return;
        }
        
        if (this._baseLayer) {
            this._map.removeLayer(this._baseLayer);
        }
        
        const config = AppConfig.BASEMAPS[key];
        this._baseLayer = L.tileLayer(config.url, config.options);
        this._baseLayer.addTo(this._map);
        this._currentBasemap = key;
        
        this._baseLayer.on('error', () => {
            console.warn(`Basemap ${key} failed, trying fallback...`);
            if (key !== 'osm') {
                this.setBasemap('osm');
            }
        });
    },
    
    getCurrentBasemap() {
        return this._currentBasemap;
    },
    
    addMarker(key, lat, lng, options = {}) {
        if (this._markers[key]) {
            this._map.removeLayer(this._markers[key]);
        }
        
        const marker = L.marker([lat, lng], options);
        marker.addTo(this._map);
        this._markers[key] = marker;
        return marker;
    },
    
    getMarker(key) {
        return this._markers[key];
    },
    
    removeMarker(key) {
        if (this._markers[key]) {
            this._map.removeLayer(this._markers[key]);
            delete this._markers[key];
        }
    },
    
    addPolyline(key, latlngs, options = {}) {
        if (this._layers[key]) {
            this._map.removeLayer(this._layers[key]);
        }
        
        const polyline = L.polyline(latlngs, {
            color: options.color || '#00d4ff',
            weight: options.weight || 3,
            opacity: options.opacity || 0.8,
            dashArray: options.dashArray || null,
            ...options
        });
        polyline.addTo(this._map);
        this._layers[key] = polyline;
        return polyline;
    },
    
    addCircle(key, lat, lng, radius, options = {}) {
        if (this._layers[key]) {
            this._map.removeLayer(this._layers[key]);
        }
        
        const circle = L.circle([lat, lng], {
            radius: radius * 1000,
            color: options.color || '#ff6b6b',
            fillColor: options.fillColor || '#ff6b6b',
            fillOpacity: options.fillOpacity || 0.2,
            weight: options.weight || 2
        });
        circle.addTo(this._map);
        this._layers[key] = circle;
        return circle;
    },
    
    removeLayer(key) {
        if (this._layers[key]) {
            this._map.removeLayer(this._layers[key]);
            delete this._layers[key];
        }
    },
    
    clearAllLayers() {
        Object.keys(this._layers).forEach(key => {
            this._map.removeLayer(this._layers[key]);
        });
        this._layers = {};
    },
    
    clearAllMarkers() {
        Object.keys(this._markers).forEach(key => {
            this._map.removeLayer(this._markers[key]);
        });
        this._markers = {};
    },
    
    fitToBounds(bounds) {
        if (bounds && bounds.length === 2) {
            this._map.fitBounds(bounds);
        }
    },
    
    panTo(lat, lng) {
        this._map.panTo([lat, lng]);
    },
    
    setView(lat, lng, zoom) {
        this._map.setView([lat, lng], zoom);
    },
    
    invalidateSize() {
        this._map.invalidateSize();
    },
    
    on(event, callback) {
        this._map.on(event, callback);
    },
    
    createDivIcon(html, className = 'custom-marker', iconSize = [35, 35]) {
        return L.divIcon({
            className,
            html,
            iconSize
        });
    }
};

if (typeof module !== 'undefined' && module.exports) {
    module.exports = MapManager;
}