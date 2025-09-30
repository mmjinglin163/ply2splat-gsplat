#!/usr/bin/env python3
"""
批量转换PLY到压缩PLY格式
======================

批量处理data目录中的所有PLY文件，转换为压缩PLY格式。

使用方法:
    python3 examples/batch_convert_compressed_ply.py
"""

import os
import sys
import time
import logging
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from ply_parser import PlayCanvasPLYParser
from compressed_ply_exporter import CompressedPLYExporter

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)


def batch_convert_compressed_ply():
    """批量转换PLY文件到压缩PLY格式"""
    print("🚀 批量转换PLY到压缩PLY格式")
    print("=" * 60)
    
    # 设置路径
    data_dir = project_root / "data"
    output_dir = project_root / "batch_output"
    
    # 创建输出目录
    output_dir.mkdir(exist_ok=True)
    
    # 查找所有PLY文件
    ply_files = list(data_dir.glob("*.ply"))
    
    if not ply_files:
        print("❌ 在data目录中没有找到PLY文件")
        return False
    
    print(f"📁 找到 {len(ply_files)} 个PLY文件:")
    for ply_file in ply_files:
        print(f"   - {ply_file.name}")
    
    print(f"\n📁 输出目录: {output_dir}")
    
    # 初始化解析器和导出器
    parser = PlayCanvasPLYParser()
    exporter = CompressedPLYExporter()
    
    # 统计信息
    success_count = 0
    total_size_before = 0
    total_size_after = 0
    total_time = 0
    
    # 处理每个文件
    for i, ply_file in enumerate(ply_files, 1):
        print(f"\n🔄 处理文件 {i}/{len(ply_files)}: {ply_file.name}")
        print("-" * 50)
        
        try:
            # 获取文件信息
            input_size = ply_file.stat().st_size
            total_size_before += input_size
            
            print(f"📊 输入文件大小: {input_size:,} 字节")
            
            # 解析PLY文件
            print("🔍 解析PLY文件...")
            ply_data, format_type = parser.load_ply(str(ply_file))
            
            print(f"✅ PLY解析成功!")
            print(f"   格式类型: {format_type}")
            print(f"   数据属性: {len(ply_data)} 个")
            
            # 生成输出文件名
            output_file = output_dir / f"{ply_file.stem}.compressed.ply"
            
            # 转换开始时间
            start_time = time.time()
            
            # 导出压缩PLY文件
            print("🗜️ 导出压缩PLY文件...")
            exporter.export_compressed_ply(
                ply_data,
                str(output_file),
                chunk_size=256,  # SuperSplat标准
                sh_bands=3       # 3阶球谐函数
            )
            
            # 转换结束时间
            end_time = time.time()
            processing_time = end_time - start_time
            total_time += processing_time
            
            # 获取输出文件信息
            output_size = output_file.stat().st_size
            total_size_after += output_size
            compression_rate = (1 - output_size / input_size) * 100
            
            print(f"✅ 转换成功!")
            print(f"📊 输出文件大小: {output_size:,} 字节")
            print(f"🗜️ 压缩率: {compression_rate:.1f}%")
            print(f"⏱️ 处理时间: {processing_time:.2f}秒")
            
            success_count += 1
            
        except Exception as e:
            print(f"❌ 转换失败: {e}")
            import traceback
            print(traceback.format_exc())
            continue
    
    # 输出总结
    print(f"\n🎉 批量转换完成!")
    print("=" * 60)
    print(f"📊 处理统计:")
    print(f"   - 总文件数: {len(ply_files)}")
    print(f"   - 成功转换: {success_count}")
    print(f"   - 失败数量: {len(ply_files) - success_count}")
    print(f"   - 成功率: {success_count / len(ply_files) * 100:.1f}%")
    
    print(f"\n📦 文件大小统计:")
    print(f"   - 原始总大小: {total_size_before:,} 字节 ({total_size_before / 1024 / 1024:.1f} MB)")
    print(f"   - 压缩总大小: {total_size_after:,} 字节 ({total_size_after / 1024 / 1024:.1f} MB)")
    print(f"   - 总体压缩率: {(1 - total_size_after / total_size_before) * 100:.1f}%")
    print(f"   - 空间节省: {total_size_before - total_size_after:,} 字节 ({(total_size_before - total_size_after) / 1024 / 1024:.1f} MB)")
    
    print(f"\n⏱️ 时间统计:")
    print(f"   - 总处理时间: {total_time:.2f}秒")
    print(f"   - 平均每文件: {total_time / len(ply_files):.2f}秒")
    print(f"   - 平均每MB: {total_time / (total_size_before / 1024 / 1024):.2f}秒/MB")
    
    print(f"\n📁 输出文件位置: {output_dir}")
    print("✅ 所有压缩PLY文件已生成，可以在PlayCanvas中正常使用!")
    
    return success_count == len(ply_files)


def main():
    """主函数"""
    try:
        success = batch_convert_compressed_ply()
        if success:
            print(f"\n🎉 所有文件转换成功!")
        else:
            print(f"\n⚠️ 部分文件转换失败，请检查日志")
    except KeyboardInterrupt:
        print(f"\n⏹️ 用户中断操作")
    except Exception as e:
        print(f"\n❌ 程序异常: {e}")
        import traceback
        print(traceback.format_exc())


if __name__ == "__main__":
    main()