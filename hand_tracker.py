import cv2
import mediapipe as mp
import time


class HandTracker:

    def __init__(self):
        self.cap = cv2.VideoCapture(0)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
        self.mpHands = mp.solutions.hands
        self.hands = self.mpHands.Hands(
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7
        )

        self.drawer = mp.solutions.drawing_utils

        self.prev_time = time.time()

    def get_landmarks(self):
        success, frame = self.cap.read()
        if not success:
            return None, None, None, None

        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        result = self.hands.process(rgb)

        landmarks = []
        if result.multi_hand_landmarks:
            hand = result.multi_hand_landmarks[0]

            self.drawer.draw_landmarks(
                frame,
                hand,
                self.mpHands.HAND_CONNECTIONS
            )

            for lm in hand.landmark:
                landmarks.append((lm.x, lm.y, lm.z))

        current = time.time()
        fps = 1.0 / (current - self.prev_time)
        self.prev_time = current

        cv2.putText(
            frame,
            f"FPS: {fps:.1f}",
            (15, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 255, 0),
            2
        )

        frame_h, frame_w, _ = frame.shape
        return frame, landmarks, frame_w, frame_h

    def release(self):
        self.cap.release()