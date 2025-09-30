#!/usr/bin/env python3
"""
PLY到SPLAT转换器

@description 简洁的PLY到SPLAT格式转换工具
@author PLY2SPLAT-GSPLAT Team
@version 1.0.0
"""

import os
import argparse
import logging
from ply_parser import PlayCanvasPLYParser
from splat_exporter import SuperSplatExporter
from compressed_ply_exporter import CompressedPLYExporter
logging.basicConfig(
    filename='myout.log',
    filemode='a',
    format='%(asctime)s %(levelname)s: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    level=logging.INFO
)


def convert_ply_to_splat(input_path: str, output_path: str, enable_filter: bool = True):
    """
    主转换函数：将PLY格式转换为SPLAT格式
    
    @param input_path: 输入PLY文件路径
    @param output_path: 输出SPLAT文件路径  
    @param enable_filter: 是否启用过滤模式
    """
    logging.info(f"🔄 开始转换: {input_path} -> {output_path}")
    logging.info(f"🔧 过滤模式: {'启用' if enable_filter else '禁用'}")
    
    # 解析PLY文件
    parser = PlayCanvasPLYParser()
    ply_data, format_type = parser.load_ply(input_path)
    
    logging.info(f"📋 加载的数据属性:")
    if 'compressed_data' in ply_data:
        # 处理压缩PLY数据
        compressed = ply_data['compressed_data']
        logging.info(f"   - 压缩PLY数据:")
        logging.info(f"     - 顶点数量: {compressed['num_vertices']:,}")
        logging.info(f"     - 块数量: {compressed['num_chunks']:,}")
        logging.info(f"     - SH bands: {compressed['sh_bands']}")
        logging.info(f"     - chunk_data: {compressed['chunk_data'].shape}")
        logging.info(f"     - vertex_data: {compressed['vertex_data'].shape}")
        if compressed['sh_data'] is not None:
            logging.info(f"     - sh_data: {compressed['sh_data'].shape}")
    else:
        # 处理普通PLY数据
        for key, array in ply_data.items():
            logging.info(f"   - {key}: {array.shape}, 范围[{array.min():.3f}, {array.max():.3f}]")
    
    # 导出SPLAT文件
    exporter = SuperSplatExporter()
    exporter.export_splat(ply_data, output_path, enable_filter=enable_filter)
    
    logging.info("🎉 转换完成！")


def convert_ply_to_compressed_ply(input_path: str, output_path: str, chunk_size: int = 256, sh_bands: int = 3):
    """
    主转换函数：将PLY格式转换为压缩PLY格式
    
    @param input_path: 输入PLY文件路径
    @param output_path: 输出压缩PLY文件路径
    @param chunk_size: 块大小
    @param sh_bands: 球谐函数阶数
    """
    logging.info(f"🗜️ 开始压缩转换: {input_path} -> {output_path}")
    logging.info(f"🔧 块大小: {chunk_size}, SH阶数: {sh_bands}")
    
    # 解析PLY文件
    parser = PlayCanvasPLYParser()
    ply_data, format_type = parser.load_ply(input_path)
    
    # 检查是否为压缩PLY
    if 'compressed_data' in ply_data:
        logging.warning("⚠️ 输入文件已经是压缩PLY格式，直接复制")
        import shutil
        shutil.copy2(input_path, output_path)
        logging.info("✅ 压缩PLY复制完成！")
        return
    
    logging.info(f"📋 加载的数据属性:")
    for key, array in ply_data.items():
        logging.info(f"   - {key}: {array.shape}, 范围[{array.min():.3f}, {array.max():.3f}]")
    
    # 导出压缩PLY文件
    exporter = CompressedPLYExporter()
    exporter.export_compressed_ply(ply_data, output_path, chunk_size=chunk_size, sh_bands=sh_bands)
    
    logging.info("🎉 压缩转换完成！")


def main():
    """命令行入口函数"""
    parser = argparse.ArgumentParser(
        description="PLY格式转换器 - 支持SPLAT和压缩PLY输出",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s input.ply output.splat                    # PLY转SPLAT (带过滤)
  %(prog)s input.ply output.splat --no-filter       # PLY转SPLAT (无过滤)
  %(prog)s input.ply output.ply --compressed        # PLY转压缩PLY
  %(prog)s input.ply output.ply --compressed --chunk-size 2048 --sh-bands 4  # 自定义压缩参数
        """
    )
    
    parser.add_argument("input", help="输入PLY文件路径")
    parser.add_argument("output", help="输出文件路径")
    parser.add_argument(
        "--no-filter", 
        action="store_true", 
        help="禁用过滤模式，保留所有高斯点 (仅用于SPLAT输出)"
    )
    parser.add_argument(
        "--compressed",
        action="store_true",
        help="输出压缩PLY格式而不是SPLAT格式"
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=256,
        help="压缩PLY的块大小 (默认: 256, 与PlayCanvas官方一致)"
    )
    parser.add_argument(
        "--sh-bands",
        type=int,
        default=3,
        help="球谐函数阶数 (默认: 3)"
    )
    parser.add_argument(
        "--version", 
        action="version", 
        version="PLY2SPLAT-GSPLAT 1.0.0"
    )
    
    args = parser.parse_args()
    
    # 检查输入文件
    if not os.path.exists(args.input):
        logging.error(f"❌ 输入文件不存在: {args.input}")
        exit(1)
    
    try:
        if args.compressed:
            # 压缩PLY转换
            convert_ply_to_compressed_ply(
                args.input,
                args.output,
                chunk_size=args.chunk_size,
                sh_bands=args.sh_bands
            )
        else:
            # SPLAT转换
            convert_ply_to_splat(
                args.input, 
                args.output, 
                enable_filter=not args.no_filter
            )
    except FileNotFoundError as e:
        logging.error(f"❌ 文件不存在: {e}")
        exit(1)
    except ValueError as e:
        logging.error(f"❌ 数据格式错误: {e}")
        exit(1)
    except EOFError as e:
        logging.error(f"❌ 文件读取错误: {e}")
        exit(1)
    except Exception as e:
        logging.error(f"❌ 转换失败: {e}")
        import traceback
        logging.error(traceback.format_exc())
        exit(1)


if __name__ == "__main__":
    main()