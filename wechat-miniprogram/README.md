# 海洋漂移预测微信小程序

## 项目简介

本项目是一个基于微信小程序的海洋漂移预测系统，主要功能包括：

- 🗺️ 实时海图展示（海南岛周围30海里）
- 📍 遇险人员漂移预测
- 🤖 AI智能问答助手
- 📋 预测历史记录

## 项目结构

```
wechat-miniprogram/
├── app.json          # 小程序配置
├── app.js            # 小程序入口
├── app.wxss          # 全局样式
├── pages/
│   ├── index/        # 首页
│   ├── map/          # 海图页面
│   ├── ai/           # AI助手页面
│   └── history/      # 历史记录页面
└── images/           # 图标资源（需自行添加）
```

## 开发环境要求

1. **微信开发者工具** - 用于开发和调试
2. **后端服务** - 需要启动后端API服务

## 快速开始

### 1. 启动后端服务

```bash
cd ../
python 06_api_server.py --port 8888
```

### 2. 修改后端地址

编辑 `app.js` 中的 `baseUrl` 配置：

```javascript
globalData: {
    baseUrl: 'http://localhost:8888/api/v1',  // 修改为实际后端地址
    // ...
}
```

### 3. 添加图标资源

在 `images/` 目录下添加以下图标文件（PNG格式，大小建议81x81）：
- home.png / home-active.png
- map.png / map-active.png
- ai.png / ai-active.png
- history.png / history-active.png
- green-marker.png（绿色标记）
- red-marker.png（红色标记）

### 4. 使用微信开发者工具

1. 打开微信开发者工具
2. 选择"导入项目"
3. 选择 `wechat-miniprogram` 目录
4. 配置AppID（测试可使用测试号）
5. 点击"编译"运行

## 功能说明

### 首页
- 展示海洋环境实时数据
- 快捷入口导航
- 系统状态显示

### 海图页面
- 地图展示（支持多底图切换）
- 初始位置标记（绿色）
- 预测位置标记（红色）
- 漂移轨迹显示
- 搜索区域圆

### AI助手页面
- 智能问答功能
- 对话历史记录
- 实时状态显示

### 历史记录页面
- 预测记录列表
- 记录详情查看

## API接口

- `POST /api/v1/predict` - 漂移预测
- `POST /api/v1/environmental-data` - 获取海洋环境数据
- `POST /api/v1/ai/chat` - AI问答
- `GET /api/v1/ai/health` - AI服务状态

## 注意事项

1. **域名配置**：正式发布需要配置合法域名
2. **HTTPS**：线上环境需要使用HTTPS协议
3. **服务器部署**：后端服务需要部署到公网服务器

## 技术栈

- 微信小程序原生开发
- 小程序地图组件
- FastAPI后端服务
- DeepSeek AI接口

## 开发说明

开发过程中遇到问题可以查看微信开发者工具的调试面板，注意：

1. 确保后端服务正常运行
2. 检查网络请求是否成功
3. 确认小程序配置正确