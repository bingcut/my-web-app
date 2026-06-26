# 协作开发指南

## 1. 环境准备

### 1.1 安装必要工具

```bash
# 安装Git
# Windows: https://git-scm.com/download/win
# macOS: brew install git
# Linux: sudo apt install git

# 安装Python依赖
pip install fastapi uvicorn numpy requests
```

### 1.2 配置Git

```bash
# 配置用户名和邮箱
git config --global user.name "Your Name"
git config --global user.email "your.email@example.com"

# 配置SSH密钥（推荐）
ssh-keygen -t ed25519 -C "your.email@example.com"
# 将 ~/.ssh/id_ed25519.pub 添加到 GitHub
```

### 1.3 克隆仓库

```bash
# GitHub
git clone git@github.com:your-username/hainan-drift-prediction.git

# 进入项目目录
cd hainan-drift-prediction
```

### 1.4 设置环境变量

创建 `.env` 文件（已在 `.gitignore` 中排除）：

```bash
cp .env.example .env
```

编辑 `.env` 文件，填入你的API Key：

```env
DEEPSEEK_API_KEY=your-api-key-here
DEEPSEEK_API_URL=https://api.deepseek.com/v1/chat/completions
DEEPSEEK_MODEL=deepseek-chat

SERVER_HOST=0.0.0.0
SERVER_PORT=8000

LOG_LEVEL=INFO
```

---

## 2. 分支策略

### 2.1 分支结构

```
main                    # 稳定版本，仅用于发布
└── develop             # 开发主分支，所有功能合并到此
    ├── feature/login   # 新功能分支
    ├── feature/map     # 新功能分支
    ├── bugfix/xxx      # Bug修复分支
    └── hotfix/xxx      # 紧急修复分支
```

### 2.2 分支命名规范

| 类型 | 格式 | 示例 |
|------|------|------|
| 功能开发 | feature/功能名称 | feature/ai-chat |
| Bug修复 | bugfix/问题描述 | bugfix/predict-failure |
| 紧急修复 | hotfix/问题描述 | hotfix/api-key-expired |
| 文档更新 | docs/文档名称 | docs/api-spec |
| 重构 | refactor/模块名称 | refactor/predict-algorithm |

### 2.3 工作流程

```bash
# 从develop拉取最新代码
git checkout develop
git pull origin develop

# 创建新功能分支
git checkout -b feature/your-feature-name

# 开发代码，提交更改
git add .
git commit -m "feat: 描述你的功能"

# 推送分支到远程
git push origin feature/your-feature-name

# 创建Pull Request/Merge Request
# 在GitHub上创建PR，等待审核

# 审核通过后合并到develop
git checkout develop
git pull origin develop
git merge --no-ff feature/your-feature-name
git push origin develop

# 删除本地分支
git branch -d feature/your-feature-name
```

### 2.4 保护分支

- main分支：需要PR审核，禁止直接推送，启用强制推送保护
- develop分支：需要PR审核，禁止直接推送

### 2.5 分支生命周期

| 阶段 | 操作 | 说明 |
|------|------|------|
| 创建 | git checkout -b | 从develop分支创建 |
| 开发 | git commit | 频繁提交小变更 |
| 推送 | git push origin | 推送到远程仓库 |
| 审核 | 创建PR | 等待代码审查 |
| 合并 | git merge --no-ff | 合并到develop |
| 删除 | git branch -d | 删除本地和远程分支 |

---

## 3. 提交规范

### 3.1 提交信息格式

```
类型: 描述

详细说明（可选）

关联的Issue编号（可选）
```

### 3.2 提交类型

| 类型 | 说明 | 示例 |
|------|------|------|
| feat | 新功能 | feat: 添加AI助手功能 |
| fix | Bug修复 | fix: 修复预测失败问题 |
| docs | 文档更新 | docs: 更新API规格说明 |
| style | 代码格式 | style: 优化代码缩进 |
| refactor | 代码重构 | refactor: 重构预测算法 |
| test | 测试相关 | test: 添加单元测试 |
| chore | 构建/工具 | chore: 更新依赖版本 |

### 3.3 提交示例

```bash
# 简单提交
git commit -m "feat: 添加AI助手功能，集成DeepSeek API"

# 带详细说明的提交
git commit -m "fix: 修复移动端地图不显示问题

问题原因：移动端地图容器高度未设置
解决方案：
1. 设置地图容器高度为350px
2. 优化初始化时机
3. 添加备选地图图层"
```

---

## 4. 代码规范

### 4.1 Python代码规范

- 使用PEP 8规范
- 使用类型提示（Type Hints）
- 函数和变量命名使用蛇形命名法（snake_case）
- 类命名使用大驼峰命名法（CamelCase）
- 保持代码简洁，避免过长的函数和类

### 4.2 JavaScript代码规范

- 使用ES6+语法
- 变量声明使用const和let，避免使用var
- 函数使用箭头函数（Arrow Functions）
- 使用模板字符串（Template Literals）
- 保持代码风格一致

### 4.3 CSS代码规范

- 使用语义化的类名
- 使用BEM命名规范（Block__Element--Modifier）
- 避免使用!important
- 使用CSS变量管理颜色和尺寸

---

## 5. 开发流程

### 5.1 开发前准备

1. 确认Issue已分配给你
2. 从develop分支创建新分支
3. 编写代码前先编写测试（TDD）

### 5.2 开发中

1. 保持提交频率合理（每个功能点一个提交）
2. 编写清晰的代码注释
3. 测试功能是否正常

### 5.3 开发完成

1. 确保所有测试通过
2. 更新相关文档
3. 创建Pull Request

### 5.4 代码审核

1. 审核者检查代码质量和功能实现
2. 提出修改建议
3. 开发者根据建议修改代码

### 5.5 合并代码

1. 审核通过后合并到develop分支
2. 删除功能分支

---

## 6. 权限管理

### 6.1 仓库权限角色

| 角色 | 权限 | 适用人员 |
|------|------|----------|
| 管理员 | 所有权限，包括仓库设置和删除 | 项目负责人 |
| 维护者 | 推送代码、管理PR、保护分支 | 核心开发者 |
| 贡献者 | 创建PR、评论、提交Issue | 外部贡献者 |
| 只读 | 查看代码、提交Issue | 观察者 |

### 6.2 权限申请流程

1. 贡献者向管理员发送加入请求
2. 管理员审核并分配权限
3. 贡献者接受邀请并开始开发

### 6.3 安全注意事项

- 不要共享个人访问令牌（PAT）
- 使用SSH密钥代替密码认证
- 定期轮换SSH密钥
- 遵守最小权限原则

---

## 7. 环境配置

### 7.1 开发环境

```bash
# 安装依赖
pip install -r requirements.txt

# 运行开发服务器
python 06_api_server.py

# 访问 http://localhost:8000
```

### 7.2 测试环境

```bash
# 运行测试
python -m pytest tests/

# 检查代码质量
flake8 .
```

### 7.3 生产环境

```bash
# 使用uvicorn运行
uvicorn 06_api_server:app --host 0.0.0.0 --port 8000

# 使用nginx反向代理（推荐）
# 配置参考部署文档
```

---

## 8. 协作工具

### 8.1 代码托管

- GitHub: 主仓库
- 镜像仓库（可选）

### 8.2 项目管理

- GitHub Issues: 任务跟踪
- GitHub Projects: 项目看板

### 8.3 代码审核

- GitHub Pull Requests: 代码审查

### 8.4 沟通工具

- Discord/Slack: 实时沟通
- 邮件: 正式通知

---

## 9. 常见问题

### 9.1 冲突解决

```bash
# 拉取远程代码时发生冲突
git pull origin develop

# 解决冲突后提交
git add .
git commit -m "fix: 解决合并冲突"
git push origin develop
```

### 9.2 回滚提交

```bash
# 撤销最近一次提交（保留代码）
git reset --soft HEAD~1

# 撤销最近一次提交（丢弃代码）
git reset --hard HEAD~1

# 强制推送到远程（谨慎使用）
git push origin develop --force
```

### 9.3 忽略已跟踪的文件

```bash
# 暂时忽略（下次提交不包含）
git update-index --assume-unchanged .env

# 恢复跟踪
git update-index --no-assume-unchanged .env
```

---

## 10. 注意事项

1. 不要直接推送到main分支，必须通过Pull Request
2. 不要在develop分支直接开发，使用功能分支
3. 保护敏感信息，API Key等敏感数据必须放在.env文件中
4. 提交前测试，确保代码能正常运行
5. 编写文档，新增功能需要更新相关文档
6. 保持分支干净，定期清理已合并的分支
7. 遵守提交规范，使用统一的提交格式

---

## 附录

### A. Git命令速查表

| 命令 | 说明 |
|------|------|
| git status | 查看工作区状态 |
| git log | 查看提交历史 |
| git diff | 查看更改内容 |
| git checkout -b <branch> | 创建并切换分支 |
| git merge <branch> | 合并分支 |
| git branch -d <branch> | 删除分支 |
| git stash | 暂存工作区 |
| git stash pop | 恢复暂存 |

### B. .env文件示例

```env
# AI配置
DEEPSEEK_API_KEY=your-api-key
DEEPSEEK_API_URL=https://api.deepseek.com/v1/chat/completions
DEEPSEEK_MODEL=deepseek-chat

# 服务器配置
SERVER_HOST=0.0.0.0
SERVER_PORT=8000

# 日志配置
LOG_LEVEL=INFO
```

### C. 协作者加入流程

1. 项目负责人创建远程仓库（GitHub）
2. 项目负责人邀请协作者（Settings -> Collaborators）
3. 协作者接受邀请
4. 协作者克隆仓库并设置环境
5. 开始开发

### D. 代码审查清单

- 代码是否符合规范
- 是否有足够的注释
- 是否包含测试用例
- 是否更新了相关文档
- 是否存在潜在的安全风险
- 是否处理了异常情况

---

文档结束