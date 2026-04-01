# Markdown 转 HTML 工具使用说明

## 功能特点

- ✅ 支持标准 Markdown 语法
- ✅ 支持代码块高亮显示
- ✅ 支持表格渲染
- ✅ 支持数学公式（LaTeX）渲染（MathJax）
- ✅ 支持目录自动生成
- ✅ 响应式设计，适配移动端
- ✅ 优美的 GitHub 风格样式
- ✅ 支持打印优化

## 使用方法

### 1. 基本用法

```bash
# 转换文件，自动生成同名 HTML
python md_to_html.py 文档.md

# 指定输出文件名
python md_to_html.py 文档.md 输出.html
```

### 2. 示例

```bash
# 转换技术文档
python md_to_html.py 算法设计文档.md

# 转换并指定输出路径
python md_to_html.py ../docs/spec.md ./output/spec.html
```

## 支持的 Markdown 语法

### 基本文本
```markdown
# 一级标题
## 二级标题
### 三级标题

**粗体文本** 和 *斜体文本*

> 这是一个引用块
```

### 代码
````markdown
行内代码：`print("hello")`

代码块：
```python
def hello():
    print("Hello World")
```
````

### 表格
```markdown
| 列1 | 列2 | 列3 |
|-----|-----|-----|
| 内容1 | 内容2 | 内容3 |
```

### 数学公式
```markdown
行内公式：$E = mc^2$

独立公式：
$$
\int_{-\infty}^{\infty} e^{-x^2} dx = \sqrt{\pi}
$$
```

### 列表
```markdown
- 无序列表项1
- 无序列表项2

1. 有序列表项1
2. 有序列表项2
```

## 依赖安装

```bash
pip install markdown
```

## 输出文件特点

生成的 HTML 文件包含：
- 完整的 HTML5 结构
- 响应式 CSS 样式
- MathJax 数学公式渲染支持
- 移动端适配
- 打印友好的样式

## 故障排除

### 1. 中文乱码问题
确保：
- Markdown 文件使用 UTF-8 编码保存
- 命令行环境支持 UTF-8

### 2. 数学公式不显示
- 检查网络连接（需要访问 CDN）
- 确认公式语法正确（$...$ 或 $$...$$）

### 3. 代码高亮异常
- 确保安装了 `markdown` 库
- 检查代码块语言标识是否正确

## 许可证

MIT License