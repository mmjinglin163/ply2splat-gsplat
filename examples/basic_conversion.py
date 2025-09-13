#!/usr/bin/env python3
"""
基本PLY到SPLAT转换示例
====================

此示例演示了如何使用ply2splat-gsplat进行基本的格式转换。

使用方法:
    python basic_conversion.py
"""

import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from convert import convert_ply_to_splat


def main():
    """演示基本转换功能"""
    print("🌟 PLY2SPLAT-GSPLAT 基本转换示例")
    print("=" * 50)
    
    # 输入输出文件路径
    input_file = "garden_table.ply"
    output_file = "garden_table_converted.splat"
    
    # 检查输入文件是否存在
    if not os.path.exists(input_file):
        print(f"❌ 输入文件不存在: {input_file}")
        print("请确保将PLY文件放在项目根目录下")
        return
    
    try:
        print(f"📁 输入文件: {input_file}")
        print(f"📁 输出文件: {output_file}")
        print()
        
        # 执行转换
        convert_ply_to_splat(input_file, output_file)
        
        # 显示结果信息
        if os.path.exists(output_file):
            input_size = os.path.getsize(input_file)
            output_size = os.path.getsize(output_file)
            
            print()
            print("📊 转换结果:")
            print(f"   - 输入文件大小: {input_size:,} 字节")
            print(f"   - 输出文件大小: {output_size:,} 字节")
            print(f"   - 压缩比: {input_size/output_size:.2f}:1")
            
    except Exception as e:
        print(f"❌ 转换失败: {e}")
        return


if __name__ == "__main__":
    main()