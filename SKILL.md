---
name: lijin-ocr-method
description: PDF扫描件OCR识别并导出为Word文档。使用MinerU API进行高精度OCR识别，支持批量处理。自动检测API Token有效期并提醒。适用于需要将扫描版PDF转换为可编辑Word文档的场景，支持中英文识别、支持数学公式和表格识别。单文件需小于200MB，页数需少于600页。当用户发送PDF文件、或用户说"读取这个PDF"、"帮我读一下这个PDF"、"把这个PDF转成Word"、"OCR识别这个PDF"等时，自动启用此技能。支持通过飞书发送的PDF文件(file_key)、本地文件路径、或文件夹路径。
---

# 李进OCR大法

基于MinerU API的PDF扫描件OCR识别技能，可将扫描版PDF高精度转换为可编辑的Word文档。

## 功能特性

- 📄 **单文件处理**：直接处理单个PDF文件
- 📁 **批量处理**：自动扫描文件夹内所有PDF并批量处理
- 🔐 **Token有效期检测**：自动检查并显示API Token剩余有效期
- 🌐 **多语言支持**：自动识别中英文
- 📊 **公式识别**：支持数学公式OCR
- 📋 **表格识别**：保留表格结构
- 💾 **自动保存**：结果保存到 ~/Documents/OCR_Output/

## 文件限制

- 单个PDF文件大小小于 200MB
- 单个PDF页数少于 600页

## Token有效期

脚本会自动解析JWT Token，显示剩余有效期：
- 正常运行时显示剩余天数和过期日期
- Token过期时自动提醒用户更新

Token更新地址：https://mineru.net/apiManage/token

## 主动识别触发

本技能会自动在以下场景触发：

### 触发条件
- 用户**发送PDF文件**（通过飞书、文件上传等方式）
- 用户说"**读取这个PDF**"、"**帮我读一下这个PDF**"
- 用户说"**把这个PDF转成Word**"、"**OCR识别这个PDF**"
- 用户提供PDF的**本地文件路径**
- 用户提供包含PDF的**文件夹路径**

### 飞书PDF文件处理
当用户通过飞书发送PDF文件时（附带file_key）：
1. 先尝试通过飞书API下载文件到本地
2. 然后调用本技能进行OCR处理
3. 如果下载失败，提示用户提供其他方式（如云盘链接、本地路径）

## 使用方法

### 单文件模式

用户提供PDF文件的完整路径：

```
/Users/zhoudafu/Desktop/电子书/荣格心理学入门.pdf
```

### 批量模式

用户提供包含多个PDF的文件夹路径：

```
/Users/zhoudafu/Desktop/电子书/
```

## 执行流程

1. **Token检查**：解析JWT并显示剩余有效期
2. **预检阶段**：检查文件大小、页数是否符合要求
3. **申请上传链接**：调用MinerU API获取OSS上传链接
4. **上传PDF**：将PDF文件上传到云存储
5. **OCR识别**：MinerU服务器进行OCR处理（显示进度）
6. **下载结果**：获取识别后的docx文件
7. **交付文件**：保存到用户文档目录

## API Token配置

技能内置API Token，有效期至2026-05-29（约84天）。

如Token过期，请：
1. 前往 https://mineru.net/apiManage/token 申请新Token
2. 更新 `scripts/ocr.py` 中的 `API_TOKEN` 变量

## 脚本使用

```bash
# 单文件
python {baseDir}/scripts/ocr.py /path/to/file.pdf

# 批量处理
python {baseDir}/scripts/ocr.py /path/to/folder/
```

## 输出位置

所有生成的docx文件保存在：
```
~/Documents/OCR_Output/
```

## 注意事项

- OCR处理时间较长（300页约需10-15分钟），请耐心等待
- 处理过程会实时显示进度（每10秒更新）
- 如遇到API额度不足或Token过期，需要更新Token
- 日志文件保存在 `~/.openclaw/workspace/lijin_ocr.log`
