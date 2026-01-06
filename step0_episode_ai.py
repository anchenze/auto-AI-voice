import json
import os
import re
import sys

def normalize_ep_name(name):
    """
    将识别到的多种标志统一规范化为 '第X集'
    支持：第一集、第1集、第一章、第1章
    """
    if not name: return "第1集"
    # 提取数字部分
    match = re.search(r'([0-9一二三四五六七八九十百]+)', name)
    if match:
        num_part = match.group(1)
        if not num_part.isdigit():
            # 汉字转数字逻辑 (支持到百位)
            cn_map = {'一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9, '十': 10}
            if len(num_part) == 1:
                res = cn_map.get(num_part, 1)
            elif len(num_part) == 2 and num_part[0] == '十':
                res = 10 + cn_map.get(num_part[1], 0)
            elif len(num_part) == 2 and num_part[1] == '十':
                res = cn_map.get(num_part[0], 1) * 10
            elif len(num_part) == 3:
                res = cn_map.get(num_part[0], 1) * 10 + cn_map.get(num_part[2], 0)
            else: res = 1
            num_part = str(res)
        else:
            num_part = str(int(num_part)) # 去掉前导0
        return f"第{num_part}集"
    return "第1集"

def python_detect_episodes(text):
    """用本地正则识别集数，不走 AI，省 Token"""
    # 匹配：第一集、第1集、第一章、第1章 (支持可选的括号、空格)
    # 支持格式如：【第1集】、第 1 集、第1章
    pattern = r'[【\[]?第\s*[0-9一二三四五六七八九十百]+\s*[集章][】\]]?'
    found = re.findall(pattern, text)
    
    # 规范化并去重
    normalized = []
    for f in found:
        name = normalize_ep_name(f)
        if name not in normalized:
            normalized.append(name)
    
    # 如果没搜到任何标志，说明剧本里可能真的没写，这时候才默认第1集
    # 如果剧本里写了 "第55集" 但没搜到，说明正则还是不够强
    if not normalized:
        print("警告：未在剧本中发现明确的集数标志（如：第1集、第一章）。默认归为 第1集")
        normalized = ["第1集"]
    return normalized

if __name__ == "__main__":
    if not os.path.exists("test_script.txt"):
        print("错误：未找到 test_script.txt")
        sys.exit(1)

    with open("test_script.txt", "r", encoding="utf-8") as f:
        script_text = f.read()

    print(f"正在进行本地脚本扫描（耗时 0ms，消耗 Token: 0）...", flush=True)
    episodes = python_detect_episodes(script_text)

    print("\n--- 识别结果 ---")
    for i, ep in enumerate(episodes, 1):
        print(f"{i}. {ep}")

    with open("step0_episodes.json", "w", encoding="utf-8") as f:
        json.dump(episodes, f, ensure_ascii=False, indent=2)

    print("\n已保存至 step0_episodes.json")
