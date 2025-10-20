from fontTools.ttLib import TTFont
import pandas as pd
import os

def extract_font_characters(font_path, output_csv="character_map.csv"):
    """
    从字体文件中提取字符映射表
    
    Args:
        font_path: 字体文件路径
        output_csv: 输出CSV文件名
    """
    print(f"🔍 处理字体文件: {font_path}")
    
    # 1. 加载 .woff2 文件
    font = TTFont(font_path)
    
    # 2. 获取 cmap（字符 → 字形名）
    cmap = font["cmap"].getBestCmap()
    
    print(f"📊 找到 {len(cmap)} 个字符映射")
    
    # 3. 生成表格数据
    data = []
    for code, name in cmap.items():
        # 对于PUA字符，使用十六进制表示而不是chr()
        if 0xE000 <= code <= 0xF8FF:  # 私有使用区
            char_repr = f"[PUA-{code:04X}]"
        else:
            try:
                char_repr = chr(code)
            except ValueError:
                char_repr = f"[{code:04X}]"
        
        data.append({
            "Unicode_Dec": code,
            "Unicode_Hex": f"0x{code:04X}",
            "Character": char_repr,
            "GlyphName": name,
            "Image_File": f"{code}_{name}.jpg"
        })
    
    # 4. 创建DataFrame并导出为CSV
    df = pd.DataFrame(data)
    df = df.sort_values('Unicode_Dec')  # 按Unicode值排序
    
    df.to_csv(output_csv, index=False, encoding="utf-8-sig")
    
    print(f"✅ 已导出字符对应表：{output_csv}")
    print(f"📊 包含 {len(df)} 个字符")
    
    return df

def main():
    """主函数"""
    print("🔍 字体字符提取工具")
    print("=" * 50)
    
    # 字体文件列表
    font_files = [
        "woff2/dc027189e0ba4cd-500.woff2",
        "woff2/dc027189e0ba4cd.woff2"
    ]
    
    all_data = []
    
    for font_file in font_files:
        if os.path.exists(font_file):
            output_file = f"character_map_{os.path.basename(font_file).replace('.woff2', '')}.csv"
            df = extract_font_characters(font_file, output_file)
            all_data.append(df)
        else:
            print(f"❌ 字体文件不存在: {font_file}")
    
    # 合并所有数据
    if all_data:
        combined_df = pd.concat(all_data, ignore_index=True)
        combined_df = combined_df.drop_duplicates(subset=['Unicode_Dec'])  # 去重
        combined_df = combined_df.sort_values('Unicode_Dec')
        
        combined_df.to_csv("complete_character_map.csv", index=False, encoding="utf-8-sig")
        print(f"\n🎉 合并完成！")
        print(f"📊 总共 {len(combined_df)} 个唯一字符")
        print(f"✅ 完整映射表已保存：complete_character_map.csv")

if __name__ == "__main__":
    main()