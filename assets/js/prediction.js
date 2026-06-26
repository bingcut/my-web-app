/**
 * 海南岛漂移预测系统 - 前端预测算法模块
 * Frontend Drift Prediction Algorithm Module
 */

const DriftPrediction = {
    _landMask: null,
    _landMaskLons: null,
    _landMaskLats: null,
    
    async loadLandMask() {
        if (this._landMask) return true;
        
        try {
            const response = await fetch('land_mask.json');
            if (!response.ok) throw new Error('Failed to load land mask');
            const data = await response.json();
            
            this._landMask = data.mask;
            this._landMaskLons = data.lons;
            this._landMaskLats = data.lats;
            return true;
        } catch (e) {
            console.warn('Land mask load failed, using fallback method');
            return false;
        }
    },
    
    isOnLand(lon, lat) {
        if (this._landMask && this._landMaskLons && this._landMaskLats) {
            return this._isOnLandMasked(lon, lat);
        }
        return this._isOnLandFallback(lon, lat);
    },
    
    _isOnLandMasked(lon, lat) {
        if (lon < this._landMaskLons[0] || lon > this._landMaskLons[this._landMaskLons.length - 1]) return true;
        if (lat < this._landMaskLats[0] || lat > this._landMaskLats[this._landMaskLats.length - 1]) return true;
        
        const resolution = this._landMaskLons[1] - this._landMaskLons[0];
        const i = Math.floor((lon - this._landMaskLons[0]) / resolution);
        const j = Math.floor((lat - this._landMaskLats[0]) / resolution);
        
        if (i < 0 || i >= this._landMaskLons.length || j < 0 || j >= this._landMaskLats.length) return true;
        return Boolean(this._landMask[j][i]);
    },
    
    _isOnLandFallback(lon, lat) {
        const hainanPolygon = [
            [108.35, 19.15], [108.50, 19.30], [108.70, 19.40], [108.90, 19.45],
            [109.10, 19.48], [109.35, 19.45], [109.60, 19.38], [109.85, 19.30],
            [110.10, 19.18], [110.30, 19.05], [110.50, 18.90], [110.65, 18.75],
            [110.75, 18.55], [110.80, 18.35], [110.75, 18.15], [110.65, 17.95],
            [110.50, 17.80], [110.30, 17.70], [110.05, 17.65], [109.80, 17.68],
            [109.55, 17.75], [109.30, 17.85], [109.05, 17.98], [108.85, 18.15],
            [108.70, 18.35], [108.60, 18.60], [108.55, 18.85], [108.55, 19.00],
            [108.35, 19.15]
        ];
        
        return this._pointInPolygon(lon, lat, hainanPolygon);
    },
    
    _pointInPolygon(lon, lat, polygon) {
        let inside = false;
        for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
            const xi = polygon[i][0], yi = polygon[i][1];
            const xj = polygon[j][0], yj = polygon[j][1];
            if (((yi > lat) !== (yj > lat)) &&
                (lon < (xj - xi) * (lat - yi) / (yj - yi) + xi)) {
                inside = !inside;
            }
        }
        return inside;
    },
    
    constrainToSea(lon, lat, maxIter = 200, step = 0.02) {
        if (!this.isOnLand(lon, lat)) return { lon, lat };
        
        const directions = [
            [1, 0], [1, 1], [0, 1], [-1, 1],
            [-1, 0], [-1, -1], [0, -1], [1, -1]
        ];
        
        for (let radius = 1; radius <= maxIter; radius++) {
            for (const [dx, dy] of directions) {
                const newLon = lon + dx * step * radius;
                const newLat = lat + dy * step * radius;
                
                if (!this.isOnLand(newLon, newLat)) {
                    return {
                        lon: newLon + dx * step * 0.5,
                        lat: newLat + dy * step * 0.5
                    };
                }
            }
        }
        
        return { lon: 110.5, lat: 18.5 };
    },
    
    predict(initialLon, initialLat, durationHours, hasLifejacket = true, isVertical = false) {
        const trajectory = [];
        let currentLon = initialLon;
        let currentLat = initialLat;
        
        const baseCurrentSpeed = 0.5;
        const currentDirection = 60 + Math.random() * 30;
        const baseWindSpeed = 5 + Math.random() * 5;
        const windDirection = 45 + Math.random() * 45;
        
        const windDriftCoeff = hasLifejacket ? 0.025 : 0.03;
        
        const M_PI = Math.PI;
        const deg2rad = M_PI / 180;
        const rad2deg = 180 / M_PI;
        
        let totalDist = 0;
        
        for (let hour = 0; hour <= durationHours; hour++) {
            const time = hour;
            
            const currentVel = baseCurrentSpeed * (1 + 0.2 * Math.sin(time * 0.3));
            const currentDir = currentDirection + 15 * Math.sin(time * 0.25);
            
            const tidalSpeed = 0.3 * Math.sin((time / 12.42) * 2 * M_PI + M_PI / 4);
            const tidalDir = currentDirection + 90 * Math.cos((time / 12.42) * 2 * M_PI);
            
            const windVel = baseWindSpeed * windDriftCoeff;
            const windDir = windDirection + 10 * Math.sin(time * 0.2);
            
            function velToXY(speed, dir) {
                const rad = (90 - dir) * deg2rad;
                return { x: speed * Math.cos(rad), y: speed * Math.sin(rad) };
            }
            
            const currentXY = velToXY(currentVel, currentDir);
            const tidalXY = velToXY(Math.abs(tidalSpeed), tidalSpeed >= 0 ? tidalDir : tidalDir + 180);
            const windXY = velToXY(windVel, windDir);
            
            const totalX = currentXY.x + tidalXY.x + windXY.x;
            const totalY = currentXY.y + tidalXY.y + windXY.y;
            
            const totalSpeed = Math.sqrt(totalX * totalX + totalY * totalY);
            const totalDir = (90 - Math.atan2(totalY, totalX) * rad2deg + 360) % 360;
            
            const dx_km = totalX * 1.852;
            const dy_km = totalY * 1.852;
            
            const lat_center = currentLat * deg2rad;
            const km_per_deg_lat = 111.32;
            const km_per_deg_lon = 111.32 * Math.cos(lat_center);
            
            const dLon = dx_km / km_per_deg_lon;
            const dLat = dy_km / km_per_deg_lat;
            
            let newLon = currentLon + dLon;
            let newLat = currentLat + dLat;
            
            if (this.isOnLand(newLon, newLat)) {
                const constrained = this.constrainToSea(newLon, newLat);
                newLon = constrained.lon;
                newLat = constrained.lat;
            }
            
            totalDist += Math.sqrt(dx_km * dx_km + dy_km * dy_km);
            
            const uncertainty = 0.01 + 0.003 * hour;
            
            trajectory.push({
                time: hour,
                lon: newLon,
                lat: newLat,
                speed_knots: totalSpeed,
                direction: totalDir,
                uncertainty_lon: uncertainty,
                uncertainty_lat: uncertainty
            });
            
            currentLon = newLon;
            currentLat = newLat;
        }
        
        const lastPoint = trajectory[trajectory.length - 1];
        const searchRadiusKm = 2 + 0.5 * durationHours;
        
        return {
            success: true,
            predicted_position: {
                lon: lastPoint.lon,
                lat: lastPoint.lat
            },
            drift_distance_km: totalDist,
            avg_speed_knots: totalDist / (durationHours * 1.852),
            uncertainty_lon_deg: lastPoint.uncertainty_lon,
            uncertainty_lat_deg: lastPoint.uncertainty_lat,
            search_area: {
                center_lon: lastPoint.lon,
                center_lat: lastPoint.lat,
                radius_km: searchRadiusKm,
                area_km2: Math.PI * searchRadiusKm * searchRadiusKm,
                confidence: 0.85,
                n_sigma: 2
            },
            trajectory: trajectory
        };
    }
};

if (typeof module !== 'undefined' && module.exports) {
    module.exports = DriftPrediction;
}