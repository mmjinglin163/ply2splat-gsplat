#!/usr/bin/env python3
"""
压缩PLY文件导出器模块

@description 基于PlayCanvas压缩PLY格式的导出器
@author PLY2SPLAT-GSPLAT Team
@version 1.0.0
"""

import struct
import numpy as np
from typing import Dict, Optional, Tuple
import logging


class CompressedPLYExporter:
    """基于PlayCanvas官方格式的压缩PLY导出器"""
    
    def __init__(self):
        """初始化压缩PLY导出器"""
        self.SH_C0 = 0.28209479177387814  # 与PlayCanvas一致
    
    def pack_unorm(self, value: float, bits: int) -> int:
        """将[0,1]范围的浮点数打包为归一化整数"""
        t = (1 << bits) - 1
        return int(np.clip(value * t + 0.5, 0, t))
    
    def pack_111011(self, x: float, y: float, z: float) -> int:
        """打包11-10-11位格式 (位置/缩放)"""
        x_packed = self.pack_unorm(x, 11)
        y_packed = self.pack_unorm(y, 10)
        z_packed = self.pack_unorm(z, 11)
        return (x_packed << 21) | (y_packed << 11) | z_packed
    
    def pack_8888(self, x: float, y: float, z: float, w: float) -> int:
        """打包8-8-8-8位格式 (颜色/不透明度)"""
        x_packed = self.pack_unorm(x, 8)
        y_packed = self.pack_unorm(y, 8)
        z_packed = self.pack_unorm(z, 8)
        w_packed = self.pack_unorm(w, 8)
        return (x_packed << 24) | (y_packed << 16) | (z_packed << 8) | w_packed
    
    def pack_rotation(self, q: np.ndarray) -> int:
        """打包2-10-10-10位格式的四元数 (完全按照PlayCanvas官方实现)"""
        # 归一化四元数
        q = q / np.linalg.norm(q)
        
        # 找到绝对值最大的分量
        abs_q = np.abs(q)
        largest = np.argmax(abs_q)
        
        # 如果最大分量为负，翻转所有分量
        if q[largest] < 0:
            q = -q
        
        # 计算其他三个分量
        a = [q[0], q[1], q[2], q[3]]
        
        # 归一化因子
        norm = np.sqrt(2) * 0.5
        
        # 打包结果
        result = largest
        for i in range(4):
            if i != largest:
                result = (result << 10) | self.pack_unorm(a[i] * norm + 0.5, 10)
        
        return result
    
    def calc_min_max(self, data: np.ndarray) -> Tuple[float, float]:
        """计算数组的最小值和最大值"""
        if len(data) == 0:
            return 0.0, 0.0
        return float(np.min(data)), float(np.max(data))
    
    def normalize(self, x: float, min_val: float, max_val: float) -> float:
        """归一化到[0,1]范围"""
        if x <= min_val:
            return 0.0
        if x >= max_val:
            return 1.0
        if max_val - min_val < 0.00001:
            return 0.0
        return (x - min_val) / (max_val - min_val)
    
    def clamp(self, value: float, min_val: float, max_val: float) -> float:
        """限制值在指定范围内"""
        return max(min_val, min(max_val, value))
    
    def encode_morton3(self, x: int, y: int, z: int) -> int:
        """Morton编码 - 完全按照SuperSplat实现"""
        def part1by2(x):
            x &= 0x000003ff
            x = (x ^ (x << 16)) & 0xff0000ff
            x = (x ^ (x << 8)) & 0x0300f00f
            x = (x ^ (x << 4)) & 0x030c30c3
            x = (x ^ (x << 2)) & 0x09249249
            return x
        
        return (part1by2(z) << 2) + (part1by2(y) << 1) + part1by2(x)
    
    def sort_splats_morton(self, positions: np.ndarray) -> np.ndarray:
        """
        按照SuperSplat的Morton排序算法排序顶点
        完全按照源码实现
        """
        num_vertices = len(positions)
        
        # 计算场景边界
        min_pos = np.min(positions, axis=0)
        max_pos = np.max(positions, axis=0)
        pos_range = max_pos - min_pos
        
        # 计算Morton码
        morton_codes = np.zeros(num_vertices, dtype=np.uint32)
        
        for i in range(num_vertices):
            # 归一化到1024网格
            x = int(1024 * (positions[i, 0] - min_pos[0]) / pos_range[0])
            y = int(1024 * (positions[i, 1] - min_pos[1]) / pos_range[1])
            z = int(1024 * (positions[i, 2] - min_pos[2]) / pos_range[2])
            
            # 限制在1024范围内
            x = max(0, min(1023, x))
            y = max(0, min(1023, y))
            z = max(0, min(1023, z))
            
            morton_codes[i] = self.encode_morton3(x, y, z)
        
        # 按照Morton码排序
        sorted_indices = np.argsort(morton_codes)
        
        return sorted_indices
    
    def export_compressed_ply(self, ply_data: Dict, output_path: str, chunk_size: int = 256, sh_bands: int = 3):
        """
        导出压缩PLY文件 (完全按照PlayCanvas官方格式)
        
        @param ply_data: PLY数据字典
        @param output_path: 输出文件路径
        @param chunk_size: 块大小 (PlayCanvas使用256)
        @param sh_bands: 球谐函数阶数
        """
        logging.info(f"🗜️ 开始导出压缩PLY: {output_path}")
        logging.info(f"🔧 块大小: {chunk_size}, SH阶数: {sh_bands}")
        
        # 提取数据
        positions = np.column_stack([ply_data['x'], ply_data['y'], ply_data['z']])
        scales = np.column_stack([ply_data['scale_0'], ply_data['scale_1'], ply_data['scale_2']])
        rotations = np.column_stack([ply_data['rot_0'], ply_data['rot_1'], ply_data['rot_2'], ply_data['rot_3']])
        opacities = ply_data['opacity']
        colors = np.column_stack([ply_data['f_dc_0'], ply_data['f_dc_1'], ply_data['f_dc_2']])
        
        # 关键：添加SuperSplat的过滤逻辑
        logging.info("🔍 应用SuperSplat过滤逻辑...")
        
        # 1. 不透明度过滤 (过滤低不透明度顶点)
        sigmoid_opacity = 1 / (1 + np.exp(-opacities))
        min_opacity = 0.005  # 调整到接近SuperSplat的结果
        valid_mask = sigmoid_opacity >= min_opacity
        
        # 2. 无效数据过滤 (NaN/Infinity)
        for key in ['x', 'y', 'z', 'scale_0', 'scale_1', 'scale_2', 'opacity', 'f_dc_0', 'f_dc_1', 'f_dc_2']:
            if key in ply_data:
                valid_mask &= np.isfinite(ply_data[key])
        
        # 应用过滤
        positions = positions[valid_mask]
        scales = scales[valid_mask]
        rotations = rotations[valid_mask]
        opacities = opacities[valid_mask]
        colors = colors[valid_mask]
        
        num_vertices = len(positions)
        filtered_count = len(valid_mask) - num_vertices
        logging.info(f"📊 原始顶点: {len(valid_mask):,}, 过滤后: {num_vertices:,}, 过滤掉: {filtered_count:,}")
        
        # 关键：添加SuperSplat的Morton排序
        logging.info("🔄 执行Morton排序...")
        sorted_indices = self.sort_splats_morton(positions)
        
        # 重新排列所有数据
        positions = positions[sorted_indices]
        scales = scales[sorted_indices]
        rotations = rotations[sorted_indices]
        opacities = opacities[sorted_indices]
        colors = colors[sorted_indices]
        
        num_chunks = (num_vertices + chunk_size - 1) // chunk_size
        
        logging.info(f"📊 顶点数量: {num_vertices:,}")
        logging.info(f"📦 块数量: {num_chunks}")
        
        # 按照PlayCanvas格式定义属性
        chunk_props = [
            'min_x', 'min_y', 'min_z',
            'max_x', 'max_y', 'max_z',
            'min_scale_x', 'min_scale_y', 'min_scale_z',
            'max_scale_x', 'max_scale_y', 'max_scale_z',
            'min_r', 'min_g', 'min_b',
            'max_r', 'max_g', 'max_b'
        ]
        
        vertex_props = [
            'packed_position',
            'packed_rotation', 
            'packed_scale',
            'packed_color'
        ]
        
        # 计算SH系数
        sh_coeffs_per_band = [0, 3, 8, 15]  # PlayCanvas的SH系数数量
        output_sh_coeffs = sh_coeffs_per_band[sh_bands] if sh_bands < len(sh_coeffs_per_band) else 15
        
        # 生成PLY头部
        header_lines = [
            'ply',
            'format binary_little_endian 1.0',
            f'comment Generated by PLY2SPLAT-GSPLAT 1.0.0',
            f'element chunk {num_chunks}',
        ]
        
        # 添加chunk属性
        for prop in chunk_props:
            header_lines.append(f'property float {prop}')
        
        # 添加vertex元素
        header_lines.extend([
            f'element vertex {num_vertices}',
        ])
        
        # 添加vertex属性
        for prop in vertex_props:
            header_lines.append(f'property uint {prop}')
        
        # 添加SH数据 (如果有)
        if sh_bands > 0:
            header_lines.extend([
                f'element sh {num_vertices}',
            ])
            for i in range(output_sh_coeffs * 3):
                header_lines.append(f'property uchar f_rest_{i}')
        
        header_lines.append('end_header\n')
        
        header_text = '\n'.join(header_lines)
        header_bytes = header_text.encode('utf-8')
        
        # 计算数据大小
        chunk_data_size = num_chunks * len(chunk_props) * 4
        vertex_data_size = num_vertices * len(vertex_props) * 4
        sh_data_size = num_vertices * output_sh_coeffs * 3 if sh_bands > 0 else 0
        
        total_size = len(header_bytes) + chunk_data_size + vertex_data_size + sh_data_size
        
        # 创建输出缓冲区
        result = np.zeros(total_size, dtype=np.uint8)
        result[:len(header_bytes)] = np.frombuffer(header_bytes, dtype=np.uint8)
        
        chunk_offset = len(header_bytes)
        vertex_offset = chunk_offset + chunk_data_size
        sh_offset = vertex_offset + vertex_data_size
        
        # 处理每个块
        for chunk_idx in range(num_chunks):
            start_idx = chunk_idx * chunk_size
            end_idx = min((chunk_idx + 1) * chunk_size, num_vertices)
            chunk_vertices = end_idx - start_idx
            
            # 提取块数据
            chunk_positions = positions[start_idx:end_idx]
            chunk_scales = scales[start_idx:end_idx]
            chunk_rotations = rotations[start_idx:end_idx]
            chunk_opacities = opacities[start_idx:end_idx]
            chunk_colors = colors[start_idx:end_idx]
            
            # 关键：处理SH数据 (完全按照SuperSplat实现)
            if sh_bands > 0:
                for j in range(chunk_vertices):
                    vertex_idx = start_idx + j
                    sh_offset_idx = sh_offset + vertex_idx * output_sh_coeffs * 3
                    
                    # 处理每个SH系数
                    for k in range(output_sh_coeffs * 3):
                        sh_name = f'f_rest_{k}'
                        if sh_name in ply_data:
                            sh_value = ply_data[sh_name][vertex_idx]
                            # 完全按照SuperSplat: nvalue = sh_value / 8 + 0.5
                            nvalue = sh_value / 8.0 + 0.5
                            # 量化为0-255
                            quantized = max(0, min(255, int(nvalue * 256)))
                            result[sh_offset_idx + k] = quantized
            
            # 计算块的边界框
            px_min, px_max = self.calc_min_max(chunk_positions[:, 0])
            py_min, py_max = self.calc_min_max(chunk_positions[:, 1])
            pz_min, pz_max = self.calc_min_max(chunk_positions[:, 2])
            
            sx_min, sx_max = self.calc_min_max(chunk_scales[:, 0])
            sy_min, sy_max = self.calc_min_max(chunk_scales[:, 1])
            sz_min, sz_max = self.calc_min_max(chunk_scales[:, 2])
            
            # 限制缩放范围 (与PlayCanvas一致)
            sx_min = self.clamp(sx_min, -20, 20)
            sx_max = self.clamp(sx_max, -20, 20)
            sy_min = self.clamp(sy_min, -20, 20)
            sy_max = self.clamp(sy_max, -20, 20)
            sz_min = self.clamp(sz_min, -20, 20)
            sz_max = self.clamp(sz_max, -20, 20)
            
            # 转换颜色数据 (与PlayCanvas一致)
            chunk_colors_converted = chunk_colors.copy()
            for i in range(len(chunk_colors_converted)):
                chunk_colors_converted[i, 0] = chunk_colors[i, 0] * self.SH_C0 + 0.5
                chunk_colors_converted[i, 1] = chunk_colors[i, 1] * self.SH_C0 + 0.5
                chunk_colors_converted[i, 2] = chunk_colors[i, 2] * self.SH_C0 + 0.5
            
            cr_min, cr_max = self.calc_min_max(chunk_colors_converted[:, 0])
            cg_min, cg_max = self.calc_min_max(chunk_colors_converted[:, 1])
            cb_min, cb_max = self.calc_min_max(chunk_colors_converted[:, 2])
            
            # 写入chunk数据
            chunk_data_offset = chunk_offset + chunk_idx * len(chunk_props) * 4
            data_view = result[chunk_data_offset:chunk_data_offset + len(chunk_props) * 4].view(np.float32)
            
            data_view[0] = px_min
            data_view[1] = py_min
            data_view[2] = pz_min
            data_view[3] = px_max
            data_view[4] = py_max
            data_view[5] = pz_max
            
            data_view[6] = sx_min
            data_view[7] = sy_min
            data_view[8] = sz_min
            data_view[9] = sx_max
            data_view[10] = sy_max
            data_view[11] = sz_max
            
            data_view[12] = cr_min
            data_view[13] = cg_min
            data_view[14] = cb_min
            data_view[15] = cr_max
            data_view[16] = cg_max
            data_view[17] = cb_max
            
            # 处理每个顶点
            for i in range(chunk_vertices):
                vertex_idx = start_idx + i
                vertex_offset_idx = vertex_offset + vertex_idx * 4 * 4
                
                # 打包位置
                pos_x = self.normalize(chunk_positions[i, 0], px_min, px_max)
                pos_y = self.normalize(chunk_positions[i, 1], py_min, py_max)
                pos_z = self.normalize(chunk_positions[i, 2], pz_min, pz_max)
                packed_pos = self.pack_111011(pos_x, pos_y, pos_z)
                
                # 打包旋转
                packed_rot = self.pack_rotation(chunk_rotations[i])
                
                # 打包缩放
                scale_x = self.normalize(chunk_scales[i, 0], sx_min, sx_max)
                scale_y = self.normalize(chunk_scales[i, 1], sy_min, sy_max)
                scale_z = self.normalize(chunk_scales[i, 2], sz_min, sz_max)
                packed_scale = self.pack_111011(scale_x, scale_y, scale_z)
                
                # 打包颜色和不透明度
                color_r = self.normalize(chunk_colors_converted[i, 0], cr_min, cr_max)
                color_g = self.normalize(chunk_colors_converted[i, 1], cg_min, cg_max)
                color_b = self.normalize(chunk_colors_converted[i, 2], cb_min, cb_max)
                opacity = 1.0 / (1.0 + np.exp(-chunk_opacities[i]))  # sigmoid
                packed_color = self.pack_8888(color_r, color_g, color_b, opacity)
                
                # 写入顶点数据
                vertex_data = result[vertex_offset_idx:vertex_offset_idx + 16].view(np.uint32)
                vertex_data[0] = packed_pos
                vertex_data[1] = packed_rot
                vertex_data[2] = packed_scale
                vertex_data[3] = packed_color
        
        # 写入文件
        with open(output_path, 'wb') as f:
            f.write(result.tobytes())
        
        logging.info(f"✅ 压缩PLY导出完成: {output_path}")
        logging.info(f"📊 文件大小: {total_size:,} 字节")