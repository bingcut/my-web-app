const app = getApp()

Page({
  data: {
    centerLat: 19.0,
    centerLng: 110.0,
    currentBasemap: 'satellite',
    basemapNames: {
      satellite: '卫星影像',
      enc: '电子海图',
      oceanEnv: '海洋底图'
    },
    markers: [],
    polylines: [],
    circles: [],
    showInputPanel: false,
    initialLat: '',
    initialLon: '',
    driftHours: '24',
    predictionResult: null
  },

  onLoad: function () {
    this.loadInitialMarkers()
  },

  loadInitialMarkers: function () {
    this.setData({
      markers: []
    })
  },

  toggleBasemap: function () {
    const basemaps = ['satellite', 'enc', 'oceanEnv']
    const currentIndex = basemaps.indexOf(this.data.currentBasemap)
    const nextIndex = (currentIndex + 1) % basemaps.length
    this.setData({
      currentBasemap: basemaps[nextIndex]
    })
    wx.showToast({
      title: `已切换到${this.data.basemapNames[basemaps[nextIndex]]}`,
      icon: 'none'
    })
  },

  openInputPanel: function () {
    this.setData({
      showInputPanel: true
    })
  },

  closeInputPanel: function () {
    this.setData({
      showInputPanel: false
    })
  },

  onLatInput: function (e) {
    this.setData({
      initialLat: e.detail.value
    })
  },

  onLonInput: function (e) {
    this.setData({
      initialLon: e.detail.value
    })
  },

  onHoursInput: function (e) {
    this.setData({
      driftHours: e.detail.value
    })
  },

  startPrediction: function () {
    const lat = parseFloat(this.data.initialLat)
    const lon = parseFloat(this.data.initialLon)
    const hours = parseInt(this.data.driftHours) || 24

    if (!lat || !lon) {
      wx.showToast({
        title: '请输入完整位置',
        icon: 'none'
      })
      return
    }

    wx.showLoading({
      title: '预测中...'
    })

    app.request({
      url: '/predict',
      method: 'POST',
      data: {
        lat: lat,
        lon: lon,
        hours: hours
      }
    }).then(res => {
      wx.hideLoading()
      if (res.success) {
        this.showPredictionResult(res)
      } else {
        wx.showToast({
          title: res.message || '预测失败',
          icon: 'none'
        })
      }
    }).catch(err => {
      wx.hideLoading()
      console.error('预测失败:', err)
      wx.showToast({
        title: '预测失败，请重试',
        icon: 'none'
      })
    })
  },

  showPredictionResult: function (result) {
    const initialPos = {
      latitude: result.data.initial_position.lat,
      longitude: result.data.initial_position.lon,
      iconPath: '/images/green-marker.png',
      width: 40,
      height: 40
    }

    const predPos = {
      latitude: result.data.predicted_position.lat,
      longitude: result.data.predicted_position.lon,
      iconPath: '/images/red-marker.png',
      width: 40,
      height: 40
    }

    const trajectory = result.data.trajectory.map(t => ({
      latitude: t.lat_mean,
      longitude: t.lon_mean
    }))

    const searchRadius = result.data.search_area.radius_km * 1000
    const searchCircle = {
      latitude: result.data.predicted_position.lat,
      longitude: result.data.predicted_position.lon,
      radius: searchRadius,
      color: '#ffa500',
      fillColor: 'rgba(255, 165, 0, 0.2)',
      strokeWidth: 2
    }

    this.setData({
      markers: [initialPos, predPos],
      polylines: [{
        points: trajectory,
        color: '#00d4ff',
        width: 3,
        dottedLine: true
      }],
      circles: [searchCircle],
      showInputPanel: false,
      predictionResult: {
        lat: result.data.predicted_position.lat,
        lon: result.data.predicted_position.lon,
        latStr: result.data.predicted_position.lat.toFixed(4),
        lonStr: result.data.predicted_position.lon.toFixed(4),
        distance: result.data.search_area.distance_km,
        distanceStr: result.data.search_area.distance_km.toFixed(2),
        confidence: result.data.search_area.confidence
      }
    })

    this.setData({
      centerLat: (initialPos.latitude + predPos.latitude) / 2,
      centerLng: (initialPos.longitude + predPos.longitude) / 2
    })

    this.saveToHistory(result)
  },

  saveToHistory: function (result) {
    const history = wx.getStorageSync('prediction_history') || []
    const record = {
      time: new Date().toLocaleString('zh-CN'),
      status: 'success',
      startLat: result.data.initial_position.lat,
      startLon: result.data.initial_position.lon,
      startLatStr: result.data.initial_position.lat.toFixed(4),
      startLonStr: result.data.initial_position.lon.toFixed(4),
      endLat: result.data.predicted_position.lat,
      endLon: result.data.predicted_position.lon,
      endLatStr: result.data.predicted_position.lat.toFixed(4),
      endLonStr: result.data.predicted_position.lon.toFixed(4),
      hours: this.data.driftHours,
      distance: result.data.search_area.distance_km.toFixed(2),
      confidence: result.data.search_area.confidence
    }
    history.unshift(record)
    wx.setStorageSync('prediction_history', history.slice(0, 20))
  },

  closeResult: function () {
    this.setData({
      predictionResult: null
    })
  },

  refreshData: function () {
    wx.showToast({
      title: '数据已刷新',
      icon: 'none'
    })
    this.loadInitialMarkers()
  },

  clearMarkers: function () {
    this.setData({
      markers: [],
      polylines: [],
      circles: [],
      predictionResult: null
    })
    wx.showToast({
      title: '标记已清除',
      icon: 'none'
    })
  },

  onMarkerTap: function (e) {
    console.log('Marker tapped:', e)
  },

  goToIndex: function () {
    wx.navigateTo({
      url: '/pages/index/index'
    })
  },

  goToMap: function () {
    // 已经在地图页面
  },

  goToAI: function () {
    wx.navigateTo({
      url: '/pages/ai/ai'
    })
  },

  goToHistory: function () {
    wx.navigateTo({
      url: '/pages/history/history'
    })
  }
})