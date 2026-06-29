import cv2
import math

from hand_tracker import HandTracker
from renderer import Renderer
from gesture_recognizer import GestureRecognizer

last_index_x = None
last_index_y = None

tracker = HandTracker()
renderer = Renderer()
recognizer = GestureRecognizer()

cv2.namedWindow("Camera", cv2.WINDOW_NORMAL)
cv2.resizeWindow("Camera", 1280, 720)

while not renderer.should_close():
    frame, landmarks, frame_w, frame_h = tracker.get_landmarks()
    if landmarks:
        # 食指指尖（MediaPipe 第8号点）
        index_x = landmarks[8][0]
        index_y = landmarks[8][1]
        thumb_x = landmarks[4][0]
        thumb_y = landmarks[4][1]

        if last_index_x is not None:
            dx = index_x - last_index_x
            dy = index_y - last_index_y
            renderer.update_cube_rotation(dx, dy)

        distance = math.sqrt(
            (thumb_x - index_x) ** 2 +
            (thumb_y - index_y) ** 2
        )

        renderer.update_cube_scale(distance)
        last_index_x = index_x
        last_index_y = index_y

        # 手势识别
        gesture = recognizer.recognize(landmarks)
        renderer.current_gesture = gesture
    else:
        last_index_x = None
        last_index_y = None

    renderer.begin()

    renderer.draw_grid()

    if renderer.display_mode == 0:
        renderer.draw_hand(landmarks, frame_w, frame_h)
    elif renderer.display_mode == 1:
        renderer.draw_cube()
    else:
        renderer.draw_cube()
        renderer.draw_hand(landmarks, frame_w, frame_h)

    renderer.end()

    if frame is not None:
        cv2.imshow("Camera", frame)

    key = cv2.waitKey(1) & 0xFF

    if key == 27:
        break

    if key == ord(' '):
        renderer.switch_mode()

tracker.release()
renderer.terminate()
cv2.destroyAllWindows()
