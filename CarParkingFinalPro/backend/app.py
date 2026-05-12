from fastapi import FastAPI, Response, HTTPException, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import carDB
from camera_manager import (
    start_drone, stop_drone, get_frame_generator, get_detected_plates_drone,
    start_esp32, stop_esp32, get_detected_plates_esp32,
    register_websocket_broadcast_function, register_slot_broadcast_function
)
import json

# Note: get_frame_generator now takes an argument (is_drone=True/False)


app = FastAPI()

# ===== CORS Setup =====
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ===== WEBSOCKET MANAGEMENT =====
connected_clients = []
# ===== WEBSOCKET: Slot Status =====
slot_clients = []

@app.websocket("/ws/plates")
async def websocket_endpoint(websocket: WebSocket):
    """Real-time connection for detected plates"""
    await websocket.accept()
    connected_clients.append(websocket)
    print("✅ WebSocket client connected")

    try:
        while True:
            await websocket.receive_text()  # keep alive
    except Exception:
        print("❌ WebSocket client disconnected")
    finally:
        connected_clients.remove(websocket)

async def broadcast_plate(source, plate, timestamp):
    """Send the detected plate to all connected clients"""
    message = json.dumps({"source": source, "plate": plate, "time": timestamp})
    disconnected = []

    for ws in connected_clients:
        try:
            await ws.send_text(message)
        except Exception:
            disconnected.append(ws)
    
    # Cleanup disconnected clients
    for ws in disconnected:
        connected_clients.remove(ws)

# Register this broadcast function so camera_manager can call it
register_websocket_broadcast_function(broadcast_plate)

@app.websocket("/ws/slots")
async def websocket_slots(websocket: WebSocket):
    """Real-time slot status updates"""
    await websocket.accept()
    slot_clients.append(websocket)
    print("✅ WebSocket client connected for slot updates")

    try:
        while True:
            await websocket.receive_text()  # keep alive
    except Exception:
        print("❌ WebSocket slot client disconnected")
    finally:
        slot_clients.remove(websocket)
        
async def broadcast_slots(status_list):
    """Broadcast the latest slot status to all connected clients"""
    message = json.dumps({"slots": status_list})
    disconnected = []
    for ws in slot_clients:
        try:
            await ws.send_text(message)
        except Exception:
            disconnected.append(ws)
    for ws in disconnected:
        slot_clients.remove(ws)

register_slot_broadcast_function(broadcast_slots)

@app.get("/")
def root():
    return {"message": "Smart Parking API Active 🚀. Services: Drone, ESP32, DB."}


# ===== DRONE Control Endpoints =====
@app.post("/start_drone")
def start_drone_stream():
    """Start the drone camera stream"""
    return start_drone()

@app.post("/stop_drone")
def stop_drone_stream():
    """Stop the drone camera stream"""
    return stop_drone()

@app.get("/drone_stream")
def drone_stream():
    # Pass is_drone=True to the generator
    return StreamingResponse(
        get_frame_generator(is_drone=True),
        media_type="multipart/x-mixed-replace; boundary=frame"
    )
    
@app.get("/detected_plates/drone") 
def detected_plates_drone():
    data = get_detected_plates_drone()
    return {"plates": [data] if data else []}


# ===== ESP32 Control Endpoints =====
@app.post("/start_esp32")
def start_esp32_stream():
    """Start the ESP32 camera stream"""
    return start_esp32()

@app.post("/stop_esp32")
def stop_esp32_stream():
    """Stop the ESP32 camera stream"""
    return stop_esp32()

@app.get("/esp32_stream")
def esp32_stream():
    # Pass is_drone=False to the generator
    return StreamingResponse(
        get_frame_generator(is_drone=False),
        media_type="multipart/x-mixed-replace; boundary=frame"
    )
    
@app.get("/detected_plates/esp32") # New endpoint for ESP32 detections
def detected_plates_esp32():
    return {"plates": get_detected_plates_esp32()}


## --- DataBase Endpoints ---
class Car(BaseModel):
    id_no: str
    full_name: str
    plate_number: str

@app.post("/cars")
def add_car(car: Car):
    try:
        carDB.save_car(car.id_no, car.full_name, car.plate_number)
        return {"message": "Car registered successfully"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/cars")
def list_cars():
    return carDB.get_all_cars()

@app.get("/cars/{id_no}")
def get_car(id_no: str):
    car = carDB.get_car_by_idno(id_no)
    if not car:
        raise HTTPException(status_code=404, detail="Car not found")
    return car

@app.put("/cars/{id_no}")
def edit_car(id_no: str, car: Car):
    carDB.update_car(id_no, car.full_name, car.plate_number)
    return {"message": "Car updated successfully"}

@app.delete("/cars/{id_no}")
def remove_car(id_no: str):
    carDB.delete_car(id_no)
    return {"message": "Car deleted successfully"}
