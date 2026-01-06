import json
import requests
import time
import sys

class MiniMaxOverseasTTS:
    def __init__(self, api_key, base_url="https://api-uw.minimax.io/v1/t2a_v2"):
        self.api_key = api_key
        self.base_url = base_url
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

    def generate_audio(self, text, role_config, output_path, stream=False):
        """
        调用 MiniMax 海外版 V2 接口生成音频
        """
        payload = {
            "model": "speech-2.6-turbo",  # 默认使用支持 V2 的 2.6 模型
            "text": text,
            "stream": stream,
            "voice_setting": {
                "voice_id": role_config.get("voice_id", "English_expressive_narrator"),
                "speed": float(role_config.get("speed", 1.0)),
                "vol": float(role_config.get("vol", 1.0)),
                "pitch": int(role_config.get("pitch", 0)),
            },
            "audio_setting": {
                "sample_rate": 32000,
                "bitrate": 128000,
                "format": "mp3",
                "channel": 1
            }
        }

        # 处理情绪
        emotion = role_config.get("emotion")
        if emotion and emotion not in ("auto", "none"):
            payload["voice_setting"]["emotion"] = emotion

        try:
            response = requests.post(
                self.base_url, 
                headers=self.headers, 
                json=payload, 
                stream=stream,
                timeout=120
            )
            
            if response.status_code != 200:
                print(f"[海外版错误] HTTP {response.status_code}: {response.text}")
                return False

            if not stream:
                # 非流式处理
                resp_json = response.json()
                if "base_resp" in resp_json and resp_json["base_resp"].get("status_code") != 0:
                    print(f"[海外版业务报错]: {resp_json['base_resp']}")
                    return False
                
                if "data" in resp_json and "audio" in resp_json["data"]:
                    hex_audio = resp_json["data"]["audio"]
                    # 关键逻辑：Hex 转二进制
                    audio_content = bytes.fromhex(hex_audio)
                    with open(output_path, "wb") as f:
                        f.write(audio_content)
                    return True
            else:
                # 流式处理 (SSE)
                with open(output_path, "wb") as f:
                    for line in response.iter_lines():
                        if line:
                            line_text = line.decode('utf-8')
                            if line_text.startswith("data:"):
                                data_json = json.loads(line_text[5:])
                                if "data" in data_json and "audio" in data_json["data"]:
                                    f.write(bytes.fromhex(data_json["data"]["audio"]))
                return True

        except Exception as e:
            print(f"[海外版异常]: {str(e)}")
            return False
        
        return False

