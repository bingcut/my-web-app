Page({
  data: {
    aiOnline: true,
    messages: [
      {
        type: 'ai',
        content: '您好！我是深蓝搜救助手，由DeepSeek提供AI支持。我可以帮助您了解海洋漂移预测原理、搜救流程等相关知识。请问有什么问题？'
      }
    ],
    inputText: '',
    isLoading: false,
    scrollToId: ''
  },

  onInput(e) {
    this.setData({
      inputText: e.detail.value
    })
  },

  sendMessage() {
    const text = this.data.inputText.trim()
    if (!text || this.data.isLoading) return

    const newMessages = [...this.data.messages, {
      type: 'user',
      content: text
    }]

    this.setData({
      messages: newMessages,
      inputText: '',
      isLoading: true
    })

    setTimeout(() => {
      const aiResponse = this.generateResponse(text)
      const updatedMessages = [...newMessages, {
        type: 'ai',
        content: aiResponse
      }]

      this.setData({
        messages: updatedMessages,
        isLoading: false,
        scrollToId: `msg-${updatedMessages.length - 1}`
      })
    }, 1500)
  },

  generateResponse(question) {
    const responses = {
      '漂移': '海洋漂移预测是基于海洋环境数据（如风速、海流、水温等），结合物理模型对物体在海洋中的运动轨迹进行预测的技术。',
      '搜救': '海上搜救流程通常包括：1. 接收求救信号；2. 定位目标位置；3. 派遣搜救力量；4. 实施救援行动。',
      '范围': '本系统覆盖海南岛周边30海里范围，经度范围108.3°E - 111.7°E，纬度范围17.5°N - 20.5°N。',
      '环境': '当前海洋环境数据包括：风速12节，海流0.8节，水温28°C。这些数据会实时更新。',
      '帮助': '我可以帮助您了解海洋漂移预测原理、搜救流程、覆盖范围以及当前海洋环境数据等信息。'
    }

    for (const [key, response] of Object.entries(responses)) {
      if (question.includes(key)) {
        return response
      }
    }

    return '感谢您的提问！我是深蓝搜救助手，由DeepSeek提供AI支持。关于海洋搜救和漂移预测的相关问题，我很乐意为您解答。'
  },

  goToIndex() {
    wx.navigateTo({
      url: '/pages/index/index'
    })
  },

  goToMap() {
    wx.navigateTo({
      url: '/pages/map/map'
    })
  },

  goToAI() {
    // 当前页面
  },

  goToHistory() {
    wx.navigateTo({
      url: '/pages/history/history'
    })
  }
})