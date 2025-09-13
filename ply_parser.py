#!/usr/bin/env python3
"""
PLY文件解析器模块

@description 基于PlayCanvas PLY.js的精确实现，支持流式读取大文件
@author PLY2SPLAT-GSPLAT Team
@version 1.0.0
"""

import numpy as np
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass


@dataclass
class PLYProperty:
    """PLY属性定义"""
    name: str
    type: str
    storage: Optional[np.ndarray] = None
    byte_size: int = 0


@dataclass
class PLYElement:
    """PLY元素定义"""
    name: str
    count: int
    properties: List[PLYProperty]


class StreamBuffer:
    """流式缓冲区，用于高效读取大文件"""
    
    def __init__(self, file_path: str):
        self.file = open(file_path, 'rb')
        self.data = bytearray()
        self.head = 0
        self.chunk_size = 64 * 1024  # 64KB chunks
        
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.file.close()
    
    def read_chunk(self) -> bool:
        """读取下一个数据块"""
        chunk = self.file.read(self.chunk_size)
        if not chunk:
            return False
        self.data.extend(chunk)
        return True
    
    @property
    def remaining(self) -> int:
        """剩余可用字节数"""
        return len(self.data) - self.head
    
    def ensure_available(self, needed: int) -> bool:
        """确保有足够的数据可用"""
        while self.remaining < needed:
            if not self.read_chunk():
                return False
        return True
    
    def read_bytes(self, length: int) -> bytes:
        """读取指定长度的字节"""
        if not self.ensure_available(length):
            raise EOFError(f"无法读取 {length} 字节，只有 {self.remaining} 字节可用")
        
        result = self.data[self.head:self.head + length]
        self.head += length
        return bytes(result)
    
    def peek_bytes(self, length: int) -> bytes:
        """预览指定长度的字节，不移动指针"""
        if not self.ensure_available(length):
            raise EOFError(f"无法预览 {length} 字节")
        return bytes(self.data[self.head:self.head + length])


class PlayCanvasPLYParser:
    """完全基于PlayCanvas ply.js的PLY解析器"""
    
    # 数据类型映射
    DATA_TYPE_MAP = {
        'char': (np.int8, 1),
        'uchar': (np.uint8, 1), 
        'short': (np.int16, 2),
        'ushort': (np.uint16, 2),
        'int': (np.int32, 4),
        'uint': (np.uint32, 4),
        'float': (np.float32, 4),
        'double': (np.float64, 8)
    }
    
    def __init__(self):
        self.magic_bytes = b'ply\n'
        self.end_header_bytes = b'\nend_header\n'
    
    def parse_header(self, stream_buf: StreamBuffer) -> Tuple[List[PLYElement], str, List[str]]:
        """解析PLY头部"""
        print("🔍 解析PLY头部...")
        
        # 检查魔数
        magic = stream_buf.read_bytes(4)
        if magic != self.magic_bytes:
            raise ValueError(f"不是有效的PLY文件，魔数: {magic}")
        
        # 逐行读取头部
        header_lines = []
        while True:
            line_bytes = bytearray()
            while True:
                char = stream_buf.read_bytes(1)
                line_bytes.extend(char)
                if char == b'\n':
                    break
            
            line = line_bytes.decode('ascii').strip()
            header_lines.append(line)
            
            if line == 'end_header':
                break
        
        # 解析头部内容
        elements = []
        format_type = None
        comments = []
        current_element = None
        
        for line in header_lines:
            words = line.split()
            if not words:
                continue
                
            if words[0] == 'format':
                format_type = words[1]
            elif words[0] == 'comment':
                comments.append(' '.join(words[1:]))
            elif words[0] == 'element':
                element_name = words[1]
                element_count = int(words[2])
                current_element = PLYElement(element_name, element_count, [])
                elements.append(current_element)
            elif words[0] == 'property':
                if current_element is None:
                    raise ValueError("属性定义在元素定义之前")
                
                prop_type = words[1]
                prop_name = words[2]
                
                if prop_type in self.DATA_TYPE_MAP:
                    dtype, byte_size = self.DATA_TYPE_MAP[prop_type]
                    storage = np.zeros(current_element.count, dtype=dtype)
                    prop = PLYProperty(prop_name, prop_type, storage, byte_size)
                    current_element.properties.append(prop)
                else:
                    raise ValueError(f"不支持的属性类型: {prop_type}")
        
        print(f"📋 PLY头部解析完成:")
        print(f"   - 格式: {format_type}")
        print(f"   - 元素数量: {len(elements)}")
        for elem in elements:
            print(f"   - {elem.name}: {elem.count:,} 个, {len(elem.properties)} 属性")
        
        return elements, format_type, comments
    
    def read_float_ply(self, stream_buf: StreamBuffer, elements: List[PLYElement]) -> Dict[str, np.ndarray]:
        """读取浮点PLY数据"""
        print("🔢 读取浮点PLY数据...")
        
        element = elements[0]
        properties = element.properties
        num_properties = len(properties)
        input_size = sum(prop.byte_size for prop in properties)
        
        print(f"📊 浮点PLY信息:")
        print(f"   - 顶点数量: {element.count:,}")
        print(f"   - 属性数量: {num_properties}")
        print(f"   - 每顶点字节: {input_size}")
        
        vertex_idx = 0
        
        while vertex_idx < element.count:
            if not stream_buf.ensure_available(input_size):
                print(f"⚠️ 数据不完整，在第 {vertex_idx} 个顶点处结束")
                break
            
            to_read = min(element.count - vertex_idx, 
                         stream_buf.remaining // input_size)
            
            if to_read == 0:
                break
            
            data_bytes = stream_buf.read_bytes(to_read * input_size)
            float_data = np.frombuffer(data_bytes, dtype=np.float32)
            float_data = float_data.reshape(to_read, num_properties)
            
            for j, prop in enumerate(properties):
                prop.storage[vertex_idx:vertex_idx + to_read] = float_data[:, j]
            
            vertex_idx += to_read
            
            if vertex_idx % 100000 == 0:
                print(f"   已读取: {vertex_idx:,}/{element.count:,} 顶点 ({100.0 * vertex_idx / element.count:.1f}%)")
        
        print(f"✅ 成功读取 {vertex_idx:,} 个顶点")
        
        # 构建结果字典
        result = {}
        for prop in properties:
            result[prop.name] = prop.storage[:vertex_idx].copy()
        
        return result
    
    def is_compressed_ply(self, elements: List[PLYElement]) -> bool:
        """检测是否为压缩PLY格式"""
        chunk_properties = [
            'min_x', 'min_y', 'min_z', 'max_x', 'max_y', 'max_z',
            'min_scale_x', 'min_scale_y', 'min_scale_z',
            'max_scale_x', 'max_scale_y', 'max_scale_z',
            'min_r', 'min_g', 'min_b', 'max_r', 'max_g', 'max_b'
        ]
        
        vertex_properties = [
            'packed_position', 'packed_rotation', 'packed_scale', 'packed_color'
        ]
        
        # SH属性 (f_rest_0 到 f_rest_44)
        sh_properties = [f'f_rest_{i}' for i in range(45)]
        
        def has_base_elements():
            """检查基础chunk和vertex元素"""
            if len(elements) < 2:
                return False
                
            # 检查chunk元素
            chunk_elem = elements[0]
            if (chunk_elem.name != 'chunk' or 
                len(chunk_elem.properties) != len(chunk_properties)):
                return False
                
            for i, prop in enumerate(chunk_elem.properties):
                if (prop.name != chunk_properties[i] or 
                    prop.type != 'float'):
                    return False
            
            # 检查vertex元素
            vertex_elem = elements[1]
            if (vertex_elem.name != 'vertex' or 
                len(vertex_elem.properties) != len(vertex_properties)):
                return False
                
            for i, prop in enumerate(vertex_elem.properties):
                if (prop.name != vertex_properties[i] or 
                    prop.type != 'uint'):
                    return False
            
            return True
        
        def has_sh_elements():
            """检查SH元素"""
            if len(elements) < 3:
                return False
                
            sh_elem = elements[2]
            if (sh_elem.name != 'sh' or 
                len(sh_elem.properties) not in [9, 24, 45]):
                return False
                
            for i, prop in enumerate(sh_elem.properties):
                if (prop.name != sh_properties[i] or 
                    prop.type != 'uchar'):
                    return False
            
            return True
        
        # 压缩PLY可以有2个元素(无SH)或3个元素(有SH)
        if len(elements) == 2:
            return has_base_elements()
        elif len(elements) == 3:
            return has_base_elements() and has_sh_elements()
        else:
            return False
    
    def is_float_ply(self, elements: List[PLYElement]) -> bool:
        """检测是否为浮点PLY格式"""
        return (len(elements) == 1 and 
                elements[0].name == 'vertex' and
                all(prop.type == 'float' for prop in elements[0].properties))
    
    def read_compressed_ply(self, stream_buf: StreamBuffer, elements: List[PLYElement]) -> Dict[str, np.ndarray]:
        """读取压缩PLY数据"""
        print("🗜️ 读取压缩PLY数据...")
        
        # 获取基本信息
        num_chunks = elements[0].count
        num_chunk_properties = len(elements[0].properties)
        num_vertices = elements[1].count
        has_sh_data = len(elements) == 3
        
        print(f"📊 压缩PLY信息:")
        print(f"   - Chunk数量: {num_chunks:,}")
        print(f"   - Chunk属性: {num_chunk_properties}")
        print(f"   - 顶点数量: {num_vertices:,}")
        print(f"   - 包含SH数据: {has_sh_data}")
        
        # 计算存储大小（与PlayCanvas GSplatCompressed相同的计算）
        def eval_storage_size(count):
            width = int(np.ceil(np.sqrt(count)))
            height = int(np.ceil(count / width))
            return width * height
        
        storage_size = eval_storage_size(num_vertices)
        print(f"   - 存储大小: {storage_size}")
        
        # 读取chunk数据 (float32)
        chunk_data_bytes = num_chunks * num_chunk_properties * 4
        print(f"📦 读取chunk数据: {chunk_data_bytes} 字节")
        
        if not stream_buf.ensure_available(chunk_data_bytes):
            raise ValueError(f"文件数据不足，需要{chunk_data_bytes}字节的chunk数据")
        
        chunk_bytes = stream_buf.read_bytes(chunk_data_bytes)
        chunk_data = np.frombuffer(chunk_bytes, dtype=np.float32)
        chunk_data = chunk_data.reshape(num_chunks, num_chunk_properties)
        
        # 读取顶点数据 (packed uint32, 每个顶点4个uint32)
        vertex_data_bytes = num_vertices * 4 * 4  # 4个uint32 * 4字节
        print(f"📦 读取顶点数据: {vertex_data_bytes} 字节")
        
        if not stream_buf.ensure_available(vertex_data_bytes):
            raise ValueError(f"文件数据不足，需要{vertex_data_bytes}字节的顶点数据")
        
        vertex_bytes = stream_buf.read_bytes(vertex_data_bytes)
        vertex_data = np.frombuffer(vertex_bytes, dtype=np.uint32)
        vertex_data = vertex_data.reshape(num_vertices, 4)
        
        # 读取SH数据 (如果存在)
        sh_data = None
        sh_bands = 0
        if has_sh_data:
            sh_coeffs = len(elements[2].properties) // 3  # 每个颜色通道的系数数量
            sh_bands = {3: 1, 8: 2, 15: 3}[sh_coeffs]
            
            print(f"📦 读取SH数据: {sh_coeffs} 系数/通道, {sh_bands} bands")
            
            # SH数据以1024个高斯点为块读取
            chunk_size = 1024
            sh_data = np.zeros((num_vertices, 3, 15), dtype=np.float32)  # 3通道, 最多15个系数
            
            for i in range(0, num_vertices, chunk_size):
                to_read = min(chunk_size, num_vertices - i)
                sh_bytes_needed = to_read * sh_coeffs * 3  # 3个颜色通道
                
                if not stream_buf.ensure_available(sh_bytes_needed):
                    print(f"⚠️ SH数据不完整，在第 {i} 个顶点处结束")
                    break
                
                sh_chunk_bytes = stream_buf.read_bytes(sh_bytes_needed)
                sh_chunk_data = np.frombuffer(sh_chunk_bytes, dtype=np.uint8)
                sh_chunk_data = sh_chunk_data.reshape(to_read, 3, sh_coeffs)
                
                # 转换为float32并填充到15个系数
                for j in range(to_read):
                    for c in range(3):
                        for k in range(15):
                            if k < sh_coeffs:
                                # 将uint8 [0,255] 转换为 [-4,4] 范围
                                sh_data[i + j, c, k] = (sh_chunk_data[j, c, k] * (8.0 / 255.0)) - 4.0
                            else:
                                sh_data[i + j, c, k] = 0.0
        
        # 构建结果字典
        result = {
            'compressed_data': {
                'chunk_data': chunk_data,
                'vertex_data': vertex_data,
                'sh_data': sh_data,
                'sh_bands': sh_bands,
                'num_vertices': num_vertices,
                'num_chunks': num_chunks
            }
        }
        
        print(f"✅ 压缩PLY数据读取完成")
        return result

    def load_ply(self, file_path: str) -> Tuple[Dict[str, np.ndarray], str]:
        """加载PLY文件，返回(数据字典, 格式类型)"""
        print(f"🔍 使用PlayCanvas风格解析器加载: {file_path}")
        
        with StreamBuffer(file_path) as stream_buf:
            elements, format_type, comments = self.parse_header(stream_buf)
            
            if self.is_compressed_ply(elements):
                data = self.read_compressed_ply(stream_buf, elements)
                return data, "compressed"
            elif self.is_float_ply(elements):
                data = self.read_float_ply(stream_buf, elements)
                return data, format_type
            else:
                raise ValueError("不支持的PLY格式")