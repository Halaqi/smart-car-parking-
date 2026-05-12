#include <Wire.h>
#include <LiquidCrystal_I2C.h>
#include <Servo.h>

LiquidCrystal_I2C lcd(0x27, 16, 2);
Servo gateServo;

#define SERVO_PIN 9
#define OPEN_ANGLE 90
#define CLOSED_ANGLE 0
#define OPEN_TIME 5000  // ms

void setup() {
  Serial.begin(9600);
  lcd.init();
  lcd.backlight();
  lcd.print("Waiting...");

  gateServo.attach(SERVO_PIN);
  gateServo.write(CLOSED_ANGLE);
}

void loop() {
  if (Serial.available()) {
    String data = Serial.readStringUntil('\n');
    int sep1 = data.indexOf('|');
    int sep2 = data.indexOf('|', sep1 + 1);

    if (sep1 > 0 && sep2 > sep1) {
      String plate = data.substring(0, sep1);
      String timeStr = data.substring(sep1 + 1, sep2);
      String command = data.substring(sep2 + 1);

      lcd.clear();
      lcd.setCursor(0, 0);
      lcd.print("Plate: " + plate);
      lcd.setCursor(0, 1);
      lcd.print(timeStr);

      if (command == "OPEN") {
        gateServo.write(OPEN_ANGLE);
        lcd.setCursor(0, 1);
        lcd.print("Access Granted");
        delay(OPEN_TIME);
        gateServo.write(CLOSED_ANGLE);
      } else {
        lcd.setCursor(0, 1);
        lcd.print("Access Denied");
      }
    }
  }
}
