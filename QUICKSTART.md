# 🚀 快速开始指南

## 选项 1: 一键启动（最简单）

双击运行以下文件:

### `快速启动.bat`
- 自动启动Web服务器
- 自动启动ngrok（如果已配置）
- 自动打开浏览器预览
- **适合**: 已配置好ngrok的用户

### `智能启动器.py`
- 中文图形界面
- 自动检测环境
- 引导配置ngrok
- **适合**: 所有用户，特别是首次配置

## 选项 2: 分步启动

### 第一步: 启动Web服务器

**Windows:**
```bash
python -m http.server 8080
```

**Linux/Mac:**
```bash
python3 -m http.server 8080
```

### 第二步: 本地访问

打开浏览器访问: http://localhost:8080

### 第三步: 远程访问（如需）

**新开一个终端窗口，运行:**
```bash
ngrok http 8080
```

**ngrok会显示类似这样的链接:**
```
Forwarding https://xxxx-xx.ngrok-free.app -> http://localhost:8080
```

**将 `https://xxxx-xx.ngrok-free.app` 分享给需要远程访问的人即可！**

## ⚙️ ngrok配置（如首次使用）

### 获取Authtoken

1. 访问 https://dashboard.ngrok.com/signup 注册（免费）
2. 登录后访问 https://dashboard.ngrok.com/get-started/your-authtoken
3. 复制authtoken

### 配置ngrok

运行以下命令（替换 YOUR_AUTHTOKEN）:

```bash
ngrok config add-authtoken YOUR_AUTHTOKEN
```

## 📱 功能概览

启动后，Web应用包含:

- 🏠 **首页** - 系统概览和功能导航
- 🗺️ **海图** - 交互式地图，展示海南岛周围海域
- 📍 **漂移预测** - 输入位置，预测漂移轨迹
- 🤖 **AI助手** - 深蓝搜救助手（Powered by DeepSeek）

## 🔒 安全提示

- ngrok免费版链接是公开的
- 不要输入敏感个人信息
- 关闭ngrok后链接立即失效
- 重启ngrok后链接会改变

## 📞 故障排除

### Web服务器无法启动

- 端口8080可能被占用
- 尝试更换端口: `python -m http.server 8081`

### ngrok认证失败

- 运行: `ngrok config add-authtoken YOUR_TOKEN`
- 确保token正确且未过期

### 链接打不开

- 检查ngrok是否显示"online"状态
- 检查本地服务器是否仍在运行
- 尝试刷新页面或重启ngrok

## 📁 文件说明

- `index.html` - Web应用主页面
- `启动Web版.py` - 带引导的启动器
- `智能启动器.py` - 智能启动器
- `快速启动.bat` - 一键启动脚本
- `ngrok.yml` - ngrok配置文件模板
- `远程访问配置指南.md` - 详细配置说明

## 💡 提示

1. **保持运行**: 访问期间不要关闭Web服务器和ngrok窗口
2. **固定链接**: 免费版不支持固定链接，付费版可以
3. **多设备访问**: 同一链接可同时被多人访问

---

**享受远程访问！有任何问题请查看详细配置指南 📖**
