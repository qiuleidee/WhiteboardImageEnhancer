# Whiteboard Image Enhancer (白板图片增强大师)

![版本](https://img.shields.io/badge/Version-V10.0-blue.svg)
![构建](https://img.shields.io/badge/Build-PyInstaller-success.svg)
![语言](https://img.shields.io/badge/Language-Python%203-yellow.svg)
![UI库](https://img.shields.io/badge/UI-PySide6-brightgreen.svg)
![核心算法](https://img.shields.io/badge/Algorithm-OpenCV-red.svg)

**白板图片增强大师** 是一款极其专业、开箱即用的图像批处理工具。专门为处理“手机拍摄的白板反光照片”、“光线昏暗的纸质文档”、“背景复杂的学习笔记”而设计。
通过底层的计算机视觉算法（OpenCV），一键完美消除阴影、平滑光照、提取纯正的黑白字迹，并附带平滑抗锯齿边缘，输出效果媲美专业工业级扫描仪。

> **By. 邱磊** 

---

## ✨ 核心亮点特性

* **🤖 动态分辨率自适应引擎 (Dynamic Resolution Scaling)**
  不再受限于传统算法中固定的内核参数。底层引擎会自动探测导入照片的分辨率（完美支持 4000px 以上高像素原图），动态缩放光照背景提取内核，彻底避免粗大文字被误当作背景吞噬！
* **💡 智能光照均一化 (Illumination Normalization)**
  无论照片中存在多严重的局部高光反光、或是角落深邃的阴影，都会被算法强行“铺平”，提取出绝对统一纯粹的白底。
* **🔍 开源权威级自适应阈值 (Adaptive Gaussian Thresholding)**
  采用与全球顶级扫描仪软件同源的自适应高斯二值化算法，紧咬局部噪点，保证提取的文字不缺漏、不死黑、不粘连。
* **✒️ 笔画智能微调与抗锯齿 (Stroke Tuning & Anti-aliasing)**
  支持细字加粗、粗字变细。提取出的二值化线条会经过柔和的高斯平滑处理，摒弃狗牙锯齿，字迹如同矢量般锐利圆润。
* **🎨 实时可视化工作台 (Interactive Preview Workspace)**
  - 支持拖拽导入、文件夹导入。
  - 所见即所得的极速实时预览。
  - 鼠标滚轮缩放、中键拖拽平移无级浏览。
  - 独家“橡皮擦”工具：所见即所擦，直接在原图抹去不需要的杂物（完美融入底层算法，不留黑边）。
* **🚀 极速批量处理与 PDF 导出**
  - 多线程高速并发渲染，UI 界面不卡顿。
  - 支持一键将处理完毕的高清图片直接合并打包为 PDF 文档，省去后续整理烦恼。

---

## 🛠️ 智能参数预设

软件内置了开箱即用的黄金预设：
1. **⚖️ 默认均衡 (白板反光适用)**：专攻教室白板反光、局部高亮、色彩偏灰等场景。
2. **📄 手机拍摄转黑白扫描件 (纸质文档专用)**：专攻纸质文档、试卷，提供极高对比度的黑白分明效果，字迹扎实有力。

**您还可以进行极客级的高级微调：**
- Gamma (拉亮暗部)
- 黑场切割 (加深文字)
- 光照估算 (背景平滑)
- 去背景颗粒 (C值)
- 笔画粗细微调
- 高反差保留锐化

---

## 🚀 如何运行

本项目已经通过 `PyInstaller` 完美打包。您可以直接在 Releases 或 `dist` 目录中找到 `白板图片增强大师.exe`，**双击即可运行，完全无需安装任何 Python 环境！**

如果您希望参与二次开发，可通过以下步骤运行源码：

### 环境依赖
```bash
# 推荐使用 Python 3.10+
pip install -r requirements.txt
```
*(主要依赖包括 `opencv-python`, `PySide6`, `numpy`, `loguru`, `Pillow`, `img2pdf`)*

### 启动项目
```bash
python main.py
```

### 打包发布
```bash
python -m PyInstaller --noconfirm --onedir --windowed --icon "assets/icon.png" --name "白板图片增强大师" main.py
```

---

## 📜 许可证 (License)
本项目为开源项目。欢迎提交 Issue 和 Pull Request，一起将这个扫描算法打磨到极致！

---
*Created with ❤️ by 邱磊*
