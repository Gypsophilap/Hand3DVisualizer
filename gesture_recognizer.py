#手势识别 

import math


def distance_3d(a, b):
    """两点欧氏距离"""
    return math.sqrt((a[0] - b[0]) ** 2 +
                     (a[1] - b[1]) ** 2 +
                     (a[2] - b[2]) ** 2)


def is_finger_extended(lm, tip, pip, mcp, wrist):
    """
    判断一根手指是否伸直：
    指尖到手腕的距离 > 近端指节到手腕的距离
    这是最常用的启发式方法，简单且可靠。
    """
    return distance_3d(lm[tip], lm[wrist]) > distance_3d(lm[pip], lm[wrist])


class GestureRecognizer:
    """
    基于规则的简单手势识别器。

    可识别手势：
        - Open     张开手掌
        - Fist     握拳
        - OK       OK 手势
        - ThumbUp  点赞
        - Peace    剪刀手 / 胜利
        - Point    食指指向
        - Rock     摇滚手势（🤘）
    """

    # 手指定名：指尖, PIP关节, MCP关节
    FINGERS = {
        "thumb":  (4,  3,  2),
        "index":  (8,  6,  5),
        "middle": (12, 10, 9),
        "ring":   (16, 14, 13),
        "pinky":  (20, 18, 17),
    }

    WRIST = 0
    THUMB_TIP = 4
    INDEX_TIP = 8
    MIDDLE_TIP = 12
    RING_TIP = 16
    PINKY_TIP = 20

    def __init__(self, extend_threshold=0.0):
        self.threshold = extend_threshold

    def recognize(self, landmarks):
        """
        输入：MediaPipe 归一化关键点 [(x,y,z), ...]，21 个
        返回：手势名称字符串
        """
        if not landmarks or len(landmarks) < 21:
            return "None"

        lm = landmarks

        # ── 判断每根手指是否伸展 ──
        extended = {}
        for name, (tip, pip, mcp) in self.FINGERS.items():
            extended[name] = is_finger_extended(lm, tip, pip, mcp, self.WRIST)

        thumb_up = extended["thumb"]
        index_up = extended["index"]
        middle_up = extended["middle"]
        ring_up = extended["ring"]
        pinky_up = extended["pinky"]

        all_up = thumb_up and index_up and middle_up and ring_up and pinky_up
        all_down = not any(extended.values())

        # ── 特殊距离 ──
        thumb_index_dist = distance_3d(lm[self.THUMB_TIP], lm[self.INDEX_TIP])
        thumb_middle_dist = distance_3d(lm[self.THUMB_TIP], lm[self.MIDDLE_TIP])
        index_middle_dist = distance_3d(lm[self.INDEX_TIP], lm[self.MIDDLE_TIP])

        # ── 规则匹配（顺序有讲究） ──

        # OK：拇指食指指尖靠近，其余三指伸展
        if (thumb_index_dist < 0.08 and
                middle_up and ring_up and pinky_up):
            return "OK"

        # Peace / 剪刀手：食指中指伸展，其余卷曲
        if (index_up and middle_up and
                not ring_up and not pinky_up):
            return "Peace"

        # Rock 🤘：食指小指伸展，其余卷曲
        if (index_up and pinky_up and
                not middle_up and not ring_up):
            return "Rock"

        # Point：仅食指伸展
        if (index_up and
                not middle_up and not ring_up and not pinky_up):
            return "Point"

        # ThumbUp：拇指伸展，其余四指卷曲
        if (thumb_up and not index_up and not middle_up and
                not ring_up and not pinky_up):
            return "ThumbUp"

        # 握拳
        if all_down:
            return "Fist"

        # 张开手掌
        if all_up:
            return "Open"

        # 兜底
        return "Unknown"
