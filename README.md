# Hand3DVisualizer — 实时手部 3D 可视化与手势交互

基于 **MediaPipe Hands** + **OpenGL** 的计算机视觉大作业，实现摄像头实时捕捉人手并在 3D 窗口中渲染骨架，同时支持手势识别与手势驱动的 3D 交互。

---

## 功能概览

| 功能 | 说明 |
|------|------|
| 手部 21 关键点检测 | 基于 MediaPipe，实时返回 21 个手部关键点归一化 3D 坐标 |
| 3D 骨架渲染 | OpenGL 窗口中用金色骨架 + 青色节点呈现手掌 |
| 食指指尖拖尾残影 | 仅食指指尖保留运动轨迹，渐隐发光彗尾效果 |
| 宽高比补偿 | 16:9 摄像头画面自动补偿，3D 手掌比例贴合真实手形 |
| 手势识别 | 规则引擎识别 6 种手势（OK、点赞、剪刀手等） |
| 手势交互 | 食指移动旋转立方体，拇指+食指捏合控制缩放 |
| 三种显示模式 | 空格键切换：仅手 / 仅立方体 / 手+立方体 |
| 实时摄像头预览 | OpenCV 窗口同步显示 FPS 和 MediaPipe 标注 |

---

## 项目结构

```text
Hand3DVisualizer/
├── main.py               # 主循环：摄像头 → 识别 → 渲染
├── hand_tracker.py       # MediaPipe 手部关键点采集
├── hand_model.py         # 骨架连接拓扑定义
├── renderer.py           # OpenGL 渲染器（手、立方体、轨迹、UI 文字）
├── gesture_recognizer.py # 基于几何规则的手势识别器
└── README.md             # 本文件
```

---

## 环境依赖与运行

### 安装

```bash
pip install opencv-python mediapipe glfw PyOpenGL PyOpenGL_accelerate
```

### 运行

```bash
cd Hand3DVisualizer
python main.py
```

启动后，OpenGL 3D 窗口和 OpenCV 摄像头窗口会同时弹出。

### 操作

| 按键 | 功能 |
|------|------|
| 移动食指 | 旋转立方体（仅在模式 1/2 下生效） |
| 食指+拇指捏合 | 控制立方体缩放 |
| 空格 | 循环切换显示模式：Hand → Cube → Hand+Cube |
| Esc | 退出 |

---

## 实现原理

### 1. 手部关键点采集（`hand_tracker.py`）

使用 Google MediaPipe Hands 模型从摄像头画面中实时检测手部 21 个关键点。

```text
摄像头 (1920×1080) → MediaPipe Hands → 21 个归一化 (x, y, z)
```

- **x, y** 归一化到 [0, 1]，原点为图像左上角
- **z** 以手腕为原点，向摄像头方向为负
- 每帧同时返回实际画面宽高，用于后续宽高比补偿
- 摄像头画面经水平翻转处理，确保操控直觉（左移食指 → 立方体左旋）

### 2. 手部骨架结构（`hand_model.py`）

21 个关键点的连接关系遵循 MediaPipe 官方拓扑，分为 5 条手指链 + 3 条掌纹连线：

```text
拇指：0→1→2→3→4
食指：0→5→6→7→8
中指：0→9→10→11→12
无名指：0→13→14→15→16
小指：0→17→18→19→20
掌纹：(5,9) (9,13) (13,17)
```

### 3. 3D 渲染（`renderer.py`）

#### 坐标变换

MediaPipe 归一化坐标转换为 OpenGL 世界坐标：

```text
px = (x - 0.5) × scale × aspect  − 1.5    # X：中心化 + 宽高比补偿
py = −(y − 0.5) × scale                    # Y：中心化 + Y轴翻转
pz = −z × depth_scale → clamp(−0.8, 0.8)  # Z：深度映射 + 限幅
```

**宽高比补偿**：摄像头为 16:9 宽屏，MediaPipe 将 x、y 各自归一化到 [0,1] 后，手掌实际宽度被压进更小的 x 区间。对 x 乘以宽高比（≈1.78）可恢复正确比例，避免 3D 渲染的手掌「窄小」。

#### 渲染管线

```text
gluLookAt(0,0,5, 0,0,0, 0,1,0)   # 摄像机在 Z=5，看向原点
gluPerspective(45°, 4:3, 0.1~100) # 透视投影
```

每帧依次绘制：灰色网格背景 → 青色顶点（21个） → 金色骨架连线 → 红色腕点 → 食指拖尾残影

#### 食指拖尾残影

仅追踪食指指尖（MediaPipe 第 8 号点），保留最近 50 帧位置（约 1.5 秒），使用 OpenGL 混合模式逐段绘制渐隐拖尾：

| 属性 | 旧端（尾巴） | 过渡 | 新端（指尖） |
|------| :---: | :---: | :---: |
| 透明度 α | 0 | → | 0.85 |
| 线宽 | 1px | → | 6px |
| 颜色 | 暗蓝绿 | → | 亮青蓝 |

逐段使用 `glColor4f` + `GL_BLEND` 实现平滑渐隐，指尖位置额外叠加发光圆点。

### 4. 手势识别（`gesture_recognizer.py`）

纯几何规则引擎，无需训练。核心启发式：

**指尖到手腕的距离 > PIP 关节到手腕的距离 → 手指伸直**

```python
is_extended = dist(tip, wrist) > dist(pip, wrist)
```

对 5 根手指分别判断伸展状态，再结合关键点间距匹配手势规则：

| 手势 | 规则 |
|------|------|
| **Open** ✋ | 五指全伸展 |
| **Fist** ✊ | 五指全卷曲 |
| **OK** 👌 | 拇指食指指尖 < 0.08 + 其余三指伸展 |
| **ThumbUp** 👍 | 仅拇指伸展 |
| **Peace** ✌️ | 食指+中指伸展，其余卷曲 |
| **Rock** 🤘 | 食指+小指伸展，其余卷曲 |

识别结果实时显示在 OpenGL 窗口左上角。

### 5. 手势交互（`main.py`）

| 交互 | 算法 | 参数 |
|------|------|------|
| 立方体旋转 | `rot_y += Δx × 300`, `rot_x += Δy × 300` | 阈值 0.003，抑制手抖 |
| 立方体缩放 | `scale = dist(拇指,食指) × 6` | 限幅 [0.4, 2.5] |
| 模式切换 | 空格键循环 display_mode ∈ {0,1,2} | — |

### 6. 主循环（`main.py`）

```python
while not window_closed:
    frame, landmarks, w, h = tracker.get_landmarks()
    if landmarks:
        gesture = recognizer.recognize(landmarks)
        update_cube_rotation(dx, dy)
        update_cube_scale(distance)
    renderer.begin()
    draw_grid()
    draw_hand/cube()
    renderer.end()
```

---

## 配置参数调优

在 `renderer.py` 和 `gesture_recognizer.py` 中可直接修改以下参数：

| 文件 | 变量 | 默认值 | 作用 |
|------|------|--------|------|
| renderer.py:247 | `scale` | `3.5` | 手的整体大小 |
| renderer.py:248 | `depth_scale` | `2.5` | Z 轴深度幅度（越小越「厚」） |
| renderer.py:275 | `len(self.trace) > 50` | `50` | 拖尾长度（帧数） |
| renderer.py:316 | `a = ... 0.85` | `0.85` | 拖尾最大透明度 |
| renderer.py:317 | `width = ... 5.0` | `5.0` | 拖尾最大线宽 |
| gesture_recognizer.py:57 | `thumb_index_dist < 0.08` | `0.08` | OK 手势触发阈值 |
| main.py:28 | `dx * 300` | `300` | 旋转灵敏度 |
| main.py:215 | `distance * 6` | `6` | 缩放灵敏度 |

---

## 技术栈

- **Python 3.9.13**
- **OpenCV** — 摄像头采集与图像处理
- **MediaPipe** — 手部 21 关键点实时检测
- **GLFW + PyOpenGL** — 3D 窗口与渲染
- **GLUT** — 位图字体（UI 文字）
