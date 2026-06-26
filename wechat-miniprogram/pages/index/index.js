const app = getApp()

Page({
  data: {
    windSpeed: '--',
    currentSpeed: '--',
    waterTemp: '--'
  },

  onLoad: function () {
    this.fetchOceanData()
  },

  fetchOceanData: function () {
    app.request({
      url: '/environmental-data',
      method: 'POST',
      data: {
        lat: 19.0,
        lon: 110.0
      }
    }).then(res => {
      if (res.success) {
        this.setData({
          windSpeed: res.data.wind_speed.toFixed(1),
          currentSpeed: res.data.current_speed.toFixed(1),
          waterTemp: res.data.water_temp.toFixed(1)
        })
      }
    }).catch(err => {
      console.error('获取海洋数据失败:', err)
    })
  },

  goToMap: function () {
    wx.switchTab({
      url: '/pages/map/map'
    })
  },

  goToPredict: function () {
    wx.switchTab({
      url: '/pages/map/map'
    })
    wx.showToast({
      title: '请在地图页面输入位置',
      icon: 'none'
    })
  },

  goToAI: function () {
    wx.navigateTo({
      url: '/pages/ai/ai'
    })
  },

  goToIndex: function () {
    // 已经在首页
  },

  goToHistory: function () {
    wx.navigateTo({
      url: '/pages/history/history'
    })
  }
})