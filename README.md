# 🎀 柳小雨体重记录 💕

可爱的粉色系体重记录 Web 应用，带 AI 健康分析功能

## 🚀 快速开始

### 1. 激活 Anaconda 虚拟环境

```bash
conda activate recommendation
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 运行应用

```bash
python app.py
```

### 4. 打开浏览器

访问 http://127.0.0.1:5000

## 📁 项目结构

```
新建文件夹/
├── app.py              # Flask 后端应用
├── weight.xlsx         # 体重数据文件
├── requirements.txt    # Python 依赖
├── templates/
│   └── index.html      # 前端页面
├── static/
│   ├── HelloKitty.png  # HelloKitty Logo
│   └── 结点.png         # 折线图数据点图标
└── README.md           # 说明文档
```

## ✨ 功能特点

- 📊 **可爱折线图**: 使用 ECharts 实现，粉色主题，结点.png 作为数据点
- ➕ **添加记录**: 支持添加新的体重数据
- ✏️ **修改记录**: 可以修改已有日期的体重
- 🗑️ **删除记录**: 删除指定日期的记录
- 🔮 **AI 分析**: 点击"分析"按钮，AI 会分析近 5 天体重变化并给出健康建议

## 🎨 UI 特色

- 粉色调可爱画风
- 圆润可爱字体
- 平滑动画过渡效果
- 精致的悬停交互效果
- 优雅的淡入动画

## 🔑 API 配置

- 模型：qwen3.5-plus
- Base URL: https://dashscope.aliyuncs.com/api/v2/apps/protocols/compatible-mode/v1

---
Made with 💖 for 柳小雨
