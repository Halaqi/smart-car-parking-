import React, { useState, useEffect } from "react";
// Assuming you have Home.css for styling
import "./Home.css";

// Using an environment variable for the API base URL (Best Practice)
const API_URL = "http://127.0.0.1:8000";

const Home = () => {
    // ESP32 State
    const [esp32CamOpen, setEsp32CamOpen] = useState(false);
    const [esp32Plate, setEsp32Plate] = useState("---");
    const [esp32Time, setEsp32Time] = useState("---");

    // Drone State
    const [droneCamOpen, setDroneCamOpen] = useState(false);
    const [dronePlate, setDronePlate] = useState("---");
    const [droneTime, setDroneTime] = useState("---");
    // const [parkingSlots, setParkingSlots] = useState([]); // For future slot data
    const [slotStatus, setSlotStatus] = useState([]);


    // --- DRONE TOGGLE LOGIC ---
    const handleDroneToggle = async () => {
        try {
            if (!droneCamOpen) {
                await fetch(`${API_URL}/start_drone`, { method: "POST" });
                setDroneCamOpen(true);
            } else {
                await fetch(`${API_URL}/stop_drone`, { method: "POST" });
                setDroneCamOpen(false);
                setDronePlate("---"); // Reset display on stop
                setDroneTime("---");
            }
        } catch (err) {
            console.error("❌ Drone control error:", err);
            // Replaced alert() with console logging
            console.log("Failed to connect to drone backend. Is FastAPI running?");
        }
    };

    // --- ESP32 TOGGLE LOGIC (UPDATED) ---
    const handleEsp32Toggle = async () => {
        try {
            if (!esp32CamOpen) {
                await fetch(`${API_URL}/start_esp32`, { method: "POST" });
                setEsp32CamOpen(true);
            } else {
                await fetch(`${API_URL}/stop_esp32`, { method: "POST" });
                setEsp32CamOpen(false);
                setEsp32Plate("---"); // Reset display on stop
                setEsp32Time("---");
            }
        } catch (err) {
            console.error("❌ ESP32 control error:", err);
            console.log("Failed to connect to ESP32 backend. Is FastAPI running?");
        }
    };

    // 🔁 Fetch latest detected plates periodically (every 3 seconds)
    useEffect(() => {
        const fetchDetectedPlates = async (endpoint, setPlate, setTime) => {
            try {
                const res = await fetch(`${API_URL}${endpoint}`);
                if (!res.ok) throw new Error("Network response not ok");

                const data = await res.json();
                if (data.plates && data.plates.length > 0) {
                    const last = data.plates[data.plates.length - 1];
                    setPlate(last.plate || "---");
                    setTime(last.time || "---");
                }
            } catch (err) {
                // Keep errors quiet to avoid excessive console noise during expected polling failure
                // console.error(`❌ Failed to fetch ${endpoint}:`, err);
            }
        };

        // Poll both endpoints
        const interval = setInterval(() => {
            if (esp32CamOpen) {
                fetchDetectedPlates("/detected_plates/esp32", setEsp32Plate, setEsp32Time);
            }
            if (droneCamOpen) {
                fetchDetectedPlates("/detected_plates/drone", setDronePlate, setDroneTime);
            }
        }, 500);

        return () => clearInterval(interval);
    }, [esp32CamOpen, droneCamOpen]); // Re-run effect when camera status changes

    useEffect(() => {
        const ws = new WebSocket("ws://127.0.0.1:8000/ws/plates");
        ws.onopen = () => console.log("WebSocket connected");
        ws.onmessage = (event) => {
            const { source, plate, time } = JSON.parse(event.data);
            if (source === "drone") {
                setDronePlate(plate);
                setDroneTime(time);
            } else if (source === "esp32") {
                setEsp32Plate(plate);
                setEsp32Time(time);
            }
        };
        ws.onclose = () => console.log("WebSocket disconnected");
        return () => ws.close();
    }, []);

    useEffect(() => {
        const ws = new WebSocket("ws://127.0.0.1:8000/ws/slots");

        ws.onopen = () => console.log("🔌 Connected to slot WebSocket");
        ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            if (data.slots) setSlotStatus(data.slots);
        };
        ws.onclose = () => console.log("❌ Slot WebSocket closed");
        ws.onerror = (err) => console.error("⚠️ Slot WebSocket error:", err);

        return () => ws.close();
    }, []);


    return (
        <div className="home-container">
            <h1 className="page-title">Smart Parking Dashboard</h1>

            <div className="camera-section">

                {/* ESP32-CAM CARD (Gate Camera) */}
                <div className="camera-card">
                    <h2>Gate Camera (ESP32-CAM)</h2>
                    <div className="video-box">
                        {esp32CamOpen ? (
                            // Use img for the MJPEG stream
                            <img
                                src={`${API_URL}/esp32_stream`}
                                alt="ESP32 Stream"
                                className="video-feed"
                            />
                        ) : (
                            <div className="video-placeholder">Camera Closed</div>
                        )}
                    </div>
                    <div className="info-section">
                        <div className="info-label">
                            <strong>Available slots:</strong> <span>{esp32Plate}</span>
                        </div>
                        <div className="info-label">
                            <strong>Time:</strong> <span>{esp32Time}</span>
                        </div>
                    </div>
                    <button
                        className={`toggle-btn ${esp32CamOpen ? "close" : "open"}`}
                        onClick={handleEsp32Toggle}
                    >
                        {esp32CamOpen ? "Close Cam" : "Open Cam"}
                    </button>
                </div>

                {/* DRONE CAMERA CARD (Parking Slot Camera) */}
                <div className="camera-card">
                    <h2>Parking Slot Camera (Drone)</h2>
                    <div className="video-box">
                        {droneCamOpen ? (
                            <img
                                src={`${API_URL}/drone_stream`}
                                alt="Drone Stream"
                                className="video-feed"
                            />
                        ) : (
                            <div className="video-placeholder">Camera Closed</div>
                        )}
                    </div>
                    <div className="info-section">
                        <div className="info-label">
                            <strong>Plate Number:</strong> <span>{dronePlate}</span>
                        </div>
                        <div className="info-label">
                            <strong>Time:</strong> <span>{droneTime}</span>
                        </div>
                    </div>
                    <button
                        className={`toggle-btn ${droneCamOpen ? "close" : "open"}`}
                        onClick={handleDroneToggle}
                    >
                        {droneCamOpen ? "Close Cam" : "Open Cam"}
                    </button>
                </div>
            </div>

            {/* SLOTS SECTION (Example for future implementation) */}
            <div className="slot-status">
                <h3>Parking Slot Status</h3>
                <div className="slots-grid">
                    {slotStatus.map((status, i) => (
                        <div
                            key={i}
                            className={`slot ${status ? "free" : "occupied"}`}
                        >
                            Slot {i + 1}: {status ? "🟢 Free" : "🔴 Occupied"}
                        </div>
                    ))}
                </div>
            </div>
            {/* SLOTS SECTION */}
            <div className="slots-section">
                <h2>Parking Slots</h2>
                <div className="slots-grid">
                    {Object.entries(slotStatus).map(([index, status]) => (
                        <div key={index} className="slot-card">
                            <span>Slot {parseInt(index) + 1}</span>
                            <div className={`slot-status ${status ? "free" : "busy"}`}>
                                {status ? "Free" : "Occupied"}
                            </div>
                        </div>
                    ))}
                </div>
            </div>

        </div >
    );
};

export default Home;
