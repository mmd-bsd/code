#include <Arduino.h>
#include <WiFi.h>
#include <WiFiUdp.h>

// --- Configuration ---
// Define Access Point credentials
const char* ssid = "RC_Car_Remote";
const char* password = "password123"; // Must be at least 8 characters

// Define UDP target settings
const char* targetIP = "192.168.4.255"; // Broadcast IP for ESP32 AP default subnet
const int targetPort = 4210;

WiFiUDP udp;

// Define ADC Pins for Potentiometers
const int steerPin = 34;    // Analog pin for steering input
const int throttlePin = 35; // Analog pin for throttle input

// Define Digital Pin for Reverse Button
const int reverseBtnPin = 32; 
int reverseFlag = 0;
int lastButtonState = LOW;

void setup() {
  // Initialize Serial Monitor
  Serial.begin(115200);
  
  // Initialize the button pin
  pinMode(reverseBtnPin, INPUT_PULLDOWN);
  
  // Create Wi-Fi Access Point
  Serial.println("Setting up Access Point...");
  WiFi.softAP(ssid, password);
  
  // Get and print the IP address of the Access Point
  IPAddress myIP = WiFi.softAPIP();
  Serial.print("AP IP address: ");
  Serial.println(myIP);
}

void loop() {
  // Read analog values from potentiometers (0 to 4095 for ESP32)
  int steerRaw = analogRead(steerPin);
  int throttleRaw = analogRead(throttlePin);
  
  // Read the button state
  int currentButtonState = digitalRead(reverseBtnPin);
  
  // Check for button release (HIGH to LOW transition)
  if (lastButtonState == HIGH && currentButtonState == LOW) {
    reverseFlag = (reverseFlag == 0) ? 1 : 0; // Toggle the flag
  }
  lastButtonState = currentButtonState;
  
  // Map raw values to desired ranges for the simulator
  // Steer: -45 to 45 degrees
  int steerMapped = map(steerRaw, 0, 4095, 0, 1000);
  
  // Throttle: 0 to 100 percent
  int throttleMapped = map(throttleRaw, 0, 4095, 1000, 0);
  
  // Construct the formatted string message (Format: "S:angle,T:throttle,R:reverseFlag")
  char message[32];
  sprintf(message, "S:%d,T:%d,R:%d", steerMapped, throttleMapped, reverseFlag);
  
  // Send the UDP packet to the Python simulator
  udp.beginPacket(targetIP, targetPort);
  udp.print(message);
  udp.endPacket();
  
  // Print to Serial monitor for real-time debugging
  Serial.println(message);
  
  // Small delay to prevent network flooding (approx 50 updates per second)
  delay(20);
}