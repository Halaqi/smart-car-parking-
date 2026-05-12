import cv2
import threading
import time
from djitellopy import Tello
from ultralytics import YOLO
import easyocr
from datetime import datetime
from hardwareConnection import send_to_lcd
import carDB
import os
from threading import Lock
import asyncio
import numpy as np
from skimage.transform import resize
import cv2
from util import get_parking_spots_bboxes, empty_or_not


# --- Configuration ---
ESP32_STREAM_URL = os.environ.get("ESP32_STREAM_URL", "http://192.168.1.102:81/stream")

# ==== State & Resources ====
data_lock = Lock()

# --- DRONE STATE ---
tello = None
drone_running = False
drone_frame = None
drone_detected_plates = []
drone_current_plate = None
drone_last_seen = 0
drone_cooldown = 5  # seconds to reset after car leaves

# --- ESP32 STATE ---
esp32_running = False
esp32_frame = None
esp32_detected_plates = []
esp32_processed_plates_set = set()

# ==== Common Resources ====
license_model = YOLO("models/licensebest.pt")
reader = easyocr.Reader(['en'])
ESP32_MASK_PATH = "./mask_3.png"
broadcast_func = None
slot_broadcast_func = None

# Load mask to define parking slot positions
try:
    mask = cv2.imread(ESP32_MASK_PATH, 0)
    connected_components = cv2.connectedComponentsWithStats(mask, 4, cv2.CV_32S)
    ESP32_SLOTS = get_parking_spots_bboxes(connected_components)
    print(f"✅ Loaded {len(ESP32_SLOTS)} parking slots from mask.")
except Exception as e:
    ESP32_SLOTS = []
    print(f"⚠️ Failed to load parking slots mask: {e}")


def register_websocket_broadcast_function(func):
    """Register WebSocket broadcast function (from app.py)."""
    global broadcast_func
    broadcast_func = func

def register_slot_broadcast_function(func):
    global slot_broadcast_func
    slot_broadcast_func = func


# ============================
# Utility: Tello initialization
# ============================
def init_tello():
    global tello
    if tello is None:
        tello = Tello()
        tello.connect()
        print(f"🔋 Tello Battery: {tello.get_battery()}%")
    return tello


# ============================
# Utility: Process Detected Plate
# ============================
def process_detected_plate(plate_text: str, timestamp: str):
    """Checks if car is registered, sends to LCD, and saves if needed."""
    car = carDB.get_car_by_plate(plate_text)
    if car:
        full_name = car["full_name"]
        print(f"✅ Registered car detected: {full_name} ({plate_text})")

        try:
            send_to_lcd(plate_text, timestamp, command="OPEN")
        except Exception as e:
            print(f"⚠️ LCD send failed: {e}")

        # # Save to entering_cars table
        # try:
        #     connection = carDB.get_connection()
        #     with connection.cursor() as cursor:
        #         sql = """
        #             INSERT INTO entering_cars (full_name, plate_number, entered_time)
        #             VALUES (%s, %s, %s)
        #         """
        #         cursor.execute(sql, (full_name, plate_text, timestamp))
        #     connection.commit()
        #     connection.close()
        #     print(f"💾 Saved entry for {full_name} ({plate_text}) at {timestamp}")
        # except Exception as e:
        #     print(f"⚠️ Failed to insert into entering_cars: {e}")
    else:
        print(f"⚠️ Unregistered car detected: {plate_text}")
        try:
            send_to_lcd("Unregistered", timestamp, command="CLOSE")
        except Exception:
            print("⚠️ Arduino LCD not connected. Skipping send.")


# ============================
# Drone Detection + OCR (stateful)
# ============================
def run_detection_and_ocr_drone(img):
    global drone_current_plate, drone_last_seen

    results = license_model.predict(img, imgsz=640, conf=0.45, verbose=False)
    detected_plate = None

    for r in results:
        for box in r.boxes:
            conf = float(box.conf[0])
            if conf < 0.6:
                continue

            x1, y1, x2, y2 = map(int, box.xyxy[0])
            cv2.rectangle(img, (x1, y1), (x2, y2), (0, 255, 0), 2)

            plate_crop = img[y1:y2, x1:x2]
            if plate_crop.size == 0:
                continue

            detected_plate = "car_detected"
            drone_last_seen = time.time()

            # Only OCR if no current car being processed
            if drone_current_plate is None:
                ocr_result = reader.readtext(plate_crop)
                if len(ocr_result) > 0:
                    plate_text = ocr_result[0][1].strip().replace(" ", "")
                    if len(plate_text) > 2:
                        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        drone_current_plate = plate_text
                        print(f"📸 OCR Detected Plate: {plate_text}")
                        process_detected_plate(plate_text, timestamp)

                        # Notify via WebSocket
                        if broadcast_func:
                            try:
                                asyncio.create_task(
                                    broadcast_func("drone", plate_text, timestamp)
                                )
                            except Exception as e:
                                print(f"[WARN] Broadcast failed: {e}")

    # Reset if no car seen for cooldown seconds
    if detected_plate is None and drone_current_plate:
        if time.time() - drone_last_seen > drone_cooldown:
            print("♻️ Car left scene, ready for next detection.")
            drone_current_plate = None

    # Encode frame
    _, jpeg = cv2.imencode(".jpg", img)
    return jpeg.tobytes()


# ============================
# Drone Capture Thread
# ============================
def capture_frames_drone():
    global drone_frame, drone_running, tello
    tello = init_tello()
    tello.streamon()
    time.sleep(2)
    cap = tello.get_frame_read()

    print("🚀 Drone stream started.")
    while drone_running:
        try:
            img = cap.frame
            if img is not None:
                img = cv2.resize(img, (640, 480))
                img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                processed_frame_bytes = run_detection_and_ocr_drone(img)

                with data_lock:
                    drone_frame = processed_frame_bytes
        except Exception as e:
            print(f"[ERROR] Drone stream crashed: {e}")
            drone_running = False
            break

    if tello is not None:
        try:
            tello.streamoff()
        except Exception as e:
            print(f"[WARN] Could not stop Tello stream: {e}")
    print("🛑 Drone stream stopped.")


def start_drone():
    global drone_running
    if not drone_running:
        drone_running = True
        thread = threading.Thread(target=capture_frames_drone, daemon=True)
        thread.start()
        return {"status": "started", "message": "Drone stream started"}
    return {"status": "already running", "message": "Drone stream already active"}


def stop_drone():
    global drone_running
    drone_running = False
    return {"status": "stopped", "message": "Drone stream stopping"}


# ============================
# ESP32
# ============================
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

        target_width, target_height = 640, 360  # 16:9 ratio, fits your React card better
        frame = cv2.resize(frame, (target_width, target_height), interpolation=cv2.INTER_AREA)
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
                if slot_broadcast_func:
                    try:
                        # Send slot status to WebSocket
                        asyncio.run(slot_broadcast_func(spots_status))
                    except Exception as e:
                        print(f"[WARN] Slot broadcast failed: {e}")


            previous_frame = frame.copy()

        # Draw all slots
        for i, slot in enumerate(ESP32_SLOTS):
            x1, y1, w, h = slot
            status = spots_status[i]
            color = (0, 255, 0) if status else (0, 0, 255)
            cv2.rectangle(frame, (x1, y1), (x1 + w, y1 + h), color, 2)

        # Display text overlay
        # total_free = sum(spots_status) if any(spots_status) else 0
        # total_slots = len(spots_status)
        # cv2.rectangle(frame, (80, 20), (550, 80), (0, 0, 0), -1)
        # cv2.putText(
        #     frame,
        #     f"Available: {total_free}/{total_slots}",
        #     (100, 60),
        #     cv2.FONT_HERSHEY_SIMPLEX,
        #     1,
        #     (255, 255, 255),
        #     2,
        # )

        # Encode and store frame
        _, jpeg = cv2.imencode(".jpg", frame)
        with data_lock:
            esp32_frame = jpeg.tobytes()

    cap.release()
    print("🛑 ESP32 stream stopped.")


def start_esp32():
    global esp32_running
    if not esp32_running:
        esp32_running = True
        thread = threading.Thread(target=capture_frames_esp32, daemon=True)
        thread.start()
        return {"status": "started", "message": f"ESP32 stream started from {ESP32_STREAM_URL}"}
    return {"status": "already running", "message": "ESP32 stream already active"}


def stop_esp32():
    global esp32_running
    esp32_running = False
    return {"status": "stopped", "message": "ESP32 stream stopping"}


# ============================
# Stream Generators
# ============================
def get_frame_generator(is_drone=True):
    global drone_frame, esp32_frame
    while True:
        with data_lock:
            current_frame = drone_frame if is_drone else esp32_frame
        if current_frame is None:
            time.sleep(0.05)
            continue
        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n" + current_frame + b"\r\n"
        )
        time.sleep(1 / 30)


# ==== DATA ACCESSORS ====

def get_detected_plates_drone():
    """Return the current detected plate from the Drone source."""
    with data_lock:
        return {"plate": drone_current_plate, "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")} if drone_current_plate else {}

def get_detected_plates_esp32():
    """Return all detected plates from the ESP32 source."""
    with data_lock:
        return esp32_detected_plates.copy()

