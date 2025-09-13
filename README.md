# PLY2SPLAT-GSPLAT

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

一个高效准确的PLY到SPLAT格式转换工具，专为Gaussian Splatting（GSplat）技术设计。

## 📖 项目简介

本工具基于PlayCanvas PLY解析器和SuperSplat导出器的精确实现，提供了两种转换模式：
- **带过滤版本**: 自动过滤无效、透明度过低或异常的高斯点
- **无过滤版本**: 完整保留所有高斯点数据

## ✨ 主要特性

- 🎯 **高精度转换**: 严格按照PlayCanvas和SuperSplat的官方实现
- 🚀 **流式处理**: 支持大型PLY文件的内存高效处理
- 🔧 **双模式支持**: 提供过滤和无过滤两种转换模式
- 📊 **详细日志**: 完整的转换过程信息和统计数据
- ⚡ **性能优化**: 64KB分块读取，适合大文件处理
- 🔬 **零依赖**: 仅依赖numpy，无需额外的PLY处理库
- 📦 **轻量级**: 自实现PLY解析器，项目体积小

## 📦 安装

### 前置要求
- Python 3.8+
- NumPy

**注意**: 项目使用自实现的PLY解析器，无需额外的PLY处理库

### 快速安装

```bash
# 克隆仓库
git clone https://github.com/mmjinglin163/ply2splat-gsplat.git
cd ply2splat-gsplat

# 安装依赖（仅需numpy）
pip install -r requirements.txt
```

## 🚀 使用方法

### 基本转换

```bash
# 带过滤的转换（推荐，自动过滤无效高斯点）
python convert.py input.ply output.splat

# 无过滤的转换（保留所有数据）
python convert.py input.ply output.splat --no-filter

# 查看帮助信息
python convert.py --help
```

### 作为Python模块使用

```python
# 导入转换函数
from convert import convert_ply_to_splat

# 带过滤转换
convert_ply_to_splat("input.ply", "output.splat")

# 无过滤转换
convert_ply_to_splat("input.ply", "output.splat", enable_filter=False)
```


## 📋 支持的格式

### 输入格式
- **标准PLY文件**: 浮点型PLY格式，包含高斯点数据
  - **必需属性**: x, y, z（位置）
  - **可选属性**: scale_0/1/2（缩放）, f_dc_0/1/2（颜色）, opacity（不透明度）, rot_0/1/2/3（四元数旋转）
- **压缩PLY文件**: PlayCanvas压缩格式，支持SH系数
  - **chunk元素**: 包含边界信息的压缩块
  - **vertex元素**: 打包的位置、旋转、缩放、颜色数据
  - **sh元素**: 可选的球谐函数系数（支持1-3 bands）

### 输出格式
- **SPLAT文件**: 二进制格式，每个高斯点32字节
- **数据结构**: 位置(12字节) + 缩放(12字节) + 颜色(4字节) + 旋转(4字节)


## 🤝 贡献

欢迎提交Issue和Pull Request！请确保：
1. 代码符合项目风格
2. 添加适当的测试
3. 更新相关文档

## 📄 许可证

本项目采用 [MIT License](LICENSE) 开源协议。

## 🙏 致谢

- [PlayCanvas](https://playcanvas.com/) - PLY解析器实现参考
- [SuperSplat](https://playcanvas.com/supersplat) - SPLAT导出器实现参考
- [Gaussian Splatting](https://repo-sam.inria.fr/fungraph/3d-gaussian-splatting/) - 核心技术
