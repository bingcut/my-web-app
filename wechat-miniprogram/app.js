App({
  onLaunch: function () {
    console.log('海洋漂移预测小程序启动')
  },
  
  onShow: function () {
    console.log('小程序显示')
  },
  
  onHide: function () {
    console.log('小程序隐藏')
  },
  
  globalData: {
    userInfo: null,
    baseUrl: 'http://localhost:8000/api/v1',
    HAINAN_CENTER: { lat: 19.0, lng: 110.0 },
    HAINAN_BOUNDS: [[17.5, 108.3], [20.5, 111.7]]
  },
  
  request: function (options) {
    const baseUrl = this.globalData.baseUrl
    return new Promise((resolve, reject) => {
      wx.request({
        url: baseUrl + options.url,
        method: options.method || 'GET',
        data: options.data || {},
        header: {
          'Content-Type': 'application/json'
        },
        success: (res) => {
          if (res.statusCode === 200) {
            resolve(res.data)
          } else {
            reject(res)
          }
        },
        fail: (err) => {
          reject(err)
        }
      })
    })
  }
})