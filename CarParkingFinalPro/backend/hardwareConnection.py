import serial
import time

try:
    arduino = serial.Serial(port="COM3", baudrate=9600, timeout=2)
    print(" Connected to Arduino LCD on COM4")
except Exception as e:
    arduino = None
    print(f" Could not connect to Arduino: {e}")

              
def send_to_lcd(plate: str, timestamp: str, command: str = "CLOSE"):
    """
    Send the detected plate and time to Arduino LCD.
    """
    if arduino is None:
        print(" Arduino LCD not connected. Skipping send.")
        return

    try:
        # Send a maximum of 16 characters for the plate to fit on a typical 16x2 LCD
        plate_line = plate[:16].ljust(16)
        message = f"{plate_line}|{timestamp}|{command}\n"
        arduino.write(message.encode("utf-8"))
        time.sleep(0.5)
        print(f" Sent to LCD: {message.strip()}")
    except Exception as e:
        print(f" Failed to send to LCD: {e}")
        


