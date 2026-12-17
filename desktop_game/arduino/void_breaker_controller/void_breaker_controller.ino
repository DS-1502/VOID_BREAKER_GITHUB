#include <Keypad.h>
#include <SPI.h>
#include <MFRC522.h>

// VOID BREAKER controller firmware — existing tested Arduino Uno R3 pin map.
const byte ROWS = 4, COLS = 4;
char keys[ROWS][COLS] = {
  {'1','2','3','A'}, {'4','5','6','B'},
  {'7','8','9','C'}, {'*','0','#','D'}
};
byte rowPins[ROWS] = {2,3,4,5};
byte colPins[COLS] = {A2,A3,A4,A5};
Keypad keypad = Keypad(makeKeymap(keys), rowPins, colPins, ROWS, COLS);

const byte JOY_X=A0, JOY_Y=A1, JOY_SW=6;
const byte RFID_SS=10, RFID_RST=9;
MFRC522 rfid(RFID_SS, RFID_RST);
const int CENTER_X=522, CENTER_Y=510;
unsigned long lastJoy=0;

int axisValue(int raw, int center) {
  int delta=raw-center;
  if (abs(delta)<65) return 0;
  long value = delta<0 ? (long)delta*1000L/center : (long)delta*1000L/(1023-center);
  return (int)constrain(value,-1000L,1000L);
}

void setup() {
  Serial.begin(115200);
  pinMode(JOY_SW, INPUT_PULLUP);
  SPI.begin();
  rfid.PCD_Init();
  delay(50);
  Serial.println("READY");
}

void loop() {
  unsigned long now=millis();
  if (now-lastJoy>=25) {
    lastJoy=now;
    Serial.print("JOY,"); Serial.print(axisValue(analogRead(JOY_X),CENTER_X)/1000.0,3);
    Serial.print(","); Serial.print(axisValue(analogRead(JOY_Y),CENTER_Y)/1000.0,3);
    Serial.print(","); Serial.println(digitalRead(JOY_SW)==LOW ? 1 : 0);
  }
  char key=keypad.getKey();
  if (key) { Serial.print("KEY,"); Serial.println(key); }
  if (rfid.PICC_IsNewCardPresent() && rfid.PICC_ReadCardSerial()) {
    Serial.print("RFID,");
    for (byte i=0;i<rfid.uid.size;i++) {
      if (i) Serial.print(" ");
      if (rfid.uid.uidByte[i]<0x10) Serial.print("0");
      Serial.print(rfid.uid.uidByte[i],HEX);
    }
    Serial.println();
    rfid.PICC_HaltA(); rfid.PCD_StopCrypto1();
  }
}
