# 示例代码

本目录包含了PLY2SPLAT-GSPLAT工具的各种使用示例。

## 📋 示例列表

### 1. 基本转换示例 (`basic_conversion.py`)

演示最基本的PLY到SPLAT格式转换功能。

```bash
cd examples
python basic_conversion.py
```

**功能:**
- 单文件转换
- 转换结果统计
- 错误处理演示

### 2. 批量转换示例 (`batch_conversion.py`)

演示如何批量处理多个PLY文件。

```bash
cd examples
python batch_conversion.py [输入目录] [输出目录]
```

**功能:**
- 批量文件处理
- 进度显示
- 成功/失败统计
- 错误日志记录

## 🚀 运行示例

### 准备工作

1. **安装依赖**:
   ```bash
   cd ..
   pip install -r requirements.txt
   ```

2. **准备测试文件**:
   - 将PLY文件放在项目根目录
   - 或创建`input_ply_files`目录并放入PLY文件

### 运行步骤

1. **基本转换**:
   ```bash
   cd examples
   python basic_conversion.py
   ```

2. **批量转换**:
   ```bash
   cd examples
   
   # 使用默认目录
   python batch_conversion.py
   
   # 指定自定义目录
   python batch_conversion.py /path/to/ply/files /path/to/output
   ```

## 📝 自定义示例

您可以基于这些示例创建自己的转换脚本：

```python
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ply_to_splat_converter import convert_ply_to_splat

# 您的自定义代码
convert_ply_to_splat("input.ply", "output.splat")
```

## ⚠️ 注意事项

1. **文件路径**: 确保PLY文件存在且可访问
2. **输出目录**: 输出目录会自动创建
3. **文件大小**: 大文件转换可能需要较长时间
4. **内存使用**: 超大文件可能需要足够的可用内存

## 🤝 贡献示例

欢迎提交新的示例代码！请确保：
- 代码有详细注释
- 包含错误处理
- 添加使用说明
- 遵循项目代码风格