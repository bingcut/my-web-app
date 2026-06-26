Page({
  data: {
    historyList: []
  },

  onLoad: function () {
    this.loadHistory()
  },

  onShow: function () {
    this.loadHistory()
  },

  loadHistory: function () {
    const history = wx.getStorageSync('prediction_history') || []
    this.setData({
      historyList: history
    })
  },

  viewDetail: function (e) {
    const index = e.currentTarget.dataset.index
    const item = this.data.historyList[index]
    wx.showModal({
      title: '预测详情',
      content: `起始位置: ${item.startLatStr || item.startLat}°N, ${item.startLonStr || item.startLon}°E\n预测位置: ${item.endLatStr || item.endLat}°N, ${item.endLonStr || item.endLon}°E\n漂移时间: ${item.hours}小时\n漂移距离: ${item.distance}km\n置信度: ${item.confidence}%`,
      showCancel: false,
      confirmText: '知道了'
    })
  },

  goToMap: function () {
    wx.navigateTo({
      url: '/pages/map/map'
    })
  },

  goToIndex: function () {
    wx.navigateTo({
      url: '/pages/index/index'
    })
  },

  goToAI: function () {
    wx.navigateTo({
      url: '/pages/ai/ai'
    })
  },

  goToHistory: function () {
    // 已经在历史记录页面
  }
})