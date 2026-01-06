import streamlit as st
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

# 设置默认编码为 UTF-8（Windows 兼容）
if sys.platform == "win32":
    import locale
    if locale.getpreferredencoding().upper() != 'UTF-8':
        os.environ["PYTHONIOENCODING"] = "utf-8"

# 页面配置
st.set_page_config(
    page_title="配音自动化全流程管理系统",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 初始化 session_state
if 'settings' not in st.session_state:
    st.session_state.settings = {
        "gemini_api_key": "",
        "minimax_group_id": "",
        "minimax_api_key": "",
        "minimax_region": "domestic",
        "ark_api_key": "",
        "ark_model_id": "doubao-1-5-pro-32k-250115",
        "llm_provider": "gemini",
        "project_name": "未命名项目",
        "gemini_model": "Gemini 2.5 Flash",
        "minimax_model": "speech-2.6-turbo"
    }
    # 加载配置
    if os.path.exists("settings.json"):
        try:
            with open("settings.json", "r", encoding="utf-8") as f:
                st.session_state.settings.update(json.load(f))
        except:
            pass

if 'characters' not in st.session_state:
    st.session_state.characters = {"roles": []}
    if os.path.exists("characters.json"):
        try:
            with open("characters.json", "r", encoding="utf-8") as f:
                st.session_state.characters = json.load(f)
        except:
            pass

if 'episodes' not in st.session_state:
    st.session_state.episodes = []
    if os.path.exists("step0_episodes.json"):
        try:
            with open("step0_episodes.json", "r", encoding="utf-8") as f:
                st.session_state.episodes = json.load(f)
        except:
            pass

if 'selected_episodes' not in st.session_state:
    st.session_state.selected_episodes = []

if 'logs' not in st.session_state:
    st.session_state.logs = []

if 'current_process' not in st.session_state:
    st.session_state.current_process = None

# 辅助函数
def save_settings():
    """保存设置到文件"""
    try:
        with open("settings.json", "w", encoding="utf-8") as f:
            json.dump(st.session_state.settings, f, ensure_ascii=False, indent=4)
        st.success("✅ API 设置已保存")
    except Exception as e:
        st.error(f"❌ 保存设置失败: {e}")

def save_characters():
    """保存角色配置到文件"""
    try:
        with open("characters.json", "w", encoding="utf-8") as f:
            json.dump(st.session_state.characters, f, ensure_ascii=False, indent=4)
    except Exception as e:
        st.error(f"❌ 保存角色失败: {e}")

def refresh_episodes():
    """刷新集数列表"""
    if not os.path.exists("step0_episodes.json"):
        st.warning("⚠️ 请先运行'扫描剧本集数'")
        return
    try:
        with open("step0_episodes.json", "r", encoding="utf-8") as f:
            st.session_state.episodes = json.load(f)
        st.success(f"✅ 已加载 {len(st.session_state.episodes)} 个集数")
    except Exception as e:
        st.error(f"❌ 刷新失败: {e}")

def run_script_sync(script_name, selected_eps=[]):
    """同步执行脚本"""
    st.session_state.logs.append(f"{'='*60}")
    st.session_state.logs.append(f"🚀 [启动] {script_name}")
    st.session_state.logs.append(f"📋 集数: {', '.join(selected_eps) if selected_eps else '全部'}")
    st.session_state.logs.append(f"{'='*60}")
    
    # 设置环境变量以确保正确的编码
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    
    args = [sys.executable, "-u", script_name] + selected_eps
    try:
        process = subprocess.Popen(
            args,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env
        )
        
        for line in process.stdout:
            cleaned_line = line.strip()
            if cleaned_line:  # 只添加非空行
                st.session_state.logs.append(cleaned_line)
        
        process.wait()
        st.session_state.logs.append(f"{'-'*60}")
        if process.returncode == 0:
            st.session_state.logs.append(f"✅ [完成] {script_name} - 执行成功")
            st.session_state.logs.append(f"")  # 空行分隔
            return True
        else:
            st.session_state.logs.append(f"❌ [失败] {script_name} (返回码: {process.returncode})")
            st.session_state.logs.append(f"")
            return False
    except Exception as e:
        st.session_state.logs.append(f"❌ [错误] {e}")
        st.session_state.logs.append(f"")
        return False

# ==================== 主界面 ====================
st.title("🎙️ 配音自动化全流程管理系统")
st.markdown("---")

# 侧边栏 - API 配置
with st.sidebar:
    st.header("⚙️ 配置管理")
    
    # 项目设置
    with st.expander("📁 项目设置", expanded=True):
        project_name = st.text_input(
            "项目名称 (输出文件夹名)", 
            value=st.session_state.settings.get("project_name", "未命名项目"),
            key="project_name_input"
        )
        if project_name != st.session_state.settings.get("project_name"):
            st.session_state.settings["project_name"] = project_name
    
    # API 配置
    with st.expander("🔑 API 设置", expanded=False):
        llm_provider = st.selectbox(
            "LLM 供应商",
            options=["gemini", "ark"],
            format_func=lambda x: "Google Gemini" if x == "gemini" else "火山方舟 (豆包)",
            index=0 if st.session_state.settings.get("llm_provider") == "gemini" else 1,
            key="llm_provider_select"
        )
        st.session_state.settings["llm_provider"] = llm_provider
        
        if llm_provider == "gemini":
            gemini_key = st.text_input(
                "Gemini API Key",
                value=st.session_state.settings.get("gemini_api_key", ""),
                type="password",
                key="gemini_key_input"
            )
            st.session_state.settings["gemini_api_key"] = gemini_key
            
            gemini_model = st.selectbox(
                "Gemini 模型",
                options=[
                    "Gemini 3 Pro",
                    "Gemini 3 Flash",
                    "Gemini 2.5 Pro",
                    "Gemini 2.5 Flash",
                    "Gemini 2.5 Flash-Lite",
                    "Gemini 2.0 Flash",
                    "Gemini 2.0 Flash-Lite"
                ],
                index=3,  # 默认 Gemini 2.5 Flash
                key="gemini_model_select"
            )
            st.session_state.settings["gemini_model"] = gemini_model
        else:
            ark_key = st.text_input(
                "火山方舟 API Key",
                value=st.session_state.settings.get("ark_api_key", ""),
                type="password",
                key="ark_key_input"
            )
            st.session_state.settings["ark_api_key"] = ark_key
            
            ark_model = st.text_input(
                "火山推理接入点 ID",
                value=st.session_state.settings.get("ark_model_id", ""),
                key="ark_model_input"
            )
            st.session_state.settings["ark_model_id"] = ark_model
        
        st.markdown("---")
        
        minimax_region = st.selectbox(
            "MiniMax 版本",
            options=["domestic", "overseas"],
            format_func=lambda x: "国内版 (minimaxi.com)" if x == "domestic" else "海外版 (minimax.io)",
            index=0 if st.session_state.settings.get("minimax_region") == "domestic" else 1,
            key="minimax_region_select"
        )
        st.session_state.settings["minimax_region"] = minimax_region
        
        minimax_model = st.selectbox(
            "MiniMax 默认模型",
            options=["speech-2.6-hd", "speech-2.6-turbo"],
            key="minimax_model_select"
        )
        st.session_state.settings["minimax_model"] = minimax_model
        
        minimax_group = st.text_input(
            "MiniMax Group ID",
            value=st.session_state.settings.get("minimax_group_id", ""),
            key="minimax_group_input"
        )
        st.session_state.settings["minimax_group_id"] = minimax_group
        
        minimax_key = st.text_input(
            "MiniMax API Key",
            value=st.session_state.settings.get("minimax_api_key", ""),
            type="password",
            key="minimax_key_input"
        )
        st.session_state.settings["minimax_api_key"] = minimax_key
        
        if st.button("💾 保存 API 设置", use_container_width=True):
            save_settings()

# 主内容区 - 左右分栏布局（对半分）
col_left, col_right = st.columns([1, 1])

# ==================== 左侧：功能区 ====================
with col_left:
    st.header("🎛️ 功能控制面板")
    
    # ==================== 集数管理 ====================
    with st.expander("📋 集数管理", expanded=True):
        col1, col2, col3 = st.columns([2, 1, 1])
        with col1:
            if st.button("🔍 扫描剧本集数", use_container_width=True):
                with st.spinner("正在扫描剧本..."):
                    success = run_script_sync("step0_episode_ai.py")
                    if success:
                        refresh_episodes()
                        st.rerun()
        with col2:
            if st.button("🔄 刷新列表", use_container_width=True):
                refresh_episodes()
                st.rerun()
        with col3:
            if st.button("📂 打开输出文件夹", use_container_width=True):
                output_path = os.path.abspath("output")
                if not os.path.exists(output_path):
                    os.makedirs(output_path)
                if sys.platform == "win32":
                    os.startfile(output_path)
                else:
                    subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", output_path])
        
        st.markdown("---")
    
        if st.session_state.episodes:
            st.info(f"✅ 已识别集数: {len(st.session_state.episodes)} 集")
            
            # 全选/全不选
            col1, col2 = st.columns(2)
            with col1:
                if st.button("✅ 全选", use_container_width=True, key="select_all"):
                    st.session_state.selected_episodes = st.session_state.episodes.copy()
                    st.rerun()
            with col2:
                if st.button("❌ 全不选", use_container_width=True, key="deselect_all"):
                    st.session_state.selected_episodes = []
                    st.rerun()
            
            # 显示集数选择（紧凑布局）
            st.markdown("**选择要处理的集数：**")
            cols = st.columns(8)  # 左右对半后，一行显示 8 个
            for idx, ep in enumerate(st.session_state.episodes):
                with cols[idx % 8]:
                    is_selected = ep in st.session_state.selected_episodes
                    if st.checkbox(ep, value=is_selected, key=f"ep_{ep}"):
                        if ep not in st.session_state.selected_episodes:
                            st.session_state.selected_episodes.append(ep)
                    else:
                        if ep in st.session_state.selected_episodes:
                            st.session_state.selected_episodes.remove(ep)
        else:
            st.warning("⚠️ 未找到集数信息，请先运行'扫描剧本集数'")
    
    # ==================== 角色管理 ====================
    with st.expander("👥 角色管理", expanded=False):
        
        # 新增角色（折叠式）
        with st.expander("➕ 新增角色", expanded=False):
            with st.form("add_role_form"):
                col1, col2, col3 = st.columns(3)
                with col1:
                    new_role_name = st.text_input("角色名称")
                    new_provider = st.selectbox("语音供应商", ["minimax_domestic", "minimax_overseas", "edge_tts"])
                    new_tts_model = st.selectbox("TTS 模型", ["speech-2.6-hd", "speech-2.6-turbo"])
                with col2:
                    new_voice_id = st.text_input("音色ID", value="male-qn-qingse")
                    new_speed = st.number_input("语速", min_value=0.5, max_value=2.0, value=1.0, step=0.1)
                    new_vol = st.number_input("音量", min_value=0.5, max_value=3.0, value=1.0, step=0.1)
                with col3:
                    new_pitch = st.number_input("音调", min_value=-12, max_value=12, value=0, step=1)
                    new_emotion = st.selectbox("情绪", ["auto", "follow", "happy", "sad", "angry", "fearful", "disgusted", "surprised", "calm", "fluent", "whisper"])
                    new_vp = st.number_input("低沉/明亮", min_value=-50, max_value=50, value=0, step=5)
                
                col4, col5 = st.columns(2)
                with col4:
                    new_vi = st.number_input("力量/柔和", min_value=-50, max_value=50, value=0, step=5)
                with col5:
                    new_vt = st.number_input("磁性/清脆", min_value=-50, max_value=50, value=0, step=5)
                
                if st.form_submit_button("💾 保存新角色", use_container_width=True):
                    if not new_role_name:
                        st.error("❌ 请输入角色名称")
                    elif any(r["name"] == new_role_name for r in st.session_state.characters["roles"]):
                        st.error("❌ 角色已存在")
                    else:
                        new_role = {
                            "name": new_role_name,
                            "provider": new_provider,
                            "voice_model": new_tts_model,
                            "voice_id": new_voice_id,
                            "speed": float(new_speed),
                            "vol": float(new_vol),
                            "pitch": int(new_pitch),
                            "emotion": "" if new_emotion == "auto" else new_emotion,
                            "voice_pitch": int(new_vp),
                            "voice_intensity": int(new_vi),
                            "voice_timbre": int(new_vt),
                            "description": f"新角色: {new_role_name}"
                        }
                        st.session_state.characters["roles"].append(new_role)
                        save_characters()
                        st.success(f"✅ 已新增角色：{new_role_name}")
                        st.rerun()
        
        # 编辑现有角色（折叠式）
        if st.session_state.characters["roles"]:
            with st.expander("✏️ 编辑现有角色", expanded=False):
                role_names = [r["name"] for r in st.session_state.characters["roles"]]
                selected_role_name = st.selectbox("选择角色", role_names)
                
                # 找到选中的角色
                role_data = next((r for r in st.session_state.characters["roles"] if r["name"] == selected_role_name), None)
                
                if role_data:
                    with st.form("edit_role_form"):
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            edit_name = st.text_input("角色名称", value=role_data["name"])
                            edit_provider = st.selectbox(
                                "语音供应商", 
                                ["minimax_domestic", "minimax_overseas", "edge_tts"],
                                index=["minimax_domestic", "minimax_overseas", "edge_tts"].index(role_data.get("provider", "minimax_domestic"))
                            )
                            edit_tts_model = st.selectbox(
                                "TTS 模型",
                                ["speech-2.6-hd", "speech-2.6-turbo"],
                                index=["speech-2.6-hd", "speech-2.6-turbo"].index(role_data.get("voice_model", "speech-2.6-hd"))
                            )
                        with col2:
                            edit_voice_id = st.text_input("音色ID", value=role_data.get("voice_id", ""))
                            edit_speed = st.number_input("语速", min_value=0.5, max_value=2.0, value=float(role_data.get("speed", 1.0)), step=0.1)
                            edit_vol = st.number_input("音量", min_value=0.5, max_value=3.0, value=float(role_data.get("vol", 1.0)), step=0.1)
                        with col3:
                            edit_pitch = st.number_input("音调", min_value=-12, max_value=12, value=int(role_data.get("pitch", 0)), step=1)
                            emotion_val = role_data.get("emotion", "")
                            emotion_display = "auto" if emotion_val == "" else emotion_val
                            edit_emotion = st.selectbox(
                                "情绪",
                                ["auto", "follow", "happy", "sad", "angry", "fearful", "disgusted", "surprised", "calm", "fluent", "whisper"],
                                index=["auto", "follow", "happy", "sad", "angry", "fearful", "disgusted", "surprised", "calm", "fluent", "whisper"].index(emotion_display) if emotion_display in ["auto", "follow", "happy", "sad", "angry", "fearful", "disgusted", "surprised", "calm", "fluent", "whisper"] else 0
                            )
                            edit_vp = st.number_input("低沉/明亮", min_value=-50, max_value=50, value=int(role_data.get("voice_pitch", 0)), step=5)
                        
                        col4, col5 = st.columns(2)
                        with col4:
                            edit_vi = st.number_input("力量/柔和", min_value=-50, max_value=50, value=int(role_data.get("voice_intensity", 0)), step=5)
                        with col5:
                            edit_vt = st.number_input("磁性/清脆", min_value=-50, max_value=50, value=int(role_data.get("voice_timbre", 0)), step=5)
                        
                        col_save, col_delete = st.columns(2)
                        with col_save:
                            if st.form_submit_button("💾 保存修改", use_container_width=True):
                                # 更新角色
                                role_data["name"] = edit_name
                                role_data["provider"] = edit_provider
                                role_data["voice_model"] = edit_tts_model
                                role_data["voice_id"] = edit_voice_id
                                role_data["speed"] = float(edit_speed)
                                role_data["vol"] = float(edit_vol)
                                role_data["pitch"] = int(edit_pitch)
                                role_data["emotion"] = "" if edit_emotion == "auto" else edit_emotion
                                role_data["voice_pitch"] = int(edit_vp)
                                role_data["voice_intensity"] = int(edit_vi)
                                role_data["voice_timbre"] = int(edit_vt)
                                save_characters()
                                st.success(f"✅ 已更新角色：{edit_name}")
                                st.rerun()
                        with col_delete:
                            if st.form_submit_button("🗑️ 删除角色", use_container_width=True):
                                st.session_state.characters["roles"] = [r for r in st.session_state.characters["roles"] if r["name"] != selected_role_name]
                                save_characters()
                                st.success(f"✅ 已删除角色：{selected_role_name}")
                                st.rerun()
        else:
            st.info("📝 暂无角色，请先新增角色")
    
    # ==================== 流水线执行 ====================
    with st.expander("🎬 流水线执行", expanded=False):
        
        if not st.session_state.selected_episodes:
            st.warning("⚠️ 请先在'集数管理'中选择要处理的集数")
        else:
            st.info(f"📌 已选择 {len(st.session_state.selected_episodes)} 个集数: {', '.join(st.session_state.selected_episodes)}")
            
            st.markdown("---")
            
            # 单步执行
            st.markdown("##### 单步执行")
            col1, col2, col3 = st.columns(3)
            
            with col1:
                if st.button("🤖 Step 1: AI 分析", use_container_width=True, type="primary", key="step1_btn"):
                    with st.spinner("正在执行 AI 分析..."):
                        run_script_sync("step1_2_ai.py", st.session_state.selected_episodes)
                        st.rerun()
            
            with col2:
                if st.button("✂️ Step 2: 去除旁白", use_container_width=True, key="step2_btn"):
                    with st.spinner("正在去除旁白..."):
                        run_script_sync("step2_6_narration_remover.py", st.session_state.selected_episodes)
                        st.rerun()
            
            with col3:
                if st.button("🎵 Step 3: 配音整理", use_container_width=True, key="step3_btn"):
                    with st.spinner("正在生成配音..."):
                        run_script_sync("step3_4_tts_and_organize.py", st.session_state.selected_episodes)
                        st.rerun()
            
            st.markdown("---")
            
            # 一键全自动
            st.markdown("##### 全自动流水线")
            remove_narration = st.checkbox("去除旁白 (仅保留对话)", value=False)
            
            if st.button("🚀 一键全自动执行", use_container_width=True, type="primary", key="auto_btn"):
                with st.spinner("正在执行全自动流水线..."):
                    st.session_state.logs.append(f"\n🚀 [全自动流水线启动] 目标集数: {len(st.session_state.selected_episodes)} 集")
                    
                    scripts = ["step1_2_ai.py"]
                    if remove_narration:
                        scripts.append("step2_6_narration_remover.py")
                    scripts.append("step3_4_tts_and_organize.py")
                    
                    all_success = True
                    for ep in st.session_state.selected_episodes:
                        st.session_state.logs.append(f"\n==== 正在处理: {ep} ====")
                        for script in scripts:
                            success = run_script_sync(script, [ep])
                            if not success:
                                st.session_state.logs.append(f"❌ {ep} 在执行 {script} 时失败")
                                all_success = False
                                break
                        if not all_success:
                            break
                        st.session_state.logs.append(f"✅ {ep} 处理完成！")
                    
                    if all_success:
                        st.session_state.logs.append(f"\n🎉 [任务全部完成] 共处理 {len(st.session_state.selected_episodes)} 集")
                        st.success("✅ 全部任务执行完成！")
                    else:
                        st.error("❌ 部分任务执行失败，请查看日志")
                    
                    st.rerun()

# ==================== 右侧：系统日志（始终显示）====================
with col_right:
    st.header("📊 系统日志")
    
    col1, col2 = st.columns([3, 1])
    with col2:
        if st.button("🗑️ 清空", use_container_width=True, key="clear_log_btn"):
            st.session_state.logs = []
            st.rerun()
    
    # 显示日志（彩色版本）
    if st.session_state.logs:
        # 自定义样式的日志显示容器
        st.markdown("""
        <style>
        .log-container {
            background-color: #000000;
            border-radius: 8px;
            padding: 18px;
            font-family: 'Consolas', 'Monaco', monospace;
            font-size: 20px;
            max-height: 800px;
            overflow-y: auto;
            border: 1px solid #333;
        }
        .log-line {
            margin: 4px 0;
            line-height: 1.8;
        }
        .log-narration {
            color: #4ade80;  /* 绿色 - 旁白 */
            font-size: 20px;
        }
        .log-dialogue {
            color: #f87171;  /* 红色 - 对话 */
        }
        .log-monologue {
            color: #38bdf8;  /* 天蓝色 - 独白 */
        }
        .log-info {
            color: #60a5fa;  /* 蓝色 - 信息 */
        }
        .log-success {
            color: #34d399;  /* 青绿色 - 成功 */
            font-weight: bold;
        }
        .log-error {
            color: #ef4444;  /* 红色 - 错误 */
            font-weight: bold;
        }
        .log-warning {
            color: #fbbf24;  /* 橙色 - 警告 */
        }
        .log-default {
            color: #e5e7eb;  /* 浅灰色 - 默认 */
        }
        </style>
        """, unsafe_allow_html=True)
        
        # 处理日志并应用颜色
        def colorize_log_line(line):
            """根据日志内容返回带颜色的 HTML"""
            if not line.strip():
                return ""
            
            # 匹配不同类型的日志
            if "[旁白]" in line or "narration" in line.lower():
                css_class = "log-narration"
            elif "[对话]" in line or "dialogue" in line.lower():
                css_class = "log-dialogue"
            elif "[独白]" in line or "monologue" in line.lower():
                css_class = "log-monologue"
            elif "✅" in line or "[完成]" in line or "[成功]" in line or "成功" in line:
                css_class = "log-success"
            elif "❌" in line or "[错误]" in line or "[失败]" in line or "错误" in line or "失败" in line:
                css_class = "log-error"
            elif "⚠️" in line or "[警告]" in line or "警告" in line:
                css_class = "log-warning"
            elif "🚀" in line or "[启动]" in line or "[AI]" in line or "正在" in line:
                css_class = "log-info"
            else:
                css_class = "log-default"
            
            # HTML 转义
            line_escaped = line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            return f'<div class="log-line {css_class}">{line_escaped}</div>'
        
        # 生成彩色日志 HTML
        recent_logs = st.session_state.logs[-200:]  # 显示最后 200 条
        colored_logs = "\n".join([colorize_log_line(log) for log in recent_logs])
        
        # 显示日志容器
        st.markdown(
            f'<div class="log-container">{colored_logs}</div>',
            unsafe_allow_html=True
        )
        
        # 显示日志统计
        st.caption(f"📊 共 {len(st.session_state.logs)} 条日志 | 当前显示最新 {len(recent_logs)} 条")
    else:
        st.info("📝 暂无日志记录，请运行任务后查看日志")

# 底部信息
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; color: #666;'>
    配音自动化全流程管理系统 | Powered by Streamlit
    </div>
    """,
    unsafe_allow_html=True
)

