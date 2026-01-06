import json
import os
import requests
import time
import sys
import re
import subprocess
import asyncio

# --- MiniMax 配置读取 ---
try:
    with open("settings.json", "r", encoding="utf-8") as f:
        settings = json.load(f)
    API_KEY = settings.get("minimax_api_key", "")
    # 注意：这里的 REGION 和 MODEL 将作为默认值
    DEFAULT_REGION = settings.get("minimax_region", "domestic")
    DEFAULT_MODEL = settings.get("minimax_model", "speech-2.6-hd")
    SCRIPT_NAME = settings.get("project_name", "未命名项目")
except:
    API_KEY = ""
    DEFAULT_REGION = "domestic"
    DEFAULT_MODEL = "speech-2.6-hd"
    SCRIPT_NAME = "未命名项目"

def sanitize_filename(filename):
    """移除文件名中的非法字符"""
    return re.sub(r'[\\/:*?"<>|]', '', filename)

def generate_audio_minimax(text, role_config, output_path, retry_count=3, is_overseas=False):
    """调用 MiniMax T2A V2 同步接口生成音频"""
    if is_overseas:
        url = "https://api-uw.minimax.io/v1/t2a_v2"
    else:
        url = "https://api.minimaxi.com/v1/t2a_v2"
    
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    # 获取角色指定的模型，默认为全局配置的模型
    tts_model = role_config.get("voice_model", DEFAULT_MODEL)
    
    payload = {
        "model": tts_model,
        "text": text,
        "stream": False,
        "voice_setting": {
            "voice_id": role_config.get("voice_id", "male-qn-qingse"),
            "speed": float(role_config.get("speed", 1.0)),
            "vol": float(role_config.get("vol", 1.0)),
            "pitch": int(role_config.get("pitch", 0)),
        },
        "voice_modify": {
            "pitch": int(role_config.get("voice_pitch", 0)),
            "intensity": int(role_config.get("voice_intensity", 0)),
            "timbre": int(role_config.get("voice_timbre", 0))
        },
        "audio_setting": {
            "sample_rate": 32000,
            "bitrate": 128000,
            "format": "mp3",
            "channel": 1
        }
    }

    # 处理情绪参数
    emotion = role_config.get("emotion")
    # MiniMax V2 官方支持的标准情绪列表 (已扩展)
    VALID_EMOTIONS = ["happy", "sad", "angry", "fearful", "disgusted", "surprised", "calm", "fluent", "whisper"]
    
    if emotion in VALID_EMOTIONS:
        payload["voice_setting"]["emotion"] = emotion
    else:
        # 如果是 auto、空字符串、或者是 AI 误报的非法值 (如 serious)，则不发送 emotion 参数
        # 这样 API 会使用该音色的默认（通常是中性）情绪
        payload["voice_setting"].pop("emotion", None)

    for attempt in range(retry_count):
        try:
            # 增加 timeout 防止死等，通过环境变量屏蔽代理（如果存在）
            response = requests.post(url, headers=headers, json=payload, timeout=60)
            
            if response.status_code == 200:
                resp_json = response.json()
                if "base_resp" in resp_json and resp_json["base_resp"].get("status_code") != 0:
                    status_code = resp_json["base_resp"].get("status_code")
                    if status_code == 1002: # 限流
                        wait_time = (attempt + 1) * 10
                        print(f"[限流] 触发限流，等待 {wait_time} 秒后重试...", flush=True)
                        time.sleep(wait_time)
                        continue
                    print(f"[报错] API 业务报错: {resp_json}", flush=True)
                    return False
                
                if "data" in resp_json and "audio" in resp_json["data"]:
                    hex_audio = resp_json["data"]["audio"]
                    audio_content = bytes.fromhex(hex_audio)
                    with open(output_path, "wb") as f:
                        f.write(audio_content)
                    return True
                else:
                    print(f"[报错] 未能获取到音频数据: {resp_json}", flush=True)
                    return False
            else:
                print(f"HTTP 错误: {response.status_code} - {response.text}", flush=True)
                time.sleep((attempt + 1) * 5)
        except (requests.exceptions.RequestException) as net_err:
            wait_time = (attempt + 1) * 5
            print(f"[网络抖动] 第 {attempt+1} 次尝试失败: {net_err}。将在 {wait_time} 秒后重试...", flush=True)
            time.sleep(wait_time)
        except Exception as e:
            print(f"请求发生异常: {str(e)}", flush=True)
            time.sleep(2)
    return False

async def generate_audio_edge(text, role_config, output_path):
    """使用 Edge-TTS 生成音频"""
    import edge_tts
    # Edge-TTS 的 voice_id 通常是 'zh-CN-XiaoxiaoNeural' 等
    voice = role_config.get("voice_id", "zh-CN-XiaoxiaoNeural")
    # 语速支持 +10%, -10% 等格式
    speed_val = float(role_config.get("speed", 1.0))
    rate = f"{'+' if speed_val >= 1.0 else '-'}{int(abs(speed_val-1.0)*100)}%"
    
    communicate = edge_tts.Communicate(text, voice, rate=rate)
    await communicate.save(output_path)
    return True

def process_and_organize(segments, characters_config, script_name):
    """生成音频并直接整理到目标文件夹"""
    role_map = {r['name']: r for r in characters_config['roles']}
    default_config = {
        "provider": "minimax_domestic",
        "voice_id": "male-qn-qingse", "speed": 1.0, "vol": 1.0, "pitch": 0,
        "emotion": "neutral", "voice_pitch": 0, "voice_intensity": 0, "voice_timbre": 0
    }
    
    episode_counters = {}
    print(f"开始生成并整理音频，共 {len(segments)} 段...", flush=True)
    
    for i, seg in enumerate(segments):
        role_name = seg.get('role', '旁白')
        role_config = role_map.get(role_name, default_config).copy()
        provider = role_config.get("provider", "minimax_domestic")
        
        # 情绪优先级
        user_fixed_emotion = role_config.get('emotion', 'auto')
        
        if user_fixed_emotion == 'follow':
            role_config['emotion'] = seg.get('emotion', 'neutral')
        elif user_fixed_emotion == 'auto':
            role_config['emotion'] = ''
        
        episode_num = seg.get('episode', '第一集')
        if episode_num not in episode_counters:
            episode_counters[episode_num] = 1
        current_idx = episode_counters[episode_num]
        
        target_dir = os.path.join("output", script_name, episode_num)
        if not os.path.exists(target_dir):
            os.makedirs(target_dir)
        
        clean_text = sanitize_filename(seg['content'][:20])
        output_filename = f"{current_idx}.{role_name}.{clean_text}.mp3"
        output_path = os.path.join(target_dir, output_filename)
        
        print(f"[{i+1}/{len(segments)}] [{episode_num}] 角色: {role_name} ({provider}) | 正在生成 -> {output_filename}", flush=True)
        
        success = False
        if provider == "minimax_domestic":
            success = generate_audio_minimax(seg['content'], role_config, output_path, is_overseas=False)
        elif provider == "minimax_overseas":
            success = generate_audio_minimax(seg['content'], role_config, output_path, is_overseas=True)
        elif provider == "edge_tts":
            try:
                asyncio.run(generate_audio_edge(seg['content'], role_config, output_path))
                success = True
            except Exception as e:
                print(f"Edge-TTS 失败: {e}")
                success = False
        
        if success:
            episode_counters[episode_num] += 1
        else:
            print(f"!!! 第 {i+1} 段生成失败。", flush=True)
        
        time.sleep(0.5)
        
    print(f"\n全部生成并整理完毕！请在 output/{script_name} 目录下查看。", flush=True)

if __name__ == "__main__":
    target_episodes = sys.argv[1:]

    # 自动选择输入文件
    input_file = "step2_5_output.json" if os.path.exists("step2_5_output.json") else "step2_output.json"
    if not os.path.exists(input_file):
        print(f"错误：未找到输入文件 {input_file}")
        exit()

    with open(input_file, "r", encoding="utf-8") as f:
        all_segments = json.load(f)

    if target_episodes:
        segments = [s for s in all_segments if s.get('episode') in target_episodes]
    else:
        segments = all_segments

    if not segments:
        print("当前选中的集数没有内容可处理。")
        exit()

    with open("characters.json", "r", encoding="utf-8") as f:
        chars = json.load(f)

    process_and_organize(segments, chars, SCRIPT_NAME)

