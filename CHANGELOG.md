# 更新日志

本文档记录了PLY2SPLAT-GSPLAT项目的所有重要变更。

项目遵循 [语义化版本控制](https://semver.org/lang/zh-CN/) 和 [Keep a Changelog](https://keepachangelog.com/zh-CN/) 格式。

## [1.0.0] - 2025-09-13

### 🎉 初始发布

这是PLY2SPLAT-GSPLAT项目的首个正式版本，提供了高效准确的PLY到SPLAT格式转换功能。

### ✨ 新增功能

#### 核心转换器
- **PLY解析器** (`ply_parser.py`) - 自实现的PlayCanvas兼容PLY解析器
  - 支持标准PLY格式和PlayCanvas压缩格式
  - 64KB分块读取优化，适合大型文件处理
  - 完整的错误处理和数据验证

- **SPLAT导出器** (`splat_exporter.py`) - SuperSplat兼容的二进制导出器
  - 32字节标准SPLAT格式输出
  - 四元数自动归一化处理
  - 内存高效的流式写入

- **统一转换接口** (`convert.py`) - 主要的用户接口
  - 双模式支持：带过滤和无过滤转换
  - 命令行工具和Python模块两种使用方式
  - 详细的转换进度和统计信息

#### 示例和文档
- **基础转换示例** (`examples/basic_conversion.py`)
  - 单文件转换演示
  - 错误处理最佳实践

- **批量转换示例** (`examples/batch_conversion.py`)
  - 目录批量处理
  - 进度显示和统计报告

### 🔧 技术特性

#### 格式支持
- **输入格式**:
  - 标准PLY文件（浮点型）
  - PlayCanvas压缩PLY格式
  - 支持SH球谐函数系数（1-3 bands）

- **输出格式**:
  - 标准SPLAT二进制格式
  - 兼容GSplat和SuperSplat

#### 性能优化
- 流式处理架构，低内存占用
- 64KB分块读取，适合大文件
- NumPy向量化操作
- 零外部依赖（除numpy外）

#### 数据完整性
- 严格的数据类型检查
- 四元数归一化保证
- 边界值验证
- 详细的错误报告

### 📦 项目结构

```
ply2splat-gsplat/
├── convert.py              # 主转换脚本
├── ply_parser.py           # PLY文件解析器
├── splat_exporter.py       # SPLAT格式导出器
├── ply_to_splat_converter.py  # 带过滤的转换器
├── requirements.txt        # 项目依赖
├── examples/              # 使用示例
│   ├── basic_conversion.py
│   ├── batch_conversion.py
│   └── README.md
└── data/                  # 测试数据
    └── garden_table.ply
```

### 🚀 使用方式

#### 命令行工具
```bash
# 基础转换（带过滤）
python convert.py input.ply output.splat

# 无过滤转换
python convert.py input.ply output.splat --no-filter
```

#### Python模块
```python
from convert import convert_ply_to_splat

# 转换文件
convert_ply_to_splat("input.ply", "output.splat")
```

### 📋 系统要求

- **Python**: 3.8+
- **依赖**: numpy >= 1.21.0
- **平台**: Windows, macOS, Linux

### 🙏 致谢

本项目基于以下优秀项目的实现参考：
- [PlayCanvas](https://playcanvas.com/) PLY解析器
- [SuperSplat](https://playcanvas.com/supersplat) SPLAT导出器
- [Gaussian Splatting](https://repo-sam.inria.fr/fungraph/3d-gaussian-splatting/) 核心技术

### 📄 许可证

本项目采用 [MIT License](LICENSE) 开源协议。

---

**注意**: 这是项目的初始稳定版本。后续版本的变更将严格遵循语义化版本控制规范。