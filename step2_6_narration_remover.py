import json
import os
import sys

def remove_narrations(input_file, output_file, target_episodes=None):
    if not os.path.exists(input_file):
        print(f"错误：未找到输入文件 {input_file}")
        return False

    with open(input_file, "r", encoding="utf-8") as f:
        all_segments = json.load(f)

    # 如果指定了集数，则只处理这些集数
    if target_episodes:
        segments = [s for s in all_segments if s.get('episode') in target_episodes]
    else:
        segments = all_segments

    # 记录并显示要去除的旁白内容
    narrations = [s for s in segments if s.get('type') == 'narration']
    if narrations:
        print("\n--- [REMOVING] 正在从列表中移除以下旁白内容 ---")
        for i, n in enumerate(narrations, 1):
            content = n.get('content', '').replace('\n', ' ')
            try:
                print(f"  [移除 {i}] {content[:60]}{'...' if len(content) > 60 else ''}")
            except:
                print(f"  [移除 {i}] (内容包含特殊编码)")
        print("-------------------------------------------\n")

    # 过滤掉类型为 narration 的片段
    filtered_segments = [s for s in segments if s.get('type') != 'narration']
    
    # 显示过滤后的对话内容
    if filtered_segments:
        print("\n--- ✅ 最终保留的对话内容 (将进行配音) ---")
        for i, s in enumerate(filtered_segments, 1):
            role = s.get('role', '未知')
            content = s.get('content', '').replace('\n', ' ')
            print(f"  [对话 {i}] [{role}]: {content[:60]}{'...' if len(content) > 60 else ''}")
        print("-------------------------------------------\n")
    
    removed_count = len(segments) - len(filtered_segments)
    print(f"[{','.join(target_episodes) if target_episodes else '全部'}] 处理完成：已过滤旁白 {removed_count} 段，剩余对话 {len(filtered_segments)} 段。", flush=True)

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(filtered_segments, f, ensure_ascii=False, indent=2)
    
    print(f"处理后的结果已保存至 {output_file}")
    return True

if __name__ == "__main__":
    # 获取集数参数
    target_episodes = sys.argv[1:]
    
    # 默认处理最新的情绪分析结果，如果没有则处理识别结果
    input_f = "step2_5_output.json" if os.path.exists("step2_5_output.json") else "step2_output.json"
    output_f = "step2_5_output.json" # 直接覆盖，因为通常这是最后一步过滤
    
    remove_narrations(input_f, output_f, target_episodes)

