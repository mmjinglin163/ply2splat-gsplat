#!/usr/bin/env python3
"""
批量PLY到SPLAT转换示例
===================

此示例演示了如何批量处理多个PLY文件。

使用方法:
    python batch_conversion.py [输入目录] [输出目录]
"""

import sys
import os
import glob
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from convert import convert_ply_to_splat


def batch_convert(input_dir: str, output_dir: str, use_filter: bool = True):
    """
    批量转换PLY文件到SPLAT格式
    
    参数:
        input_dir: 输入目录路径
        output_dir: 输出目录路径  
        use_filter: 是否使用过滤版本的转换器
    """
    print(f"🔄 批量转换模式: {'过滤版本' if use_filter else '无过滤版本'}")
    print(f"📁 输入目录: {input_dir}")
    print(f"📁 输出目录: {output_dir}")
    print("=" * 60)
    
    # 创建输出目录
    os.makedirs(output_dir, exist_ok=True)
    
    # 查找所有PLY文件
    ply_files = glob.glob(os.path.join(input_dir, "*.ply"))
    
    if not ply_files:
        print(f"❌ 在 {input_dir} 中未找到PLY文件")
        return
    
    print(f"📋 找到 {len(ply_files)} 个PLY文件")
    print()
    
    success_count = 0
    failed_files = []
    
    for i, ply_file in enumerate(ply_files, 1):
        print(f"[{i}/{len(ply_files)}] 处理: {os.path.basename(ply_file)}")
        
        # 生成输出文件名
        base_name = Path(ply_file).stem
        output_file = os.path.join(output_dir, f"{base_name}.splat")
        
        try:
            # 执行转换
            convert_ply_to_splat(ply_file, output_file)
            success_count += 1
            
            # 显示文件大小信息
            input_size = os.path.getsize(ply_file)
            output_size = os.path.getsize(output_file)
            print(f"   ✅ 成功 - 输入: {input_size:,} 字节, 输出: {output_size:,} 字节")
            
        except Exception as e:
            print(f"   ❌ 失败: {e}")
            failed_files.append(ply_file)
        
        print()
    
    # 显示总结
    print("=" * 60)
    print("📊 批量转换完成:")
    print(f"   - 成功: {success_count}/{len(ply_files)} 个文件")
    print(f"   - 失败: {len(failed_files)} 个文件")
    
    if failed_files:
        print("\n❌ 失败的文件:")
        for file in failed_files:
            print(f"   - {os.path.basename(file)}")


def main():
    """主函数"""
    print("🌟 PLY2SPLAT-GSPLAT 批量转换示例")
    print("=" * 50)
    
    # 获取命令行参数
    if len(sys.argv) >= 3:
        input_dir = sys.argv[1]
        output_dir = sys.argv[2]
    else:
        # 使用默认路径
        input_dir = "../data"
        output_dir = "../out"
        print("使用默认目录:")
    
    # 检查输入目录
    if not os.path.exists(input_dir):
        print(f"❌ 输入目录不存在: {input_dir}")
        print("请创建目录并放入PLY文件，或指定正确的输入目录")
        return
    
    try:
        batch_convert(input_dir, output_dir)
    except Exception as e:
        print(f"❌ 批量转换失败: {e}")


if __name__ == "__main__":
    main()