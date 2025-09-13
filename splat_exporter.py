#!/usr/bin/env python3
"""
SPLAT文件导出器模块

@description 基于SuperSplat serializeSplat的精确实现
@author PLY2SPLAT-GSPLAT Team
@version 1.0.0
"""

import struct
import numpy as np
from typing import Dict


class SuperSplatExporter:
    """完全基于SuperSplat serializeSplat的SPLAT导出器"""
    
    def __init__(self):
        self.SH_C0 = 0.28209479177387814  # 与SuperSplat完全一致
    
    def unpack_unorm(self, value: int, bits: int) -> float:
        """解包归一化整数到[0,1]范围"""
        t = (1 << bits) - 1
        return (value & t) / t
    
    def unpack_111011(self, value: int) -> tuple:
        """解包11-10-11位格式 (位置/缩放)"""
        x = self.unpack_unorm(value >> 21, 11)
        y = self.unpack_unorm(value >> 11, 10) 
        z = self.unpack_unorm(value, 11)
        return x, y, z
    
    def unpack_8888(self, value: int) -> tuple:
        """解包8-8-8-8位格式 (颜色/不透明度)"""
        x = self.unpack_unorm(value >> 24, 8)
        y = self.unpack_unorm(value >> 16, 8)
        z = self.unpack_unorm(value >> 8, 8)
        w = self.unpack_unorm(value, 8)
        return x, y, z, w
    
    def unpack_rotation(self, value: int) -> tuple:
        """解包2-10-10-10位格式的四元数"""
        norm = 1.0 / (np.sqrt(2) * 0.5)
        a = (self.unpack_unorm(value >> 20, 10) - 0.5) * norm
        b = (self.unpack_unorm(value >> 10, 10) - 0.5) * norm
        c = (self.unpack_unorm(value, 10) - 0.5) * norm
        m = np.sqrt(1.0 - (a * a + b * b + c * c))
        
        # 根据最高2位确定四元数的排列
        largest_component = value >> 30
        if largest_component == 0:
            return a, b, c, m  # (x, y, z, w)
        elif largest_component == 1:
            return m, b, c, a  # (w, y, z, x)
        elif largest_component == 2:
            return b, m, c, a  # (y, w, z, x)
        else:  # largest_component == 3
            return b, c, m, a  # (y, z, w, x)
    
    def lerp(self, a: float, b: float, t: float) -> float:
        """线性插值"""
        return a * (1 - t) + b * t
    
    def clamp(self, x: float) -> int:
        """将值限制到0-255范围"""
        return max(0, min(255, int(x)))
    
    def sigmoid(self, x: float) -> float:
        """Sigmoid函数，用于不透明度计算"""
        return 1.0 / (1.0 + np.exp(-x))
    
    def _apply_supersplat_filter(self, ply_data: Dict[str, np.ndarray]) -> np.ndarray:
        """应用SuperSplat的过滤逻辑，返回有效高斯点的掩码"""
        num_vertices = len(ply_data[next(iter(ply_data.keys()))])
        valid_mask = np.ones(num_vertices, dtype=bool)
        
        # 1. 过滤掉包含NaN或无穷值的高斯点
        print("   - 检查NaN/无穷值...")
        for key, array in ply_data.items():
            invalid_mask = ~np.isfinite(array)
            if invalid_mask.any():
                print(f"     发现 {invalid_mask.sum():,} 个{key}异常值")
                valid_mask &= ~invalid_mask
        
        # 2. 过滤掉几乎完全透明的高斯点
        if 'opacity' in ply_data:
            print("   - 检查最小不透明度...")
            opacity = ply_data['opacity']
            opacity_values = 1.0 / (1.0 + np.exp(-opacity))
            min_opacity = 1.0 / 255.0
            
            too_transparent = opacity_values < min_opacity
            if too_transparent.any():
                print(f"     发现 {too_transparent.sum():,} 个过度透明的高斯点")
                valid_mask &= ~too_transparent
        
        # 3. 过滤掉异常大的缩放值
        scale_keys = ['scale_0', 'scale_1', 'scale_2']
        if all(key in ply_data for key in scale_keys):
            print("   - 检查异常缩放...")
            for scale_key in scale_keys:
                scale_array = ply_data[scale_key]
                too_large_scale = scale_array > 10  # exp(10) ≈ 22026，非常大
                if too_large_scale.any():
                    print(f"     发现 {too_large_scale.sum():,} 个{scale_key}过大的高斯点")
                    valid_mask &= ~too_large_scale
        
        return valid_mask
    
    def _convert_compressed_to_splat_data(self, compressed_data: Dict) -> Dict[str, np.ndarray]:
        """将压缩PLY数据转换为标准的SPLAT数据格式"""
        print("🔄 解压缩PLY数据...")
        
        chunk_data = compressed_data['chunk_data']
        vertex_data = compressed_data['vertex_data']
        sh_data = compressed_data['sh_data']
        sh_bands = compressed_data['sh_bands']
        num_vertices = compressed_data['num_vertices']
        num_chunks = compressed_data['num_chunks']
        
        print(f"📊 解压缩信息:")
        print(f"   - 顶点数: {num_vertices:,}")
        print(f"   - 块数: {num_chunks:,}")
        print(f"   - SH bands: {sh_bands}")
        
        # 准备输出数组
        result = {}
        
        # 位置 (x, y, z)
        result['x'] = np.zeros(num_vertices, dtype=np.float32)
        result['y'] = np.zeros(num_vertices, dtype=np.float32) 
        result['z'] = np.zeros(num_vertices, dtype=np.float32)
        
        # 旋转四元数 (rot_0, rot_1, rot_2, rot_3)
        result['rot_0'] = np.zeros(num_vertices, dtype=np.float32)
        result['rot_1'] = np.zeros(num_vertices, dtype=np.float32)
        result['rot_2'] = np.zeros(num_vertices, dtype=np.float32)
        result['rot_3'] = np.zeros(num_vertices, dtype=np.float32)
        
        # 缩放 (scale_0, scale_1, scale_2)
        result['scale_0'] = np.zeros(num_vertices, dtype=np.float32)
        result['scale_1'] = np.zeros(num_vertices, dtype=np.float32)
        result['scale_2'] = np.zeros(num_vertices, dtype=np.float32)
        
        # DC颜色 (f_dc_0, f_dc_1, f_dc_2)
        result['f_dc_0'] = np.zeros(num_vertices, dtype=np.float32)
        result['f_dc_1'] = np.zeros(num_vertices, dtype=np.float32)
        result['f_dc_2'] = np.zeros(num_vertices, dtype=np.float32)
        
        # 不透明度
        result['opacity'] = np.zeros(num_vertices, dtype=np.float32)
        
        # SH系数 (如果存在)
        if sh_bands > 0:
            sh_coeffs = [3, 8, 15][sh_bands - 1]
            for i in range(sh_coeffs):
                for c in range(3):
                    result[f'f_rest_{i * 3 + c}'] = np.zeros(num_vertices, dtype=np.float32)
        
        # 逐个解压缩高斯点
        for i in range(num_vertices):
            chunk_idx = i // 256  # 每256个高斯点一个chunk
            
            # 1. 解压缩位置 (packed_position)
            pos_packed = vertex_data[i, 0]
            px, py, pz = self.unpack_111011(pos_packed)
            
            # 线性插值到实际坐标范围
            result['x'][i] = self.lerp(chunk_data[chunk_idx, 0], chunk_data[chunk_idx, 3], px)
            result['y'][i] = self.lerp(chunk_data[chunk_idx, 1], chunk_data[chunk_idx, 4], py)
            result['z'][i] = self.lerp(chunk_data[chunk_idx, 2], chunk_data[chunk_idx, 5], pz)
            
            # 2. 解压缩旋转 (packed_rotation)
            rot_packed = vertex_data[i, 1]
            qx, qy, qz, qw = self.unpack_rotation(rot_packed)
            result['rot_0'][i] = qw  # w分量
            result['rot_1'][i] = qx  # x分量
            result['rot_2'][i] = qy  # y分量
            result['rot_3'][i] = qz  # z分量
            
            # 3. 解压缩缩放 (packed_scale)
            scale_packed = vertex_data[i, 2]
            sx, sy, sz = self.unpack_111011(scale_packed)
            
            result['scale_0'][i] = self.lerp(chunk_data[chunk_idx, 6], chunk_data[chunk_idx, 9], sx)
            result['scale_1'][i] = self.lerp(chunk_data[chunk_idx, 7], chunk_data[chunk_idx, 10], sy)
            result['scale_2'][i] = self.lerp(chunk_data[chunk_idx, 8], chunk_data[chunk_idx, 11], sz)
            
            # 4. 解压缩颜色和不透明度 (packed_color)
            color_packed = vertex_data[i, 3]
            cr, cg, cb, opacity = self.unpack_8888(color_packed)
            
            # 如果chunk有颜色范围信息 (chunk_size > 12)
            if chunk_data.shape[1] > 12:
                cr = self.lerp(chunk_data[chunk_idx, 12], chunk_data[chunk_idx, 15], cr)
                cg = self.lerp(chunk_data[chunk_idx, 13], chunk_data[chunk_idx, 16], cg)
                cb = self.lerp(chunk_data[chunk_idx, 14], chunk_data[chunk_idx, 17], cb)
            
            # 转换颜色到SH DC系数
            result['f_dc_0'][i] = (cr - 0.5) / self.SH_C0
            result['f_dc_1'][i] = (cg - 0.5) / self.SH_C0
            result['f_dc_2'][i] = (cb - 0.5) / self.SH_C0
            # 将[0,1]的不透明度转换为logit空间（sigmoid的逆变换）
            if opacity <= 0:
                result['opacity'][i] = -10.0  # 接近0的值
            elif opacity >= 1:
                result['opacity'][i] = 10.0   # 接近1的值
            else:
                result['opacity'][i] = np.log(opacity / (1.0 - opacity))
            
            # 5. SH系数 (如果存在)
            if sh_bands > 0 and sh_data is not None:
                sh_coeffs = [3, 8, 15][sh_bands - 1]
                for j in range(sh_coeffs):
                    for c in range(3):
                        result[f'f_rest_{j * 3 + c}'][i] = sh_data[i, c, j]
            
            if i % 100000 == 0:
                print(f"   已解压缩: {i:,}/{num_vertices:,} 顶点 ({100.0 * i / num_vertices:.1f}%)")
        
        print("✅ 压缩PLY数据解压缩完成")
        return result
    
    def export_splat(self, ply_data: Dict[str, np.ndarray], output_path: str, enable_filter: bool = True):
        """导出SPLAT文件"""
        print(f"💾 导出SPLAT格式到: {output_path}")
        
        # 检查是否为压缩数据
        if 'compressed_data' in ply_data:
            print("🗜️ 检测到压缩PLY数据，先解压缩...")
            ply_data = self._convert_compressed_to_splat_data(ply_data['compressed_data'])
        
        # 获取顶点数量
        first_key = next(iter(ply_data.keys()))
        num_vertices = len(ply_data[first_key])
        print(f"📊 原始数据包含 {num_vertices:,} 个高斯点")
        
        if enable_filter:
            # SuperSplat过滤逻辑
            print("🔍 应用SuperSplat过滤逻辑...")
            valid_mask = self._apply_supersplat_filter(ply_data)
            
            num_valid = valid_mask.sum()
            num_filtered = num_vertices - num_valid
            print(f"   - 过滤掉 {num_filtered:,} 个无效高斯点")
            print(f"   - 保留 {num_valid:,} 个有效高斯点")
            
            if num_valid == 0:
                raise ValueError("所有高斯点都被过滤掉了！")
            
            num_vertices = num_valid
        else:
            print(f"📊 导出 {num_vertices:,} 个高斯点（无过滤）")
            valid_mask = np.ones(num_vertices, dtype=bool)
        
        # 每个高斯点32字节：position(12) + scale(12) + color(4) + rotation(4)
        result = bytearray(num_vertices * 32)
        
        # 获取所需的数据数组
        original_size = len(ply_data[first_key])
        
        x = ply_data.get('x', np.zeros(original_size))[valid_mask]
        y = ply_data.get('y', np.zeros(original_size))[valid_mask]
        z = ply_data.get('z', np.zeros(original_size))[valid_mask]
        
        scale_0 = ply_data.get('scale_0', np.zeros(original_size))[valid_mask]
        scale_1 = ply_data.get('scale_1', np.zeros(original_size))[valid_mask]
        scale_2 = ply_data.get('scale_2', np.zeros(original_size))[valid_mask]
        
        f_dc_0 = ply_data.get('f_dc_0', np.zeros(original_size))[valid_mask]
        f_dc_1 = ply_data.get('f_dc_1', np.zeros(original_size))[valid_mask]
        f_dc_2 = ply_data.get('f_dc_2', np.zeros(original_size))[valid_mask]
        
        opacity = ply_data.get('opacity', np.zeros(original_size))[valid_mask]
        
        rot_0 = ply_data.get('rot_0', np.ones(original_size))[valid_mask]  # w
        rot_1 = ply_data.get('rot_1', np.zeros(original_size))[valid_mask]  # x
        rot_2 = ply_data.get('rot_2', np.zeros(original_size))[valid_mask]  # y
        rot_3 = ply_data.get('rot_3', np.zeros(original_size))[valid_mask]  # z
        
        # 四元数归一化
        print("🔄 归一化四元数...")
        quaternions = np.stack([rot_0, rot_1, rot_2, rot_3], axis=1)
        norms = np.linalg.norm(quaternions, axis=1, keepdims=True)
        
        # 避免除零，将零向量设为单位四元数
        zero_norm_mask = norms[:, 0] < 1e-8
        norms[zero_norm_mask] = 1.0
        quaternions[zero_norm_mask] = [1.0, 0.0, 0.0, 0.0]
        
        # 归一化
        quaternions = quaternions / norms
        rot_0, rot_1, rot_2, rot_3 = quaternions[:, 0], quaternions[:, 1], quaternions[:, 2], quaternions[:, 3]
        
        print(f"✅ 四元数归一化完成，处理了 {zero_norm_mask.sum()} 个零向量")
        
        print("🔄 处理高斯点数据...")
        
        for i in range(num_vertices):
            off = i * 32
            
            # 位置 (float32)
            struct.pack_into('<f', result, off + 0, x[i])
            struct.pack_into('<f', result, off + 4, y[i])
            struct.pack_into('<f', result, off + 8, z[i])
            
            # 缩放 (float32)
            struct.pack_into('<f', result, off + 12, np.exp(scale_0[i]))
            struct.pack_into('<f', result, off + 16, np.exp(scale_1[i]))
            struct.pack_into('<f', result, off + 20, np.exp(scale_2[i]))
            
            # 颜色 (uint8)
            result[off + 24] = self.clamp((0.5 + self.SH_C0 * f_dc_0[i]) * 255)
            result[off + 25] = self.clamp((0.5 + self.SH_C0 * f_dc_1[i]) * 255)
            result[off + 26] = self.clamp((0.5 + self.SH_C0 * f_dc_2[i]) * 255)
            
            # 不透明度 (uint8)
            result[off + 27] = self.clamp(self.sigmoid(opacity[i]) * 255)
            
            # 四元数 (uint8)
            result[off + 28] = self.clamp(rot_0[i] * 128 + 128)
            result[off + 29] = self.clamp(rot_1[i] * 128 + 128)
            result[off + 30] = self.clamp(rot_2[i] * 128 + 128)
            result[off + 31] = self.clamp(rot_3[i] * 128 + 128)
            
            if (i + 1) % 100000 == 0:
                print(f"   进度: {i + 1:,}/{num_vertices:,} ({100.0 * (i + 1) / num_vertices:.1f}%)")
        
        # 写入文件
        with open(output_path, 'wb') as f:
            f.write(result)
        
        print(f"✅ SPLAT文件导出完成: {len(result):,} 字节")