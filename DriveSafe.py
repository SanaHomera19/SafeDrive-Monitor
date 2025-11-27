import cv2
import os
from keras.models import load_model
import numpy as np
import time
import pygame
import logging
import csv
from datetime import datetime
import win32gui
import win32con

# --------------------------- BRANDING ---------------------------
APP_NAME = "DriveSafe AI"
ALERT_WINDOW = "⚠ WAKE UP ⚠"

# --------------------------- WINDOW FOCUS FIX ---------------------------
def force_window_front(window_name):
    hwnd = win32gui.FindWindow(None, window_name)

    if hwnd:
        try:
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            win32gui.SetForegroundWindow(hwnd)
            win32gui.SetWindowPos(hwnd, win32con.HWND_TOPMOST, 100, 100, 0, 0,
                                  win32con.SWP_NOSIZE | win32con.SWP_SHOWWINDOW)
            time.sleep(0.1)
            win32gui.SetWindowPos(hwnd, win32con.HWND_NOTOPMOST, 100, 100, 0, 0,
                                  win32con.SWP_NOSIZE)
        except:
            pass


# --------------------------- SOUND ---------------------------
pygame.mixer.init()
alarm_sound = "alarm.wav"

# --------------------------- LOG SETUP ---------------------------
log_folder = "logs"
os.makedirs(log_folder, exist_ok=True)

txt_log = f"{log_folder}/{APP_NAME}_log_{datetime.now().strftime('%Y-%m-%d')}.txt"
csv_log = f"{log_folder}/{APP_NAME}_log_{datetime.now().strftime('%Y-%m-%d')}.csv"

logging.basicConfig(filename=txt_log, level=logging.INFO,
                    format="%(asctime)s - %(levelname)s - %(message)s")

# Create CSV with UTF-8 encoding
if not os.path.exists(csv_log):
    with open(csv_log, "w", newline="", encoding="utf-8") as file:
        csv.writer(file).writerow(["Timestamp", "Event"])


def log_event(event):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    logging.info(event)

    with open(csv_log, "a", newline="", encoding="utf-8") as file:
        csv.writer(file).writerow([timestamp, event])


log_event(f"{APP_NAME} Started")

# --------------------------- MODEL & HAAR FILES ---------------------------
face_cascade = cv2.CascadeClassifier('haar cascade files/haarcascade_frontalface_alt.xml')
left_eye_cascade = cv2.CascadeClassifier('haar cascade files/haarcascade_lefteye_2splits.xml')
right_eye_cascade = cv2.CascadeClassifier('haar cascade files/haarcascade_righteye_2splits.xml')

model = load_model('models/cnncat2.h5')

# --------------------------- CAMERA ---------------------------
cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("❌ Camera not found!")
    log_event("ERROR: Camera Not Found")
    exit()

font = cv2.FONT_HERSHEY_COMPLEX_SMALL
score = 0
warning_count = 0
alarm_on = False
alarm_start_time = 0

# --------------------------- MAIN LOOP ---------------------------
while True:
    ret, frame = cap.read()

    if not ret:
        log_event("Camera Error")
        break

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = face_cascade.detectMultiScale(gray, 1.3, 5)

    r_pred, l_pred = 1, 1  # default: eyes open

    for (x, y, w, h) in faces:

        # Right Eye
        right_eye = right_eye_cascade.detectMultiScale(gray[y:y+h, x:x+w])
        for (ex, ey, ew, eh) in right_eye:
            crop = gray[y+ey:y+ey+eh, x+ex:x+ex+ew]
            crop = cv2.resize(crop, (24, 24)).reshape(1, 24, 24, 1)/255
            r_pred = np.argmax(model.predict(crop))
            break

        # Left Eye
        left_eye = left_eye_cascade.detectMultiScale(gray[y:y+h, x:x+w])
        for (ex, ey, ew, eh) in left_eye:
            crop = gray[y+ey:y+ey+eh, x+ex:x+ex+ew]
            crop = cv2.resize(crop, (24, 24)).reshape(1, 24, 24, 1)/255
            l_pred = np.argmax(model.predict(crop))
            break

    # --------------------------- DROWSINESS LOGIC ---------------------------
    if r_pred == 0 and l_pred == 0:
        score += 1
        cv2.putText(frame, "Eyes Closed", (10, 440), font, 1, (0, 0, 255), 1)
    else:
        score = max(0, score - 1)
        cv2.putText(frame, "Eyes Open", (10, 440), font, 1, (0, 255, 0), 1)

    cv2.putText(frame, f"{APP_NAME} | Score:{score}", (10, 410), font, 1, (255, 255, 255), 1)

    if score >= 15:
        warning_count += 1
        log_event("⚠ DROWSINESS DETECTED")
        score = 0

    # --------------------------- ALARM & POPUP ---------------------------
    if warning_count >= 4 and not alarm_on:
        alarm_on = True
        alarm_start_time = time.time()

        pygame.mixer.music.load(alarm_sound)
        pygame.mixer.music.play()

        log_event("🚨 ALARM TRIGGERED")

        popup = np.ones((400, 600, 3), np.uint8) * 255
        cv2.putText(popup, ALERT_WINDOW, (60, 220),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 255), 4)

        cv2.imshow(ALERT_WINDOW, popup)
        force_window_front(ALERT_WINDOW)

    if alarm_on:
        force_window_front(ALERT_WINDOW)

    if alarm_on and time.time() - alarm_start_time > 60:
        pygame.mixer.music.stop()
        cv2.destroyWindow(ALERT_WINDOW)
        warning_count = 0
        alarm_on = False
        log_event("⏹ Alarm Stopped")

    cv2.imshow(APP_NAME, frame)
    force_window_front(APP_NAME)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        log_event("Closed by User")
        break

# --------------------------- END ---------------------------
cap.release()
cv2.destroyAllWindows()
pygame.mixer.music.stop()
log_event("Shutdown Completed")
