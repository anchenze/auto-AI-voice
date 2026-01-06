# 📦 部署指南

## 🚀 方法一：部署到 Streamlit Cloud（推荐，免费）

### 步骤 1：准备 GitHub 仓库

1. **创建 GitHub 账号**（如果还没有）
   - 访问 [GitHub](https://github.com)
   - 注册账号

2. **创建新仓库**
   - 点击右上角 "+" → "New repository"
   - 仓库名称：`dubbing-automation`（或其他名称）
   - 描述：`🎙️ AI 配音自动化工具`
   - 选择 **Public**（公开）
   - **不要**勾选 "Add a README file"
   - 点击 "Create repository"

3. **上传代码到 GitHub**

```bash
# 在项目目录下执行
git init
git add .
git commit -m "Initial commit: 配音自动化系统"
git branch -M main
git remote add origin https://github.com/anchenze/auto-AI-voice
git push -u origin main
```

### 步骤 2：部署到 Streamlit Cloud

1. **访问 Streamlit Cloud**
   - 打开 [share.streamlit.io](https://share.streamlit.io)
   - 使用 GitHub 账号登录

2. **创建新应用**
   - 点击 "New app"
   - 选择你的仓库：`anchenze/auto-AI-voice`
   - Branch: `main`
   - Main file path: `streamlit_app.py`
   - App URL: 自定义或使用默认

3. **配置密钥（Secrets）**
   - 点击 "Advanced settings"
   - 在 "Secrets" 中添加：

```toml
# .streamlit/secrets.toml 格式
[default]
gemini_api_key = "YOUR_GEMINI_API_KEY"
minimax_api_key = "YOUR_MINIMAX_API_KEY"
minimax_group_id = "YOUR_MINIMAX_GROUP_ID"
ark_api_key = "YOUR_ARK_API_KEY"
ark_model_id = "YOUR_ARK_MODEL_ID"
```

4. **部署**
   - 点击 "Deploy!"
   - 等待 2-3 分钟
   - 完成后会自动跳转到应用页面

5. **分享链接**
   - 复制应用 URL
   - 分享给任何人使用！

---

## 🖥️ 方法二：本地部署

### Windows

1. **安装 Python**
   - 下载 [Python 3.8+](https://www.python.org/downloads/)
   - 安装时勾选 "Add Python to PATH"

2. **安装依赖**
```bash
pip install -r requirements.txt
```

3. **配置文件**
```bash
# 复制示例配置
copy settings.example.json settings.json
copy characters.example.json characters.json

# 编辑 settings.json，填入你的 API Keys
notepad settings.json
```

4. **启动应用**
```bash
streamlit run streamlit_app.py
```

### Linux / macOS

```bash
# 安装依赖
pip3 install -r requirements.txt

# 复制配置
cp settings.example.json settings.json
cp characters.example.json characters.json

# 编辑配置
nano settings.json

# 启动应用
streamlit run streamlit_app.py
```

---

## 🐳 方法三：Docker 部署

### 创建 Dockerfile

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8501

CMD ["streamlit", "run", "streamlit_app.py", "--server.address", "0.0.0.0"]
```

### 构建和运行

```bash
# 构建镜像
docker build -t dubbing-automation .

# 运行容器
docker run -p 8501:8501 \
  -v $(pwd)/settings.json:/app/settings.json \
  -v $(pwd)/output:/app/output \
  dubbing-automation
```

---

## 🔧 配置 Streamlit Cloud 读取 Secrets

修改 `streamlit_app.py`，添加对 Streamlit Secrets 的支持：

```python
# 在文件开头添加
import streamlit as st

# 读取配置时优先使用 Streamlit Secrets
try:
    if hasattr(st, 'secrets') and len(st.secrets) > 0:
        # 从 Streamlit Cloud secrets 读取
        st.session_state.settings = {
            "gemini_api_key": st.secrets.get("gemini_api_key", ""),
            "minimax_api_key": st.secrets.get("minimax_api_key", ""),
            "minimax_group_id": st.secrets.get("minimax_group_id", ""),
            # ... 其他配置
        }
    else:
        # 从本地 settings.json 读取
        with open("settings.json", "r", encoding="utf-8") as f:
            st.session_state.settings.update(json.load(f))
except:
    pass
```

---

## 📊 监控和维护

### Streamlit Cloud
- **查看日志**：在应用管理页面点击 "Manage app" → "Logs"
- **重新部署**：推送新代码到 GitHub，自动重新部署
- **暂停应用**：长时间不用可以暂停节省资源

### 本地部署
- **查看日志**：终端输出
- **后台运行**：使用 `nohup` 或 `screen`
```bash
nohup streamlit run streamlit_app.py &
```

---

## ⚠️ 重要提示

### 安全性
1. **永远不要**将包含真实 API Key 的 `settings.json` 提交到 GitHub
2. 使用 Streamlit Cloud Secrets 存储敏感信息
3. 定期更换 API Keys

### 限制
1. **Streamlit Cloud 免费版限制**：
   - 最多 3 个应用
   - 每月 1GB 存储
   - 共享资源（CPU/内存）

2. **API 限制**：
   - Google Gemini：注意配额
   - MiniMax：按量计费
   - 设置合理的并发限制

### 成本
- Streamlit Cloud：免费
- API 调用：根据使用量计费
- 建议设置每日/每月预算上限

---

## 🆘 常见问题

### 1. 部署后无法访问
- 检查防火墙设置
- 确认端口 8501 已开放

### 2. API Key 无效
- 检查 Secrets 配置格式
- 确认 Key 是否正确复制

### 3. 内存不足
- 减少并发任务数
- 升级 Streamlit Cloud 计划

### 4. 文件上传问题
- Streamlit Cloud 有文件大小限制
- 建议使用外部存储（如 S3）

---

## 📞 获取帮助

- 📖 [Streamlit 文档](https://docs.streamlit.io/)
- 💬 [Streamlit 社区](https://discuss.streamlit.io/)
- 🐛 [提交 Issue](https://github.com/anchenze/auto-AI-voice/issues)

---

✨ 祝部署顺利！

