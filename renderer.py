import glfw

from OpenGL.GL import *
from OpenGL.GLU import *
from OpenGL.GLUT import glutBitmapCharacter, glutInit, GLUT_BITMAP_HELVETICA_18
from hand_model import HAND_CONNECTIONS


class Renderer:

    def __init__(self):
        if not glfw.init():
            raise Exception("GLFW 初始化失败")

        glfw.window_hint(glfw.RESIZABLE, glfw.TRUE)
        self.window = glfw.create_window(
            1200,
            900,
            "3D Hand Visualization",
            None,
            None
        )

        if not self.window:
            glfw.terminate()
            raise Exception("窗口创建失败")

        glfw.make_context_current(self.window)

        glutInit()

        glfw.set_framebuffer_size_callback(
            self.window,
            self.resize
        )

        # OpenGL 初始化
        glEnable(GL_DEPTH_TEST)
        glCullFace(GL_BACK)
        glClearColor(0.08, 0.08, 0.12, 1)
        glViewport(0, 0, 1200, 900)

        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(45, 1200 / 900, 0.1, 100)

        glMatrixMode(GL_MODELVIEW)

        # 立方体旋转角度
        self.cube_rot_x = 0
        self.cube_rot_y = 0

        # 当前显示模式
        # 0 = Hand
        # 1 = Cube
        # 2 = Hand + Cube
        self.display_mode = 0

        # Cube缩放
        self.cube_scale = 1.0

        self.current_gesture = "Open"

        self.fps = 0
        
        self.trace = []

    def should_close(self):
        return glfw.window_should_close(self.window)

    def begin(self):
        glfw.poll_events()
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glLoadIdentity()

        # 摄像机
        gluLookAt(
            0, 0, 5,
            0, 0, 0,
            0, 1, 0
        )

    def end(self):
        self.draw_text(
            20,
            860,
            f"Mode : {self.display_mode}"
        )
        self.draw_text(
            20,
            835,
            f"Scale : {self.cube_scale:.2f}"
        )
        self.draw_text(
            20,
            810,
            f"Gesture : {self.current_gesture}"
        )
        glfw.swap_buffers(self.window)

    def resize(self, window, width, height):
        if height == 0:
            height = 1

        glViewport(0, 0, width, height)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(45, width / height, 0.1, 100)
        glMatrixMode(GL_MODELVIEW)

    def draw_axis(self):
        glLineWidth(2)
        glBegin(GL_LINES)

        # X 红
        glColor3f(1.5, 0, 0)
        glVertex3f(0, 0, 0)
        glVertex3f(1.5, 0, 0)

        # Y 绿
        glColor3f(0, 1.5, 0)
        glVertex3f(0, 0, 0)
        glVertex3f(0, 1.5, 0)

        # Z 蓝
        glColor3f(0, 0, 1.5)
        glVertex3f(0, 0, 0)
        glVertex3f(0, 0, 1.5)

        glEnd()

    def draw_cube(self):
        # 保存当前矩阵
        glPushMatrix()

        # 立方体位置
        glTranslatef(0.0, 0.0, 0.0)

        glScalef(
            self.cube_scale,
            self.cube_scale,
            self.cube_scale
        )

        # 应用旋转
        glRotatef(self.cube_rot_x, 1, 0, 0)
        glRotatef(self.cube_rot_y, 0, 1, 0)

        glBegin(GL_QUADS)

        # Front（红）
        glColor3f(1, 0, 0)
        glVertex3f(-0.4, -0.4,  0.4)
        glVertex3f( 0.4, -0.4,  0.4)
        glVertex3f( 0.4,  0.4,  0.4)
        glVertex3f(-0.4,  0.4,  0.4)

        # Back（绿）
        glColor3f(0, 1, 0)
        glVertex3f(-0.4, -0.4, -0.4)
        glVertex3f(-0.4,  0.4, -0.4)
        glVertex3f( 0.4,  0.4, -0.4)
        glVertex3f( 0.4, -0.4, -0.4)

        # Left（蓝）
        glColor3f(0, 0, 1)
        glVertex3f(-0.4, -0.4, -0.4)
        glVertex3f(-0.4, -0.4,  0.4)
        glVertex3f(-0.4,  0.4,  0.4)
        glVertex3f(-0.4,  0.4, -0.4)

        # Right（黄）
        glColor3f(1, 1, 0)
        glVertex3f(0.4, -0.4, -0.4)
        glVertex3f(0.4,  0.4, -0.4)
        glVertex3f(0.4,  0.4,  0.4)
        glVertex3f(0.4, -0.4,  0.4)

        # Top（紫）
        glColor3f(1, 0, 1)
        glVertex3f(-0.4, 0.4, -0.4)
        glVertex3f(-0.4, 0.4,  0.4)
        glVertex3f( 0.4, 0.4,  0.4)
        glVertex3f( 0.4, 0.4, -0.4)

        # Bottom（青）
        glColor3f(0, 1, 1)
        glVertex3f(-0.4, -0.4, -0.4)
        glVertex3f( 0.4, -0.4, -0.4)
        glVertex3f( 0.4, -0.4,  0.4)
        glVertex3f(-0.4, -0.4,  0.4)

        glEnd()
        glPopMatrix()

    def update_cube_rotation(self, dx, dy):

        if self.display_mode == 0:
            return

        threshold = 0.003

        if abs(dx) > threshold:
            self.cube_rot_y += dx * 300

        if abs(dy) > threshold:
            self.cube_rot_x += dy * 300

        self.cube_rot_x %= 360
        self.cube_rot_y %= 360

    def update_cube_scale(self, distance):

        # 根据两指距离控制缩放
        scale = distance * 6

        # 限制缩放范围
        if scale < 0.4:
            scale = 0.4

        if scale > 2.5:
            scale = 2.5

        self.cube_scale = scale

    def draw_grid(self):
        glColor3f(0.35, 0.35, 0.35)
        glLineWidth(1)
        glBegin(GL_LINES)

        size = 5
        step = 0.5

        for i in range(-10, 11):
            glVertex3f(i * step, -size, 0)
            glVertex3f(i * step, size, 0)
            glVertex3f(-size, i * step, 0)
            glVertex3f(size, i * step, 0)

        glEnd()

    def draw_hand(self, landmarks, frame_w=None, frame_h=None):
        if not landmarks:
            return

        points = []
        scale = 3.5           # 整体略微放大
        depth_scale = 2.5     # 降低深度缩放，让手更丰盈

        # 摄像头宽高比补偿（默认 16:9 摄像头的宽高比）
        if frame_w and frame_h:
            aspect = frame_w / frame_h
        else:
            aspect = 16.0 / 9.0

        # ==========================
        # 画关键点
        # ==========================
        glPointSize(8)
        glColor3f(0.2, 0.9, 1.0)
        glBegin(GL_POINTS)

        for x, y, z in landmarks:
            # X 乘以宽高比补偿归一化带来的横向压缩
            px = (x - 0.5) * scale * aspect - 1.5
            py = -(y - 0.5) * scale
            pz = -z * depth_scale
            pz = max(min(pz, 0.8), -0.8)
            points.append((px, py, pz))
            glVertex3f(px, py, pz)

        # 只追踪食指指尖（MediaPipe 第8号点）
        if len(points) > 8:
            self.trace.append(points[8])
        if len(self.trace) > 50:
            self.trace.pop(0)

        glEnd()

        # ==========================
        # 画骨架
        # ==========================
        glLineWidth(4)
        glColor3f(1.0, 0.9, 0.2)
        glBegin(GL_LINES)

        for start, end in HAND_CONNECTIONS:
            glVertex3fv(points[start])
            glVertex3fv(points[end])

        glEnd()

        # ==========================
        # 手腕画成红色
        # ==========================
        wrist = points[0]
        glPointSize(16)
        glColor3f(1, 0, 0)
        glBegin(GL_POINTS)
        glVertex3fv(wrist)
        glEnd()
        
        # ==========================
        # 食指指尖拖尾残影（渐隐发光效果）
        # ==========================
        num = len(self.trace)
        if num >= 2:
            glEnable(GL_BLEND)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

            for i in range(num - 1):
                t = i / (num - 1)                     # 0 → 1（旧 → 新）
                r = 0.0 + t * 0.0                      # 红不变
                g = 0.6 + t * 0.4                      # 绿：旧暗 → 新亮
                b = 0.9 + t * 0.1                      # 蓝稳定
                a = 0.0 + t * 0.85                     # 透明度渐变
                width = 1.0 + t * 5.0                  # 线宽：旧细 → 新粗

                glColor4f(r, g, b, a)
                glLineWidth(width)
                glBegin(GL_LINES)
                glVertex3fv(self.trace[i])
                glVertex3fv(self.trace[i + 1])
                glEnd()

            # 指尖当前位置画一个发光点
            tip = self.trace[-1]
            glPointSize(14)
            glColor4f(0.0, 0.95, 1.0, 0.9)
            glBegin(GL_POINTS)
            glVertex3fv(tip)
            glEnd()

            glDisable(GL_BLEND)

    def draw_text(self, x, y, text):

        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        gluOrtho2D(0, 1200, 0, 900)

        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()

        glColor3f(1, 1, 1)

        glRasterPos2f(x, y)

        for c in text:
            glutBitmapCharacter(
                GLUT_BITMAP_HELVETICA_18,
                ord(c)
            )

        glPopMatrix()

        glMatrixMode(GL_PROJECTION)
        glPopMatrix()

        glMatrixMode(GL_MODELVIEW)

    def switch_mode(self):

        self.display_mode += 1

        if self.display_mode > 2:
            self.display_mode = 0

    def terminate(self):
        glfw.terminate()
