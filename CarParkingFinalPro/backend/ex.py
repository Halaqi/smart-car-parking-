# ============================
# ESP32 - Parking Slot Detection
# ============================
import pickle
import numpy as np
from skimage.transform import resize
import cv2
from util import get_parking_spots_bboxes, empty_or_not

# --- Configuration ---
ESP32_MASK_PATH = "./mask_crop.png"
ESP32_MODEL_PATH = "../car_slot_yolov8_train/model/model.p"

# Load trained slot classifier
try:
    SLOT_MODEL = pickle.load(open(ESP32_MODEL_PATH, "rb"))
    print("✅ Parking slot model loaded.")
except Exception as e:
    SLOT_MODEL = None
    print(f"⚠️ Failed to load slot model: {e}")

# Load mask to define parking slot positions
try:
    mask = cv2.imread(ESP32_MASK_PATH, 0)
    connected_components = cv2.connectedComponentsWithStats(mask, 4, cv2.CV_32S)
    ESP32_SLOTS = get_parking_spots_bboxes(connected_components)
    print(f"✅ Loaded {len(ESP32_SLOTS)} parking slots from mask.")
except Exception as e:
    ESP32_SLOTS = []
    print(f"⚠️ Failed to load parking slots mask: {e}")


def capture_frames_esp32():
    global esp32_frame, esp32_running
    cap = cv2.VideoCapture(ESP32_STREAM_URL)
    if not cap.isOpened():
        print(f"[ERROR] Failed to open ESP32 stream at {ESP32_STREAM_URL}")
        esp32_running = False
        return

    print(f"✅ ESP32 stream connected at {ESP32_STREAM_URL}")

    # Slot status tracking
    previous_frame = None
    spots_status = [None for _ in ESP32_SLOTS]
    diffs = [None for _ in ESP32_SLOTS]
    step = 30  # analyze every 30th frame
    frame_nmr = 0

    while esp32_running:
        ret, frame = cap.read()
        if not ret:
            time.sleep(0.1)
            continue

        frame = cv2.resize(frame, (640, 480))
        frame_nmr += 1

        # Update slot status periodically
        if frame_nmr % step == 0:
            if previous_frame is not None:
                # Calculate difference for each slot
                for i, slot in enumerate(ESP32_SLOTS):
                    x1, y1, w, h = slot
                    crop = frame[y1:y1+h, x1:x1+w, :]
                    prev_crop = previous_frame[y1:y1+h, x1:x1+w, :]
                    diffs[i] = np.abs(np.mean(crop) - np.mean(prev_crop))

                # Decide which slots to re-check (changed significantly)
                arr_ = [i for i in np.argsort(diffs) if diffs[i] / np.amax(diffs) > 0.4]
            else:
                arr_ = range(len(ESP32_SLOTS))

            for i in arr_:
                x1, y1, w, h = ESP32_SLOTS[i]
                crop = frame[y1:y1+h, x1:x1+w, :]
                status = empty_or_not(crop)
                spots_status[i] = status

            previous_frame = frame.copy()

        # Draw all slots
        for i, slot in enumerate(ESP32_SLOTS):
            x1, y1, w, h = slot
            status = spots_status[i]
            color = (0, 255, 0) if status else (0, 0, 255)
            cv2.rectangle(frame, (x1, y1), (x1 + w, y1 + h), color, 2)

        # Display text overlay
        total_free = sum(spots_status) if any(spots_status) else 0
        total_slots = len(spots_status)
        cv2.rectangle(frame, (80, 20), (550, 80), (0, 0, 0), -1)
        cv2.putText(
            frame,
            f"Available: {total_free}/{total_slots}",
            (100, 60),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (255, 255, 255),
            2,
        )

        # Encode and store frame
        _, jpeg = cv2.imencode(".jpg", frame)
        with data_lock:
            esp32_frame = jpeg.tobytes()

    cap.release()
    print("🛑 ESP32 stream stopped.")
