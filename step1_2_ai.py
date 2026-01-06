import json
import os
import sys
import warnings
import re

# 忽略 Google 的过时警告
warnings.filterwarnings("ignore", category=FutureWarning)

# --- 配置读取 ---
try:
    with open("settings.json", "r", encoding="utf-8") as f:
        settings = json.load(f)
    LLM_PROVIDER = settings.get("llm_provider", "gemini")
    GEMINI_API_KEY = settings.get("gemini_api_key", "").strip()
    GEMINI_MODEL_NAME_RAW = settings.get("gemini_model", "Gemini 2.5 Flash")
    ARK_API_KEY = settings.get("ark_api_key", "").strip()
    ARK_MODEL_ID = settings.get("ark_model_id", "Doubao-Seed-1.8").strip()

    # 模型名称映射 (根据 2025 年 12 月最新官方文档)
    MODEL_MAPPING = {
        "Gemini 3 Pro": "gemini-3-pro-preview",
        "Gemini 3 Flash": "gemini-3-flash-preview",
        "Gemini 2.5 Pro": "gemini-2.5-pro",
        "Gemini 2.5 Flash": "gemini-2.5-flash",
        "Gemini 2.5 Flash-Lite": "gemini-2.5-flash-lite",
        "Gemini 2.0 Flash": "gemini-2.0-flash",
        "Gemini 2.0 Flash-Lite": "gemini-2.0-flash-lite",
    }
    GEMINI_MODEL_NAME = MODEL_MAPPING.get(GEMINI_MODEL_NAME_RAW, GEMINI_MODEL_NAME_RAW)
    
except Exception:
    LLM_PROVIDER = "gemini"
    GEMINI_API_KEY = ""
    GEMINI_MODEL_NAME = "gemini-1.5-flash"
    ARK_API_KEY = ""
    ARK_MODEL_ID = ""

def normalize_ep_name(name):
    """将识别到的多种标志统一规范化为 '第X集'"""
    if not name: return "第1集"
    match = re.search(r'([0-9一二三四五六七八九十百]+)', name)
    if match:
        num_part = match.group(1)
        if not num_part.isdigit():
            cn_map = {'一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9, '十': 10}
            if len(num_part) == 1: res = cn_map.get(num_part, 1)
            elif len(num_part) == 2 and num_part[0] == '十': res = 10 + cn_map.get(num_part[1], 0)
            elif len(num_part) == 2 and num_part[1] == '十': res = cn_map.get(num_part[0], 1) * 10
            elif len(num_part) == 3: res = cn_map.get(num_part[0], 1) * 10 + cn_map.get(num_part[2], 0)
            else: res = 1
            num_part = str(res)
        else:
            num_part = str(int(num_part))
        return f"第{num_part}集"
    return "第1集"

def split_script_by_python(text):
    """用 Python 正则本地切分剧本，极其省 Token"""
    # 更加鲁棒的正则，支持括号和空格
    pattern = r'([【\[]?第\s*[0-9一二三四五六七八九十百]+\s*[集章][】\]]?)'
    parts = re.split(pattern, text)
    
    episodes_dict = {}
    
    # prelude 处理
    prelude = parts[0].strip()
    
    # 如果 split 没分出来（即全文没匹配到标题）
    if len(parts) == 1:
        if text.strip():
            episodes_dict["第1集"] = text.strip()
        return episodes_dict

    for i in range(1, len(parts), 2):
        header = normalize_ep_name(parts[i])
        content = parts[i+1].strip() if i+1 < len(parts) else ""
        if header not in episodes_dict:
            episodes_dict[header] = content
        else:
            episodes_dict[header] += "\n" + content
            
    if prelude and "第1集" in episodes_dict:
        episodes_dict["第1集"] = prelude + "\n" + episodes_dict["第1集"]
    elif prelude:
        # 如果有前言但没有第一集，把前言塞进识别到的第一个集数里，或者默认第1集
        first_ep = list(episodes_dict.keys())[0] if episodes_dict else "第1集"
        if first_ep in episodes_dict:
            episodes_dict[first_ep] = prelude + "\n" + episodes_dict[first_ep]
        else:
            episodes_dict["第1集"] = prelude
        
    return episodes_dict

def ai_analyze_content(ep_name, ep_content, characters_config):
    """让 AI 在单次调用中完成 [句子拆分 + 角色匹配 + 情绪分析]"""
    roles_str = json.dumps(characters_config.get("roles", []), ensure_ascii=False, indent=2)

    prompt = f"""
你是一名剧本分解专家和资深配音导演。请将以下【{ep_name}】的剧本正文拆分为连续的片段，不得遗漏任何文字，并同步识别角色、类型和情绪。

【角色人设】
{roles_str}

【任务要求】
1. **全文覆盖**：严禁任何形式的总结、精简、删除、跳跃。必须包含该集提供的所有文字。
2. **片段分类 (type)**：
   - `dialogue`: 角色说出口的话（通常在双引号内）。
   - `monologue`: 角色的内心独白、心理活动、OS。
     *重要判定规则*：以冒号“：”为关键区分点。如果冒号前面没有明确指出谁在说话（或没有明确标注为旁白），则冒号后面的内容一律视为该角色的 `monologue` (独白)。
   - `narration`: 第三方视角的环境描述、动作描写、舞台说明、纯旁白。通常没有冒号，或者冒号前明确标注为“（旁白）”。
   - 在输出对话或是独白时，只输出冒号“：”后面的内容，冒号前面的内容均输出为旁白，不得省略任何句子。
   - 文章开头写的男主xx 女主xx 配角xx 为角色列表，不计入正文内容
3. **角色识别 (role)**：
   - `dialogue` 和 `monologue`：必须根据上下文准确识别出**具体角色姓名**（如“陆三四”）。
   - `narration`：角色统一标为“旁白”。
4. **情绪分析 (emotion)**：必须且只能从以下 9 种情绪中选择最合适的：
   - "happy" (高兴/欢快)
   - "sad" (悲伤/忧郁)
   - "angry" (愤怒/生气)
   - "fearful" (恐惧/害怕)
   - "disgusted" (厌恶/反感)
   - "surprised" (惊讶/震惊)
   - "calm" (中性/平静)
   - "fluent" (生动/活泼)
   - "whisper" (低语/耳语)
   - 旁白 (narration) 默认使用 "calm"。
5. **格式**：只返回 JSON 数组，不得有任何解释性文字。
[
  {{
    "episode": "{ep_name}",
    "type": "类型",
    "content": "文字内容",
    "role": "角色名",
    "emotion": "情绪标签"
  }},
  ...
]
"""
    
    current_model = ARK_MODEL_ID if LLM_PROVIDER == "ark" else GEMINI_MODEL_NAME
    print(f"[AI] {ep_name} -> 正在调用 {LLM_PROVIDER} | 模型: {current_model}...", flush=True)

    if LLM_PROVIDER == "ark":
        from openai import OpenAI
        import httpx
        client = OpenAI(
            base_url='https://ark.cn-beijing.volces.com/api/v3',
            api_key=ARK_API_KEY,
            http_client=httpx.Client(trust_env=False, timeout=60.0), # 缩短到 60 秒，避免死等
            timeout=60.0
        )
        try:
            completion = client.chat.completions.create(
                model=ARK_MODEL_ID,
                messages=[{"role": "user", "content": prompt + "\n【本集剧本内容】\n" + ep_content}]
            )
            content = completion.choices[0].message.content
        except Exception as e:
            print(f"\n[AI] 豆包 API 调用失败: {str(e)}", flush=True)
            return []
    else:
        import google.generativeai as genai
        genai.configure(api_key=GEMINI_API_KEY, transport='rest')
        model = genai.GenerativeModel(GEMINI_MODEL_NAME)
        try:
            # 增加一个 90 秒的限制（REST 模式通常能在这个时间内返回）
            response = model.generate_content(
                prompt + "\n【本集剧本内容】\n" + ep_content,
                generation_config=genai.types.GenerationConfig(response_mime_type="application/json"),
            )
            content = response.text
        except Exception as e:
            if "10060" in str(e) or "timed out" in str(e).lower():
                print(f"[AI] 错误：无法连接到 Google 服务器。请确保已开启科学上网代理，且网络通畅。", flush=True)
            raise e
    
    try:
        raw_response = content.strip()
        data = json.loads(raw_response)
        if isinstance(data, dict):
            segments = data.get("segments", data.get("result", list(data.values())[0]))
        else:
            segments = data
    except Exception:
        match = re.search(r'\[.*\]', content, re.DOTALL)
        if match:
            segments = json.loads(match.group(0))
        else:
            print(f"解析 {ep_name} 失败，返回内容：{content[:200]}")
            return []

    return segments

if __name__ == "__main__":
    target_episodes = sys.argv[1:]
    
    if not os.path.exists("test_script.txt"):
        print("错误：未找到 test_script.txt"); sys.exit(1)
    if not os.path.exists("characters.json"):
        print("错误：未找到 characters.json"); sys.exit(1)

    with open("test_script.txt", "r", encoding="utf-8") as f:
        script_text = f.read()
    with open("characters.json", "r", encoding="utf-8") as f:
        characters = json.load(f)

    # 1. 本地切分
    all_episodes_data = split_script_by_python(script_text)
    
    # 2. 确定需要处理的集数
    if not target_episodes:
        process_list = all_episodes_data.keys()
    else:
        # 统一规范化用户输入的参数
        normalized_targets = [normalize_ep_name(t) for t in target_episodes]
        process_list = [ep for ep in all_episodes_data.keys() if ep in normalized_targets]

    if not process_list:
        print("未匹配到任何集数内容，请检查。"); sys.exit(1)

    all_results = []
    for ep in process_list:
        ep_content = all_episodes_data[ep]
        if not ep_content.strip(): continue
        
        segments = ai_analyze_content(ep, ep_content, characters)
        
        # 实时显示分析预览，让用户能立刻看到结果
        if segments:
            print(f"\n--- 【{ep}】分析结果预览 ---", flush=True)
            for i, s in enumerate(segments, 1):
                role = s.get('role', '旁白')
                emotion = s.get('emotion', 'neutral')
                stype = s.get('type', 'narration')
                # 对独白增加特殊标识
                type_tag = "[独白]" if stype == "monologue" else ("[对话]" if stype == "dialogue" else "[旁白]")
                content = s.get('content', '').replace('\n', ' ')
                print(f"  {i:02d}. {type_tag} [{role}] ({emotion}): {content[:60]}{'...' if len(content)>60 else ''}", flush=True)
        
        all_results.extend(segments)

    # 3. 保存结果
    with open("step1_output.json", "w", encoding="utf-8") as f:
        json.dump(all_results, f, ensure_ascii=False, indent=2)
    with open("step2_output.json", "w", encoding="utf-8") as f:
        json.dump(all_results, f, ensure_ascii=False, indent=2)
    with open("step2_5_output.json", "w", encoding="utf-8") as f:
        json.dump(all_results, f, ensure_ascii=False, indent=2)

    print(f"\n[完成] 处理了 {len(process_list)} 集，结果已保存。")
