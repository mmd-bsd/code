#include <Arduino.h>
#include <WiFi.h>
#include <WiFiUdp.h>
#include <ESP32Servo.h>
#include <ESP32Encoder.h>

// --- Configuration ---
const char* ssid = "RC_Car_Remote";
const char* password = "password123";
const int print_EN = 0 ;
const int udpPort = 4210;
WiFiUDP udp;

// --- Physical Dimensions ---
const float WHEEL_BASE = 220.0;
const float TRACK_WIDTH = 160.0;
int def_lock = 0 ;
int def_lock_counter = 0;

// --- Pin Definitions ---
const int SERVO_PIN = 13;
const int ML_DIR_PIN = 27;
const int ML_PWM_PIN = 33;
const int MR_DIR_PIN = 25;
const int MR_PWM_PIN = 26;

const int ENC_L_A = 32;
const int ENC_L_B = 14;
const int ENC_R_A = 34;
const int ENC_R_B = 35;

// --- Objects ---
Servo steeringServo;
ESP32Encoder encoderLeft;
ESP32Encoder encoderRight;

// --- PWM Properties ---
const int pwmFreq = 10000;
const int pwmResolution = 8;
const int ML_PWM_CH = 4;     
const int MR_PWM_CH = 5;   
float baseSpeed = 0 ;  

// --- Smart Servo Variables (Anti-Jitter / Lerp) ---
float currentServoAngleFloat = 90.0; // Use float for smooth interpolation
int targetServoAngle = 90;
unsigned long lastServoUpdate = 0;
const int SERVO_UPDATE_INTERVAL = 20; // Update servo every 20ms (50Hz)
const float SERVO_SMOOTHING = 0.2;    // 0.1 (very smooth/slow) to 1.0 (instant/jerky)

// --- Debug Variables ---
unsigned long lastPrintTime = 0;
float steerAngleDegRaw = 0; // For debug display

void setup() {

   // Setup Motors
  pinMode(ML_DIR_PIN, OUTPUT);
  pinMode(MR_DIR_PIN, OUTPUT);
  pinMode(35 , OUTPUT);
  digitalWrite(35, LOW); 


  ledcSetup(ML_PWM_CH, pwmFreq, pwmResolution);
  ledcSetup(MR_PWM_CH, pwmFreq, pwmResolution);
  ledcAttachPin(ML_PWM_PIN, ML_PWM_CH);
  ledcAttachPin(MR_PWM_PIN, MR_PWM_CH);

  ledcWrite(MR_PWM_CH, 0);
  ledcWrite(ML_PWM_CH, 0);

  Serial.begin(115200);

  Serial.println("Connecting to Remote AP...");
  WiFi.begin(ssid, password);

  
  
  // CRITICAL: Disable Wi-Fi sleep to prevent ping spikes
  WiFi.setSleep(false); 

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\nConnected!");
  
  udp.begin(udpPort);

  // Allocate Timer 3 explicitly for the servo
  ESP32PWM::allocateTimer(3);

  // Setup Servo
  steeringServo.setPeriodHertz(50); 
  steeringServo.attach(SERVO_PIN, 500, 2500); 
  steeringServo.write((int)currentServoAngleFloat);

 
  
  



  // Setup Encoders
  ESP32Encoder::useInternalWeakPullResistors = puType::up;
  encoderLeft.attachHalfQuad(ENC_L_A, ENC_L_B);
  encoderRight.attachHalfQuad(ENC_R_A, ENC_R_B);
  encoderLeft.clearCount();
  encoderRight.clearCount();

  digitalWrite(35, HIGH); 
}

void loop() {
  // --- 1. Read Network Data ---

  int packetSize = udp.parsePacket();
  
  if (packetSize) {
    char packetBuffer[255];
    int len = udp.read(packetBuffer, 255);
    if (len > 0) packetBuffer[len] = 0; 

    // Flush the UDP Buffer to get the freshest packet
    while (udp.parsePacket()) {
      len = udp.read(packetBuffer, 255);
      if (len > 0) packetBuffer[len] = 0;
    }

    int steerRaw = 500;
    int throttleRaw = 500;
    int reverseFlag = 0;
    sscanf(packetBuffer, "S:%d,T:%d,R:%d", &steerRaw, &throttleRaw, &reverseFlag);

    // --- 2. Calculate Targets ---
    // Steering Math
    steerAngleDegRaw = (-0.307 * steerRaw + 178.8 ) * 1.5;
    targetServoAngle = map((int)steerAngleDegRaw, -60, 60, 30, 150);

    targetServoAngle = constrain(targetServoAngle, 35, 135);

    // Throttle Math
    baseSpeed = (throttleRaw * 0.91 - 491) * 2.5;
    if(baseSpeed < 0) baseSpeed = 0; 
    
    float leftSpeed = baseSpeed;
    float rightSpeed = baseSpeed;
    ////////////////////////////////////////////////////turning def lock on conditions
    if (steerAngleDegRaw > 30 && baseSpeed == 0 )
    {
      def_lock_counter ++;
    }
    else if (steerAngleDegRaw > -30 )
    {
       def_lock_counter = 0 ;
    }

    if(def_lock_counter > 200 && steerAngleDegRaw > 30 )
    {
      def_lock = 1 ;
      def_lock_counter = 0 ; 

    }

   //////////////////////////////////////////////////turning off def lock condition 
   if (steerAngleDegRaw < -30 && baseSpeed == 0 )
    {
      def_lock_counter ++;
    }
    else if (steerAngleDegRaw < 30 )
    {
       def_lock_counter = 0 ;
    }

    if(def_lock_counter >200 && steerAngleDegRaw < -30)
    {
      def_lock = 0 ;
      def_lock_counter = 0 ;
    }

  

    // Differential Math
    if (abs(steerAngleDegRaw) > 2.0 && abs(baseSpeed) > 10.0) { 
      float steerAngleRad = abs(steerAngleDegRaw) * PI / 180.0;
      float turnRadius = WHEEL_BASE / tan(steerAngleRad);
      
      float innerFactor = (turnRadius - (TRACK_WIDTH / 2.0)) / turnRadius;
      float outerFactor = (turnRadius + (TRACK_WIDTH / 2.0)) / turnRadius;
      float speedRatio = innerFactor / outerFactor;

      if(def_lock ==1 )
      {
        speedRatio = 1.0 ;
      }
      if (steerAngleDegRaw > 0) { 
        leftSpeed = baseSpeed;                    
        rightSpeed = baseSpeed * speedRatio;      
      } else {
        rightSpeed = baseSpeed;                   
        leftSpeed = baseSpeed * speedRatio;       
      }
    }

    // Apply Reverse Flag
    if (reverseFlag == 1) {
      leftSpeed = -leftSpeed;
      rightSpeed = -rightSpeed;
    }

    // Drive Motors
    leftSpeed = constrain(leftSpeed, -255, 255);
    rightSpeed = constrain(rightSpeed, -255, 255);

    if (leftSpeed >= 0) {
      digitalWrite(ML_DIR_PIN, HIGH); 
      ledcWrite(ML_PWM_CH, abs((int)leftSpeed));
    } else {
      digitalWrite(ML_DIR_PIN, LOW);  
      ledcWrite(ML_PWM_CH, abs((int)leftSpeed));
    }

    if (rightSpeed >= 0) {
      digitalWrite(MR_DIR_PIN, HIGH); 
      ledcWrite(MR_PWM_CH, abs((int)rightSpeed));
    } else {
      digitalWrite(MR_DIR_PIN, LOW);  
      ledcWrite(MR_PWM_CH, abs((int)rightSpeed));
    }
  }

  // --- 3. Smooth Servo Controller (Independent of Network) ---
  // This block runs consistently every 20ms to smoothly drive the servo
  if (millis() - lastServoUpdate >= SERVO_UPDATE_INTERVAL) {
    if (abs(targetServoAngle - currentServoAngleFloat) > 0.5) {
      // Linear Interpolation (Lerp) algorithm
      // Moves a percentage (SERVO_SMOOTHING) of the remaining distance each tick
      currentServoAngleFloat += (targetServoAngle - currentServoAngleFloat) * SERVO_SMOOTHING;
      steeringServo.write((int)currentServoAngleFloat);
    }
    lastServoUpdate = millis();
  }

  // --- 4. Debug Prints ---
  if (millis() - lastPrintTime > 200 && print_EN ==1 ) {
    Serial.printf("Target S_Ang: %d | steerangleraw: %.1f | ML_PWM: %d | def lock : %d | tr: %f | cn:%d \n", 
                  targetServoAngle, steerAngleDegRaw, 
                  ledcRead(ML_PWM_CH)  ,def_lock ,baseSpeed ,def_lock_counter);
    lastPrintTime = millis();
  }
}