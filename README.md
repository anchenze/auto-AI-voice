# 🎙️ 配音自动化全流程管理系统

一个基于 Streamlit 的智能配音自动化工具，支持 AI 剧本分析、角色管理和自动配音生成。

## ✨ 功能特点

### 📋 剧本管理
- 🔍 自动扫描识别剧本集数
- ✅ 多集数批量选择
- 📂 一键打开输出文件夹

### 👥 角色管理
- ➕ 新增自定义角色
- ✏️ 编辑角色语音参数
- 🎨 支持多种语音供应商（MiniMax 国内/海外版、Edge-TTS）
- 🎛️ 精细调节：语速、音量、音调、情绪、音色等

### 🎬 流水线执行
- 🤖 AI 智能分析剧本（支持 Google Gemini 和火山方舟豆包）
- ✂️ 可选去除旁白功能
- 🎵 自动配音生成和文件整理
- 🚀 一键全自动执行

### 📊 实时日志
- ⚫ 高对比度黑底彩色终端
- 🟢 绿色旁白 | 🔴 红色对话 | 🔵 蓝色独白
- 📏 大字体（20px）易于阅读
- 📜 800px 高度日志显示区

## 🚀 快速开始

### 在线使用（推荐）

直接访问 Streamlit Cloud 部署的版本：
👉 **[在线使用链接]** _(部署中，即将上线)_

### 本地运行

1. **克隆仓库**
```bash
git clone https://github.com/anchenze/auto-AI-voice.git
cd auto-AI-voice
```

2. **安装依赖**
```bash
pip install -r requirements.txt
```

3. **准备配置文件**

创建 `settings.json`：
```json
{
    "gemini_api_key": "YOUR_GEMINI_API_KEY",
    "minimax_group_id": "YOUR_MINIMAX_GROUP_ID",
    "minimax_api_key": "YOUR_MINIMAX_API_KEY",
    "minimax_region": "domestic",
    "ark_api_key": "YOUR_ARK_API_KEY",
    "ark_model_id": "YOUR_ARK_MODEL_ID",
    "llm_provider": "gemini",
    "gemini_model": "Gemini 2.5 Flash",
    "minimax_model": "speech-2.6-turbo",
    "project_name": "我的项目"
}
```

创建 `characters.json`（角色配置示例）：
```json
{
    "roles": [
        {
            "name": "旁白",
            "provider": "minimax_domestic",
            "voice_model": "speech-2.6-hd",
            "voice_id": "male-qn-qingse",
            "speed": 1.0,
            "vol": 1.0,
            "pitch": 0,
            "emotion": "",
            "voice_pitch": 0,
            "voice_intensity": 0,
            "voice_timbre": 0,
            "description": "标准讲述人"
        }
    ]
}
```

准备 `test_script.txt`（你的剧本文件）：
```text
第1集

旁白：
这是一个故事的开始...

"你好，世界！"
```

4. **启动应用**
```bash
streamlit run streamlit_app.py
```

5. **访问应用**
打开浏览器访问 `http://localhost:8501`

## 📖 使用指南

### 1. 配置 API

在侧边栏中配置：
- **项目名称**：输出文件夹名称
- **LLM 供应商**：选择 Google Gemini 或火山方舟（豆包）
- **API Keys**：填写相应的 API 密钥
- **MiniMax 配置**：配音服务设置

### 2. 扫描剧本

- 准备好 `test_script.txt` 剧本文件
- 点击"扫描剧本集数"识别所有集数
- 勾选需要处理的集数

### 3. 管理角色

- **新增角色**：设置角色名称和语音参数
- **编辑角色**：调整现有角色的配置
- 支持多种语音供应商和详细参数

### 4. 执行任务

**单步执行**：
- Step 1: AI 分析 - 识别对话、独白和旁白
- Step 2: 去除旁白 - 可选步骤
- Step 3: 配音整理 - 生成音频文件

**一键全自动**：
- 自动执行所有步骤
- 实时查看日志输出

### 5. 查看结果

生成的音频文件在 `output/项目名/集数/` 目录下

## 🔑 API 密钥获取

### Google Gemini
1. 访问 [Google AI Studio](https://makersuite.google.com/app/apikey)
2. 创建 API Key
3. 复制并粘贴到配置中

### MiniMax
1. 访问 [MiniMax 官网](https://www.minimaxi.com/)
2. 注册并获取 API Key 和 Group ID
3. 配置到应用中

### 火山方舟（豆包）
1. 访问 [火山方舟](https://console.volcengine.com/ark)
2. 创建推理接入点
3. 获取 API Key 和 Endpoint ID

## 🎨 界面预览

```
┌──────────────────────────┬──────────────────────────┐
│  左侧 (50%)               │  右侧 (50%)              │
│  🎛️ 功能控制面板         │  📊 系统日志             │
│                          │                          │
│  ▼ 📋 集数管理            │  实时彩色日志显示         │
│  ▶ 👥 角色管理            │  🟢 绿色旁白             │
│  ▶ 🎬 流水线执行          │  🔴 红色对话             │
│                          │  🔵 蓝色独白             │
└──────────────────────────┴──────────────────────────┘
```

## 🛠️ 技术栈

- **前端框架**：Streamlit
- **AI 模型**：Google Gemini / 火山方舟（豆包）
- **语音合成**：MiniMax TTS / Edge-TTS
- **语言**：Python 3.8+

## 📝 配置说明

### LLM 模型选项
- Gemini 3 Pro / Flash（最新最强）
- Gemini 2.5 Pro / Flash（性价比高）
- Gemini 2.0 Flash（稳定版本）
- 火山方舟豆包（国内访问友好）

### TTS 模型选项
- MiniMax 国内版：`speech-2.6-hd` / `speech-2.6-turbo`
- MiniMax 海外版：支持海外服务器
- Edge-TTS：免费语音合成服务

### 情绪选项
- auto（自动）
- follow（跟随系统分析）
- happy（高兴）
- sad（悲伤）
- angry（愤怒）
- fearful（害怕）
- disgusted（厌恶）
- surprised（惊讶）
- calm（中性）
- fluent（生动）
- whisper（低语）

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📄 许可证

MIT License

## ⚠️ 注意事项

1. **API 费用**：使用 Google Gemini 和 MiniMax 可能产生费用，请注意配额
2. **网络要求**：使用 Gemini 需要科学上网
3. **文件安全**：不要将包含 API Key 的 `settings.json` 提交到公开仓库
4. **剧本格式**：确保剧本文件使用 UTF-8 编码

## 📞 支持

- 📧 Email: anchenze@example.com
- 💬 Issues: [GitHub Issues](https://github.com/anchenze/auto-AI-voice/issues)

## 🎉 致谢

感谢以下开源项目和服务：
- [Streamlit](https://streamlit.io/)
- [Google Generative AI](https://ai.google.dev/)
- [MiniMax](https://www.minimaxi.com/)
- [Edge-TTS](https://github.com/rany2/edge-tts)

---

⭐ 如果这个项目对你有帮助，请给个 Star！
