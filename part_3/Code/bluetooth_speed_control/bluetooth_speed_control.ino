#include <ArduinoBLE.h>
#include "FspTimer.h"

#define STEP_PIN 11
#define DIR_PIN      12
#define INPUT_A_PIN  9
#define INPUT_B_PIN  8
#define ENA_PIN      13


// =============================================
// TIMER CONFIGURATION
// =============================================
FspTimer stepTimer;

uint8_t timerType;
int8_t timerChannel;

float stepFrequency = 1000.0;
bool motorRunning = false;

float MIN_FREQ = 10;
float MAX_FREQ = 150000;
float FREQ;
// Proximity sensor previous states
bool lastInputA = false;
bool lastInputB = false;


// Called whenever the timer overflows
void stepCallback(timer_callback_args_t *args)
{
  static bool stepState = false;

  stepState = !stepState;
  digitalWrite(STEP_PIN, stepState);
}
//==============================================

// =============================================
// BLUETOOTH CONFIGURATION
// =============================================

BLEService communicationService(
  "19B10000-E8F2-537E-4F6C-D104768A1214"
);

BLEStringCharacteristic communicationCharacteristic(
  "19B10001-E8F2-537E-4F6C-D104768A1214",
  BLERead | BLEWrite | BLENotify,
  100
);
//==============================================


void setup()
{
  Serial.begin(115200);

  pinMode(STEP_PIN, OUTPUT);

  pinMode(DIR_PIN, OUTPUT);
  pinMode(ENA_PIN, OUTPUT);
  pinMode(INPUT_A_PIN, INPUT_PULLUP);
  pinMode(INPUT_B_PIN, INPUT_PULLUP);
  pinMode(LED_BUILTIN, OUTPUT);

  digitalWrite(STEP_PIN, LOW);
  digitalWrite(DIR_PIN, LOW);
  digitalWrite(ENA_PIN, HIGH);


  // Find an available hardware timer
  timerChannel = FspTimer::get_available_timer(timerType);

  if (timerChannel < 0)
  {
    Serial.println("No timer available!");
    while (1);
  }

  // Interrupt frequency must be twice the STEP frequency
  float interruptFrequency = stepFrequency * 2.0;

  // Configure the timer
  bool configured = stepTimer.begin(
    TIMER_MODE_PERIODIC,
    timerType,
    timerChannel,
    interruptFrequency,
    50.0,
    stepCallback
  );


  lastInputA = (digitalRead(INPUT_A_PIN) == LOW);
  lastInputB = (digitalRead(INPUT_B_PIN) == LOW);

  if (!configured)
  {
    Serial.println("Timer configuration failed!");
    while (1);
  }

  // Configure overflow interrupt
  if (!stepTimer.setup_overflow_irq(5))
  {
    Serial.println("Interrupt setup failed!");
    while (1);
  }

  if (!stepTimer.open())
  {
    Serial.println("Timer open failed!");
    while (1);
  }

  if (!stepTimer.start())
  {
    Serial.println("Timer start failed!");
    while (1);
  }

  Serial.println("Timer started!");

  // Initialize BLE
  if (!BLE.begin()) {

    Serial.println("BLE initialization failed!");

    while (1);
  }

  BLE.setLocalName("UNO_R4_BLE");

  BLE.setAdvertisedService(communicationService);

  communicationService.addCharacteristic(
    communicationCharacteristic
  );

  BLE.addService(communicationService);

  communicationCharacteristic.writeValue("Arduino Ready");

  BLE.advertise();

  Serial.println("================================");
  Serial.println("Arduino UNO R4 WiFi BLE Server");
  Serial.println("================================");

  Serial.println("BLE server started");
  Serial.println("Waiting for Windows PC...");

}

void changeFrequency(float value){
  value = value * 2.0;
  stepTimer.stop();
  stepTimer.set_frequency(value);    
  stepTimer.start();

}

void processCommand(String received) {

  String response;

  received.trim();

  Serial.print("Received: ");
  Serial.println(received);


  // START MOTOR
  if (received == "START") {

    motorRunning = true;

    digitalWrite(LED_BUILTIN, HIGH);

    digitalWrite(ENA_PIN, LOW);

    response = "Motor STARTED";
  }


  // STOP MOTOR
  else if (received == "STOP") {

    motorRunning = false;

    digitalWrite(LED_BUILTIN, HIGH);

    response = "Motor STOPPED";
  }

    // CW DIRECTION
  else if (received == "CW") {


    digitalWrite(DIR_PIN, LOW);

    response = "Direction Changed to CW";
  }

    // CCW DIRECTION
  else if (received == "CCW") {

    digitalWrite(DIR_PIN, HIGH);

    response = "Direction Changed to CCW";
  }


  // STATUS
  else if (received == "STATUS") {

    response = "Arduino ONLINE | Motor: ";

    response += motorRunning ? "RUNNING" : "STOPPED";

  }

  // UPDATE FREQ
  else if (received.startsWith("FREQ:")) {

    String value = received.substring(5);

    bool validNumber = value.length() > 0;

    for (unsigned int i = 0; i < value.length(); i++) {

      if (!isDigit(value[i])) {

        validNumber = false;

        break;
      }
    }

    unsigned long newDelay = validNumber ? value.toInt() : 0;

    if (validNumber &&
        newDelay >= MIN_FREQ &&
        newDelay <= MAX_FREQ) {

      FREQ = newDelay;

      changeFrequency(FREQ);

      response = "STEP_DELAY updated to ";

      response += String(FREQ);

      response += " Hz";
    }

    else {

      response = "Invalid STEP_DELAY. Range: 10-1000000 Hz";
    }
  }
  communicationCharacteristic.writeValue(response);
}

void loop()
{

   BLE.poll();

  if (communicationCharacteristic.written()) {

    String received = communicationCharacteristic.value();

    processCommand(received);
  }

    // Read proximity sensors
    bool currentInputA = (digitalRead(INPUT_A_PIN) == LOW);
    bool currentInputB = (digitalRead(INPUT_B_PIN) == LOW);

    // Sensor A detection
    if (currentInputA && !lastInputA) {

        communicationCharacteristic.writeValue("DETECTED:A");
    }

    // Sensor B detection
    if (currentInputB && !lastInputB) {

        communicationCharacteristic.writeValue("DETECTED:B");
    }

    // Update previous states
    lastInputA = currentInputA;
    lastInputB = currentInputB;

}
