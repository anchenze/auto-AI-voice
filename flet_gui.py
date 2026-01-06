import flet as ft
import json
import os
import subprocess
import threading
import sys
import re

class DubbingApp:
    def __init__(self, page: ft.Page):
        self.page = page
        self.page.title = "配音自动化全流程管理系统 - Flet UI"
        self.page.window.width = 1100
        self.page.window.height = 900
        self.page.padding = 20
        self.page.theme_mode = ft.ThemeMode.DARK
        
        self.settings = {
            "gemini_api_key": "",
            "minimax_group_id": "",
            "minimax_api_key": "",
            "minimax_region": "domestic", # 默认国内版
            "ark_api_key": "",
            "ark_model_id": "doubao-1-5-pro-32k-250115",
            "llm_provider": "gemini",
            "project_name": "未命名项目"
        }
        self.characters = {"roles": []}
        self.episode_checkboxes = []
        self.stop_requested = False # 新增停止标志
        self.current_process = None # 记录当前运行的进程
        
        self.load_settings()
        self.load_characters()
        self.build_ui()
        self.refresh_episodes()

    def load_settings(self):
        try:
            if os.path.exists("settings.json"):
                with open("settings.json", "r", encoding="utf-8") as f:
                    self.settings.update(json.load(f))
        except Exception as e:
            print(f"加载设置失败: {e}")

    def load_characters(self):
        try:
            if os.path.exists("characters.json"):
                with open("characters.json", "r", encoding="utf-8") as f:
                    self.characters = json.load(f)
        except Exception as e:
            print(f"加载角色失败: {e}")

    def save_settings(self, e):
        self.settings["gemini_api_key"] = self.gemini_key.value.strip()
        self.settings["gemini_model"] = self.gemini_model.value
        self.settings["minimax_group_id"] = self.minimax_group.value.strip()
        self.settings["minimax_api_key"] = self.minimax_key.value.strip()
        self.settings["minimax_region"] = self.minimax_region.value
        self.settings["minimax_model"] = self.minimax_model.value # 新增
        self.settings["ark_api_key"] = self.ark_key.value.strip()
        self.settings["ark_model_id"] = self.ark_model.value
        self.settings["llm_provider"] = self.llm_provider.value
        self.settings["project_name"] = self.project_name.value.strip()
        try:
            with open("settings.json", "w", encoding="utf-8") as f:
                json.dump(self.settings, f, ensure_ascii=False, indent=4)
            self.show_snack("API 设置已保存")
        except Exception as ex:
            self.show_snack(f"保存设置失败: {ex}", color="red")

    def save_characters_to_file(self):
        try:
            with open("characters.json", "w", encoding="utf-8") as f:
                json.dump(self.characters, f, ensure_ascii=False, indent=4)
        except Exception as e:
            self.show_snack(f"保存角色失败: {e}", color="red")

    def show_snack(self, message, color=None):
        self.page.snack_bar = ft.SnackBar(ft.Text(message), bgcolor=color)
        self.page.snack_bar.open = True
        self.page.update()

    def refresh_episodes(self, e=None):
        """从 step0_episodes.json 读取集数"""
        try:
            if not os.path.exists("step0_episodes.json"):
                self.show_snack("请先运行“扫描剧本集数”", color="red")
                return
            with open("step0_episodes.json", "r", encoding="utf-8") as f:
                episodes = json.load(f)
            
            self.episode_list.controls.clear()
            self.episode_checkboxes = []
            for ep in episodes:
                cb = ft.Checkbox(label=ep, value=True)
                self.episode_checkboxes.append(cb)
                # 使用 Container 限制宽度，让一行可以显示更多按钮
                self.episode_list.controls.append(
                    ft.Container(content=cb, width=100)
                )
            
            self.episode_count_label.value = f"已识别集数: {len(episodes)}（来源：本地扫描）"
            self.page.update()
        except Exception as ex:
            self.show_snack(f"刷新列表失败: {ex}", color="red")

    def reset_new_role_form(self):
        """重置新增角色表单为默认值"""
        self.new_role_name.value = ""
        self.new_role_provider.value = "minimax_domestic"
        self.new_role_tts_model.value = "speech-2.6-hd" # 新增
        self.new_voice_id.value = "male-qn-qingse"
        self.new_speed.value = "1.0"
        self.new_vol.value = "1.0"
        self.new_pitch.value = "0"
        self.new_emotion.value = "auto"
        self.new_vp.value = "0"
        self.new_vi.value = "0"
        self.new_vt.value = "0"
        self.page.update()

    def add_new_role(self, e):
        """使用新增角色表单创建新角色"""
        new_name = self.new_role_name.value.strip()
        if not new_name:
            self.show_snack("请输入角色名称", color="red")
            return
        if any(r["name"] == new_name for r in self.characters["roles"]):
            self.show_snack("角色已存在", color="red")
            return
        try:
            new_emo = self.new_emotion.value
            if new_emo == "auto":
                new_emo = ""
            new_role = {
                "name": new_name,
                "provider": self.new_role_provider.value,
                "voice_model": self.new_role_tts_model.value, # 新增
                "voice_id": self.new_voice_id.value.strip() or "male-qn-qingse",
                "speed": float(self.new_speed.value or 1.0),
                "vol": float(self.new_vol.value or 1.0),
                "pitch": int(self.new_pitch.value or 0),
                "emotion": new_emo,
                "voice_pitch": int(self.new_vp.value or 0),
                "voice_intensity": int(self.new_vi.value or 0),
                "voice_timbre": int(self.new_vt.value or 0),
                "description": f"新角色: {new_name}"
            }
        except ValueError:
            self.show_snack("请输入正确的数值格式", color="red")
            return

        self.characters["roles"].append(new_role)
        self.save_characters_to_file()
        self.update_role_dropdown()
        self.role_dropdown.value = new_name
        self.on_role_selected(None)
        self.reset_new_role_form()
        self.show_snack(f"已新增角色：{new_name}")

    def delete_current_role(self, e):
        role_name = self.role_dropdown.value
        if not role_name:
            self.show_snack("请先选择要删除的角色", color="red")
            return
        
        # 定义关闭对话框的函数
        def close_dialog(e):
            try:
                self.page.close(dialog) # 新版关闭方式
            except AttributeError:
                dialog.open = False     # 旧版关闭方式
                self.page.update()

        # 定义确认删除的函数
        def confirm_delete(e):
            # 执行删除逻辑
            self.characters["roles"] = [r for r in self.characters["roles"] if r["name"] != role_name]
            self.save_characters_to_file()
            self.update_role_dropdown()
            
            # 删除后自动选中第一个角色，或者清空
            if self.characters["roles"]:
                self.role_dropdown.value = self.characters["roles"][0]["name"]
                self.on_role_selected(None)
            else:
                self.clear_role_fields()
            
            self.show_snack(f"已删除角色：{role_name}")
            close_dialog(None)

        # 创建对话框对象
        dialog = ft.AlertDialog(
            title=ft.Text("确认删除"),
            content=ft.Text(f"确定要删除角色 {role_name} 吗？"),
            actions=[
                ft.TextButton("取消", on_click=close_dialog),
                ft.TextButton(content=ft.Text("删除", color=ft.Colors.RED), on_click=confirm_delete),
            ],
            modal=True,
        )
        
        # 尝试使用新版 open 方法打开对话框
        try:
            self.page.open(dialog)
        except AttributeError:
            # 如果是旧版 Flet，回退到旧写法
            self.page.dialog = dialog
            dialog.open = True
            self.page.update()

    def update_role_dropdown(self):
        self.role_dropdown.options = [ft.dropdown.Option(r["name"]) for r in self.characters["roles"]]
        current = self.role_dropdown.value
        names = [r["name"] for r in self.characters["roles"]]
        if current not in names:
            if names:
                self.role_dropdown.value = names[0]
                self.on_role_selected(None)
            else:
                self.role_dropdown.value = None
        self.page.update()

    def clear_role_fields(self):
        self.role_dropdown.value = None
        for field in [self.voice_id, self.speed, self.vol, self.pitch, self.vp, self.vi, self.vt]:
            field.value = ""
        self.emotion.value = None
        self.page.update()

    def save_current_role(self, e):
        role_name = self.role_dropdown.value
        if not role_name: return
        for role in self.characters["roles"]:
            if role["name"] == role_name:
                try:
                    emo_val = self.emotion.value
                    if emo_val == "auto":
                        emo_val = ""
                    role.update({
                        "provider": self.role_provider.value,
                        "voice_model": self.role_tts_model.value, # 新增
                        "voice_id": self.voice_id.value,
                        "speed": float(self.speed.value),
                        "vol": float(self.vol.value),
                        "pitch": int(self.pitch.value),
                        "emotion": emo_val,
                        "voice_pitch": int(self.vp.value),
                        "voice_intensity": int(self.vi.value),
                        "voice_timbre": int(self.vt.value)
                    })
                except ValueError:
                    self.show_snack("请输入正确的数值格式", color="red")
                    return
                break
        self.save_characters_to_file()
        self.show_snack(f"{role_name} 配置已更新")

    def rename_current_role(self, e):
        """修改当前选中的角色名称"""
        old_name = self.role_dropdown.value
        new_name = self.role_name_edit.value.strip()
        
        if not old_name:
            self.show_snack("请先选择一个角色", color="red")
            return
        if not new_name:
            self.show_snack("请输入新的角色名称", color="red")
            return
        if new_name == old_name:
            return
            
        if any(r["name"] == new_name for r in self.characters["roles"]):
            self.show_snack(f"名称 {new_name} 已存在", color="red")
            return
            
        for role in self.characters["roles"]:
            if role["name"] == old_name:
                role["name"] = new_name
                break
        
        self.save_characters_to_file()
        self.update_role_dropdown()
        self.role_dropdown.value = new_name
        self.on_role_selected(None)
        self.show_snack(f"角色名已从 {old_name} 修改为 {new_name}")

    def on_role_selected(self, e):
        role_name = self.role_dropdown.value
        if not role_name: return
        role_data = next((r for r in self.characters["roles"] if r["name"] == role_name), None)
        if not role_data: return
        
        self.role_name_edit.value = role_name # 同步到编辑框
        self.role_provider.value = role_data.get("provider", "minimax_domestic")
        self.role_tts_model.value = role_data.get("voice_model", "speech-2.6-hd") # 新增
        self.voice_id.value = role_data.get("voice_id", "")
        self.speed.value = str(role_data.get("speed", 1.0))
        self.vol.value = str(role_data.get("vol", 1.0))
        self.pitch.value = str(role_data.get("pitch", 0))
        emo_val = role_data.get("emotion", "")
        self.emotion.value = "auto" if emo_val in ("", None) else emo_val
        self.vp.value = str(role_data.get("voice_pitch", 0))
        self.vi.value = str(role_data.get("voice_intensity", 0))
        self.vt.value = str(role_data.get("voice_timbre", 0))
        self.page.update()

    def log(self, text):
        self.terminal.controls.append(ft.Text(text, font_family="Consolas", color=ft.Colors.GREEN_ACCENT, size=12))
        if len(self.terminal.controls) > 500:
            self.terminal.controls.pop(0)
        self.page.update()
        self.terminal.scroll_to(offset=-1, duration=100)

    def copy_terminal(self, e):
        """将终端内容复制到剪贴板"""
        log_text = "\n".join([c.value for c in self.terminal.controls if isinstance(c, ft.Text)])
        if log_text:
            self.page.set_clipboard(log_text)
            self.show_snack("日志已复制到剪贴板")
        else:
            self.show_snack("终端内容为空", color="orange")

    def clear_terminal(self, e):
        """清空终端"""
        self.terminal.controls.clear()
        self.page.update()
        self.show_snack("终端已清空")

    def open_output_folder(self, e):
        """在文件管理器中打开输出文件夹"""
        path = os.path.abspath("output")
        if not os.path.exists(path):
            os.makedirs(path)
        
        try:
            if sys.platform == "win32":
                os.startfile(path)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", path])
            else:
                subprocess.Popen(["xdg-open", path])
        except Exception as ex:
            self.show_snack(f"打开文件夹失败: {ex}", color="red")

    def stop_task(self, e):
        """强制停止当前正在运行的所有任务"""
        self.stop_requested = True
        if self.current_process:
            try:
                self.current_process.terminate()
                self.log("\n[!!!] 用户请求停止，正在终止当前进程...")
            except:
                pass
        self.show_snack("停止命令已发出", color="orange")

    def run_script(self, script_name):
        # 如果是集数识别脚本，不需要检查勾选
        selected_eps = []
        if script_name != "step0_episode_ai.py":
            selected_eps = [cb.label for cb in self.episode_checkboxes if cb.value]
            if not selected_eps:
                self.show_snack("请至少选择一个集数", color="red")
                return
            
        def task():
            self.stop_requested = False
            self.log(f"\n[任务启动] {script_name} {'| 范围: ' + ','.join(selected_eps) if selected_eps else ''}")
            encoding = "utf-8"
            env = os.environ.copy()
            env["PYTHONIOENCODING"] = "utf-8"
            
            args = [sys.executable, "-u", script_name] + selected_eps
            try:
                self.current_process = subprocess.Popen(
                    args, 
                    stdout=subprocess.PIPE, 
                    stderr=subprocess.STDOUT, 
                    text=True, 
                    encoding=encoding,
                    env=env,
                    errors="replace"
                )
                for line in self.current_process.stdout:
                    if self.stop_requested:
                        break
                    self.log(line.strip())
                
                self.current_process.wait()
                if self.stop_requested:
                    self.log(f"[已终止] {script_name}")
                else:
                    self.log(f"[完成] {script_name}")
                
                self.current_process = None
                if script_name in ["step1_2_ai.py", "step0_episode_ai.py"]:
                    self.refresh_episodes()
            except Exception as e:
                self.log(f"[错误] {e}")
                self.current_process = None
                
        threading.Thread(target=task, daemon=True).start()

    def run_full_pipeline(self, e):
        """全自动遍历执行：对选中的每一集，依次执行 1+2 -> (2.6) -> 3+4"""
        selected_eps = [cb.label for cb in self.episode_checkboxes if cb.value]
        if not selected_eps:
            self.show_snack("请至少选择一个集数", color="red")
            return

        def batch_task():
            self.stop_requested = False
            self.log(f"\n🚀 [全自动流水线启动] 目标集数: {len(selected_eps)} 集")
            
            scripts = ["step1_2_ai.py"]
            if self.remove_narration_cb.value:
                scripts.append("step2_6_narration_remover.py")
            scripts.append("step3_4_tts_and_organize.py")
            
            for ep in selected_eps:
                if self.stop_requested: break
                self.log(f"\n==== 正在处理: {ep} ====")
                for script in scripts:
                    if self.stop_requested: break
                    success = self._execute_script_sync(script, [ep])
                    if not success:
                        self.log(f"❌ {ep} 在执行 {script} 时失败，流程终止。")
                        return
                if not self.stop_requested:
                    self.log(f"✅ {ep} 处理完成！")
            
            if self.stop_requested:
                self.log(f"\n[已终止] 流水线已手动停止。")
            else:
                self.log(f"\n🎉 [任务全部完成] 共处理 {len(selected_eps)} 集")
            self.refresh_episodes()

        threading.Thread(target=batch_task, daemon=True).start()

    def _execute_script_sync(self, script_name, selected_eps):
        """同步执行脚本并返回是否成功"""
        self.log(f"[执行中] {script_name}...")
        encoding = "utf-8"
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        
        args = [sys.executable, "-u", script_name] + selected_eps
        try:
            self.current_process = subprocess.Popen(
                args, 
                stdout=subprocess.PIPE, 
                stderr=subprocess.STDOUT, 
                text=True, 
                encoding=encoding,
                env=env,
                errors="replace"
            )
            for line in self.current_process.stdout:
                if self.stop_requested:
                    break
                self.log(f"  {line.strip()}")
            
            if self.stop_requested:
                self.current_process.terminate()
                return False
                
            self.current_process.wait()
            return self.current_process.returncode == 0
        except Exception as e:
            self.log(f"[错误] {e}")
            return False
        finally:
            self.current_process = None

    def select_all_episodes(self, value):
        for cb in self.episode_checkboxes:
            cb.value = value
        self.page.update()

    def on_llm_provider_change(self, e):
        """当供应商切换时，显示/隐藏对应的 Key 输入框"""
        is_ark = self.llm_provider.value == "ark"
        self.gemini_key.visible = not is_ark
        self.gemini_model.visible = not is_ark # 新增
        self.ark_key.visible = is_ark
        self.ark_model.visible = is_ark
        self.page.update()

    def build_ui(self):
        # 0. 项目设置
        self.project_name = ft.TextField(label="项目名称 (输出文件夹名)", value=self.settings.get("project_name", "未命名项目"), expand=True)
        project_section = ft.Card(
            content=ft.Container(
                content=ft.Column([
                    ft.Row([ft.Icon(ft.Icons.FOLDER_SPECIAL), ft.Text("项目设置", size=18, weight="bold")]),
                    ft.Row([self.project_name]),
                ]),
                padding=15
            )
        )

        # 1. API 配置
        self.gemini_key = ft.TextField(label="Gemini Key", value=self.settings.get("gemini_api_key", ""), password=True, can_reveal_password=True, expand=True)
        self.gemini_model = ft.Dropdown(
            label="Gemini 模型",
            value=self.settings.get("gemini_model", "Gemini 2.5 Flash"),
            options=[
                ft.dropdown.Option("Gemini 3 Pro"),
                ft.dropdown.Option("Gemini 3 Flash"),
                ft.dropdown.Option("Gemini 2.5 Pro"),
                ft.dropdown.Option("Gemini 2.5 Flash"),
                ft.dropdown.Option("Gemini 2.5 Flash-Lite"),
                ft.dropdown.Option("Gemini 2.0 Flash"),
                ft.dropdown.Option("Gemini 2.0 Flash-Lite"),
            ],
            width=220,
            visible=self.settings.get("llm_provider", "gemini") == "gemini"
        )
        self.minimax_group = ft.TextField(label="MiniMax Group", value=self.settings.get("minimax_group_id", ""), expand=True)
        self.minimax_key = ft.TextField(label="MiniMax Key", value=self.settings.get("minimax_api_key", ""), password=True, can_reveal_password=True, expand=True)
        
        # 火山方舟(豆包)配置
        self.ark_key = ft.TextField(label="火山方舟(豆包) Key", value=self.settings.get("ark_api_key", ""), password=True, can_reveal_password=True, expand=True, visible=self.settings.get("llm_provider") == "ark")
        self.ark_model = ft.TextField(label="火山推理接入点 ID (Endpoint)", value=self.settings.get("ark_model_id", ""), expand=True, visible=self.settings.get("llm_provider") == "ark")
        
        # LLM 供应商选择
        self.llm_provider = ft.Dropdown(
            label="LLM 供应商",
            value=self.settings.get("llm_provider", "gemini"),
            options=[
                ft.dropdown.Option("gemini", "Google Gemini"),
                ft.dropdown.Option("ark", "火山方舟 (豆包)"),
            ],
            width=200,
            on_change=self.on_llm_provider_change
        )

        self.minimax_region = ft.Dropdown(
            label="MiniMax 版本",
            value=self.settings.get("minimax_region", "domestic"),
            options=[
                ft.dropdown.Option("domestic", "国内版 (minimaxi.com)"),
                ft.dropdown.Option("overseas", "海外版 (minimax.io)"),
            ],
            width=200
        )
        self.minimax_model = ft.Dropdown(
            label="MiniMax 默认模型",
            value=self.settings.get("minimax_model", "speech-2.6-hd"),
            options=[
                ft.dropdown.Option("speech-2.6-hd"),
                ft.dropdown.Option("speech-2.6-turbo"),
            ],
            width=200
        )

        # 初始化显示状态
        is_ark = self.settings.get("llm_provider", "gemini") == "ark"
        self.gemini_key.visible = not is_ark
        self.ark_key.visible = is_ark
        self.ark_model.visible = is_ark

        api_section = ft.Card(
            content=ft.Container(
                content=ft.Column([
                    ft.Row([ft.Icon(ft.Icons.API), ft.Text("API 设置", size=18, weight="bold")]),
                    ft.Row([self.llm_provider, self.gemini_key, self.gemini_model, self.ark_key, self.ark_model]),
                    ft.Row([self.minimax_region, self.minimax_model, self.minimax_group, self.minimax_key]),
                    ft.ElevatedButton("保存 API 设置", on_click=self.save_settings, icon=ft.Icons.SAVE),
                ]),
                padding=15
            )
        )

        # 2. 剧本选择
        self.episode_list = ft.Row(wrap=True, spacing=5, run_spacing=5)
        self.episode_count_label = ft.Text("已识别集数: -", size=14, color=ft.Colors.GREEN)
        episode_section = ft.Card(
            content=ft.Container(
                content=ft.Column([
                    ft.Row([
                        ft.Row([ft.Icon(ft.Icons.DESCRIPTION), ft.Text("集数选择（先运行 AI 识别集数）", size=18, weight="bold")]),
                        ft.Row([
                            ft.TextButton("扫描剧本集数", on_click=lambda _: self.run_script("step0_episode_ai.py"), tooltip="本地扫描 test_script.txt 识别集数", icon=ft.Icons.SEARCH),
                            ft.TextButton("全选", on_click=lambda _: self.select_all_episodes(True)),
                            ft.TextButton("全不选", on_click=lambda _: self.select_all_episodes(False)),
                            ft.IconButton(ft.Icons.REFRESH, on_click=self.refresh_episodes, tooltip="刷新集数列表"),
                        ])
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    self.episode_count_label,
                    self.episode_list,
                ]),
                padding=15
            )
        )

        # 3. 角色管理 (已根据您的分析修复布局)
        self.role_dropdown = ft.Dropdown(
            label="选择角色",
            options=[ft.dropdown.Option(r["name"]) for r in self.characters["roles"]],
            on_change=self.on_role_selected,
            width=300, # 固定宽度，移除 expand
            text_size=16
        )
        
        # 角色参数输入框
        field_width = 110
        self.role_name_edit = ft.TextField(label="角色名称", width=200) # 用于修改名称
        self.role_provider = ft.Dropdown(
            label="语音供应商",
            width=150,
            value="minimax_domestic",
            options=[
                ft.dropdown.Option("minimax_domestic", "MiniMax 国内"),
                ft.dropdown.Option("minimax_overseas", "MiniMax 海外"),
                ft.dropdown.Option("edge_tts", "Edge-TTS"),
            ]
        )
        self.role_tts_model = ft.Dropdown(
            label="TTS 模型",
            width=150,
            value="speech-2.6-hd",
            options=[
                ft.dropdown.Option("speech-2.6-hd"),
                ft.dropdown.Option("speech-2.6-turbo"),
            ]
        )
        self.voice_id = ft.TextField(label="音色ID", width=field_width)
        self.speed = ft.TextField(label="语速", width=field_width)
        self.vol = ft.TextField(label="音量", width=field_width)
        self.pitch = ft.TextField(label="音调", width=field_width) # voice_setting pitch
        self.emotion = ft.Dropdown(
            label="情绪",
            width=field_width,
            value="auto",
            options=[
                ft.dropdown.Option("auto", "自动"),
                ft.dropdown.Option("follow", "跟随系统"),
                ft.dropdown.Option("happy", "高兴"),
                ft.dropdown.Option("sad", "悲伤"),
                ft.dropdown.Option("angry", "愤怒"),
                ft.dropdown.Option("fearful", "害怕"),
                ft.dropdown.Option("disgusted", "厌恶"),
                ft.dropdown.Option("surprised", "惊讶"),
                ft.dropdown.Option("calm", "中性"),
                ft.dropdown.Option("fluent", "生动"),
                ft.dropdown.Option("whisper", "低语"),
            ]
        )
        self.vp = ft.TextField(label="低沉/明亮", width=field_width) # voice_modify pitch
        self.vi = ft.TextField(label="力量/柔和", width=field_width) # voice_modify intensity
        self.vt = ft.TextField(label="磁性/清脆", width=field_width) # voice_modify timbre

        # 新增角色表单
        self.new_role_name = ft.TextField(label="角色名称", width=180)
        self.new_role_provider = ft.Dropdown(
            label="语音供应商",
            width=150,
            value="minimax_domestic",
            options=[
                ft.dropdown.Option("minimax_domestic", "MiniMax 国内"),
                ft.dropdown.Option("minimax_overseas", "MiniMax 海外"),
                ft.dropdown.Option("edge_tts", "Edge-TTS"),
            ]
        )
        self.new_role_tts_model = ft.Dropdown(
            label="TTS 模型",
            width=150,
            value="speech-2.6-hd",
            options=[
                ft.dropdown.Option("speech-2.6-hd"),
                ft.dropdown.Option("speech-2.6-turbo"),
            ]
        )
        self.new_voice_id = ft.TextField(label="音色ID", width=150, value="male-qn-qingse")
        self.new_speed = ft.TextField(label="语速", width=100, value="1.0")
        self.new_vol = ft.TextField(label="音量", width=100, value="1.0")
        self.new_pitch = ft.TextField(label="音调", width=100, value="0")
        self.new_emotion = ft.Dropdown(
            label="情绪",
            width=120,
            value="auto",
            options=[
                ft.dropdown.Option("auto", "自动"),
                ft.dropdown.Option("follow", "跟随系统"),
                ft.dropdown.Option("happy", "高兴"),
                ft.dropdown.Option("sad", "悲伤"),
                ft.dropdown.Option("angry", "愤怒"),
                ft.dropdown.Option("fearful", "害怕"),
                ft.dropdown.Option("disgusted", "厌恶"),
                ft.dropdown.Option("surprised", "惊讶"),
                ft.dropdown.Option("calm", "中性"),
                ft.dropdown.Option("fluent", "生动"),
                ft.dropdown.Option("whisper", "低语"),
            ]
        )
        self.new_vp = ft.TextField(label="低沉/明亮", width=110, value="0")
        self.new_vi = ft.TextField(label="力量/柔和", width=110, value="0")
        self.new_vt = ft.TextField(label="磁性/清脆", width=110, value="0")

        role_section = ft.Card(
            content=ft.Container(
                content=ft.Column([
                    # 使用扁平化 Row 布局，确保所有操作组件可见
                    ft.Row([
                        ft.Icon(ft.Icons.PERSON),
                        ft.Text("角色管理", size=18, weight="bold"),
                        ft.VerticalDivider(width=12),
                        self.role_dropdown,
                        self.role_name_edit, # 补齐：修改名称输入框
                        ft.ElevatedButton("修改名称", on_click=self.rename_current_role, icon=ft.Icons.EDIT), # 补齐：改名按钮
                        ft.IconButton(ft.Icons.DELETE_FOREVER, on_click=self.delete_current_role, tooltip="删除当前角色", icon_color=ft.Colors.RED),
                        ft.ElevatedButton("保存配置", on_click=self.save_current_role, icon=ft.Icons.SAVE),
                    ], alignment=ft.MainAxisAlignment.START, vertical_alignment=ft.CrossAxisAlignment.CENTER, spacing=10),
                    
                    ft.Row([
                        self.role_provider, self.role_tts_model, # 已更新
                        self.voice_id, self.speed, self.vol, self.pitch,
                        self.emotion, self.vp, self.vi, self.vt
                    ], wrap=True, spacing=10),
                ]),
                padding=15
            )
        )

        # 新增角色功能栏
        add_role_section = ft.Card(
            content=ft.Container(
                content=ft.Column([
                    ft.Row([
                        ft.Icon(ft.Icons.PERSON_ADD),
                        ft.Text("新增角色", size=18, weight="bold"),
                    ], spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                    ft.Row([
                        self.new_role_name, self.new_role_provider, self.new_role_tts_model, self.new_voice_id, self.new_speed, self.new_vol, self.new_pitch,
                        self.new_emotion, self.new_vp, self.new_vi, self.new_vt
                    ], wrap=True, spacing=10),
                    ft.Row([
                        ft.ElevatedButton("保存新角色", icon=ft.Icons.SAVE, on_click=self.add_new_role, bgcolor=ft.Colors.BLUE, color=ft.Colors.WHITE),
                        ft.TextButton("重置表单", on_click=lambda _: self.reset_new_role_form())
                    ], spacing=10)
                ]),
                padding=15
            )
        )

        # 4. 执行流水线
        self.remove_narration_cb = ft.Checkbox(label="去除旁白 (仅保留对话)", value=False)
        
        pipeline_section = ft.Card(
            content=ft.Container(
                content=ft.Column([
                    ft.Row([
                        ft.Icon(ft.Icons.PLAY_ARROW), 
                        ft.Text("流水线控制", size=18, weight="bold"),
                        ft.ElevatedButton("停止任务", on_click=self.stop_task, icon=ft.Icons.STOP, bgcolor=ft.Colors.RED_800, color=ft.Colors.WHITE),
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    ft.Row([
                        ft.ElevatedButton("Step 1: AI分析", on_click=lambda _: self.run_script("step1_2_ai.py"), icon=ft.Icons.ANALYTICS, expand=True),
                        ft.ElevatedButton("Step 2: 去除旁白", on_click=lambda _: self.run_script("step2_6_narration_remover.py"), icon=ft.Icons.CONTENT_CUT, expand=True),
                        ft.ElevatedButton("Step 3: 配音整理", on_click=lambda _: self.run_script("step3_4_tts_and_organize.py"), icon=ft.Icons.MUSIC_NOTE, expand=True),
                        ft.ElevatedButton("一键全自动", on_click=self.run_full_pipeline, icon=ft.Icons.AUTO_AWESOME, bgcolor=ft.Colors.GREEN_700, color=ft.Colors.WHITE, expand=True),
                    ]),
                    self.remove_narration_cb,
                ]),
                padding=15
            )
        )

        # 5. 终端
        self.terminal = ft.ListView(
            expand=True,
            spacing=0,
            auto_scroll=True,
        )
        
        terminal_container = ft.Container(
            content=self.terminal,
            bgcolor=ft.Colors.BLACK,
            border_radius=10,
            padding=10,
            expand=True,
        )

        self.page.add(
            ft.Row([
                # 左侧功能区 (占 6 份宽度)
                ft.Column([
                    project_section,
                    api_section,
                    episode_section,
                    add_role_section,
                    role_section,
                    pipeline_section,
                ], scroll=ft.ScrollMode.AUTO, expand=6, spacing=15),
                
                ft.VerticalDivider(width=1, color=ft.Colors.OUTLINE),
                
                # 右侧终端区 (占 4 份宽度)
                ft.Column([
                    ft.Row([
                        ft.Row([ft.Icon(ft.Icons.TERMINAL), ft.Text("系统日志", size=16, weight="bold")]),
                        ft.Row([
                            ft.IconButton(ft.Icons.COPY_ALL, on_click=self.copy_terminal, tooltip="复制日志", icon_size=20),
                            ft.IconButton(ft.Icons.DELETE_SWEEP, on_click=self.clear_terminal, tooltip="清空终端", icon_size=20, icon_color=ft.Colors.GREY_400),
                        ])
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    terminal_container
                ], expand=4, spacing=10)
            ], expand=True, spacing=10)
        )

        # 初始化时如果有角色，自动选中第一个
        if self.characters["roles"]:
            self.role_dropdown.value = self.characters["roles"][0]["name"]
            self.on_role_selected(None)

def main(page: ft.Page):
    DubbingApp(page)

if __name__ == "__main__":
    ft.app(target=main)

