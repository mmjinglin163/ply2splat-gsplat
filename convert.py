#!/usr/bin/env python3
"""
PLY到SPLAT转换器

@description 简洁的PLY到SPLAT格式转换工具
@author PLY2SPLAT-GSPLAT Team
@version 1.0.0
"""

import os
import argparse
from ply_parser import PlayCanvasPLYParser
from splat_exporter import SuperSplatExporter


def convert_ply_to_splat(input_path: str, output_path: str, enable_filter: bool = True):
    """
    主转换函数：将PLY格式转换为SPLAT格式
    
    @param input_path: 输入PLY文件路径
    @param output_path: 输出SPLAT文件路径  
    @param enable_filter: 是否启用过滤模式
    """
    print(f"🔄 开始转换: {input_path} -> {output_path}")
    print(f"🔧 过滤模式: {'启用' if enable_filter else '禁用'}")
    
    # 解析PLY文件
    parser = PlayCanvasPLYParser()
    ply_data, format_type = parser.load_ply(input_path)
    
    print(f"📋 加载的数据属性:")
    if 'compressed_data' in ply_data:
        # 处理压缩PLY数据
        compressed = ply_data['compressed_data']
        print(f"   - 压缩PLY数据:")
        print(f"     - 顶点数量: {compressed['num_vertices']:,}")
        print(f"     - 块数量: {compressed['num_chunks']:,}")
        print(f"     - SH bands: {compressed['sh_bands']}")
        print(f"     - chunk_data: {compressed['chunk_data'].shape}")
        print(f"     - vertex_data: {compressed['vertex_data'].shape}")
        if compressed['sh_data'] is not None:
            print(f"     - sh_data: {compressed['sh_data'].shape}")
    else:
        # 处理普通PLY数据
        for key, array in ply_data.items():
            print(f"   - {key}: {array.shape}, 范围[{array.min():.3f}, {array.max():.3f}]")
    
    # 导出SPLAT文件
    exporter = SuperSplatExporter()
    exporter.export_splat(ply_data, output_path, enable_filter=enable_filter)
    
    print("🎉 转换完成！")


def main():
    """命令行入口函数"""
    parser = argparse.ArgumentParser(
        description="PLY到SPLAT转换器",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s input.ply output.splat                    # 带过滤转换
  %(prog)s input.ply output.splat --no-filter       # 无过滤转换
        """
    )
    
    parser.add_argument("input", help="输入PLY文件路径")
    parser.add_argument("output", help="输出SPLAT文件路径")
    parser.add_argument(
        "--no-filter", 
        action="store_true", 
        help="禁用过滤模式，保留所有高斯点"
    )
    parser.add_argument(
        "--version", 
        action="version", 
        version="PLY2SPLAT-GSPLAT 1.0.0"
    )
    
    args = parser.parse_args()
    
    # 检查输入文件
    if not os.path.exists(args.input):
        print(f"❌ 输入文件不存在: {args.input}")
        exit(1)
    
    try:
        convert_ply_to_splat(
            args.input, 
            args.output, 
            enable_filter=not args.no_filter
        )
    except FileNotFoundError as e:
        print(f"❌ 文件不存在: {e}")
        exit(1)
    except ValueError as e:
        print(f"❌ 数据格式错误: {e}")
        exit(1)
    except EOFError as e:
        print(f"❌ 文件读取错误: {e}")
        exit(1)
    except Exception as e:
        print(f"❌ 转换失败: {e}")
        import traceback
        traceback.print_exc()
        exit(1)


if __name__ == "__main__":
    main()