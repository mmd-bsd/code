import tkinter as tk
import math
import socket

# --- Wi-Fi / UDP Setup ---
UDP_IP = "0.0.0.0"  # Listen on all available interfaces
UDP_PORT = 4210     # Port to receive data
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind((UDP_IP, UDP_PORT))
sock.setblocking(False) # Non-blocking mode to prevent GUI freeze

reverse_led_state = 0 # Global variable to store the reverse flag state
def receive_wifi_data():
    try:
        # Try to receive data up to 1024 bytes
        data, addr = sock.recvfrom(1024)
        msg = data.decode('utf-8').strip()
        
        # Parse the incoming string (Format expected: "S:-20,T:85")
        parts = msg.split(',')
        for p in parts:
            if p.startswith('S:'):
                steer_val = int(p.split(':')[1])
                steer_val = -(-0.307*steer_val + 177.8 )*1.5
                if(steer_val>60):
                    steer_val= 60
                elif(steer_val<-60):  
                    steer_val = -60  
                steer_slider.set(steer_val) # This automatically calls update_visuals
            elif p.startswith('T:'):
                throttle_val = int(p.split(':')[1])
                throttle_val = 0.90*throttle_val - 481
                if(throttle_val > 100):
                    throttle_val=100
                elif (throttle_val<0):
                    throttle_val = 0
                        
                throttle_slider.set(throttle_val)
            elif p.startswith('R:'):
                global reverse_led_state
                reverse_led_state = int(p.split(':')[1])
                update_visuals()
                
    except BlockingIOError:
        # No data available right now, just pass
        pass
    except Exception as e:
        print(f"UDP Error: {e}")
        
    # Schedule this function to run again after 20 milliseconds
    root.after(5, receive_wifi_data)

def update_visuals(val=None):
    # Clear the canvas for redrawing updated graphics
    canvas.delete("all")
    
    # --- Section 1: Car Tires Steering Simulation ---
    steer_angle = -steer_slider.get() 
    tire_width, tire_length = 30, 70
    tires_y_center = 150
    left_tire_x, right_tire_x = 80, 220
    
    canvas.create_line(left_tire_x, tires_y_center, right_tire_x, tires_y_center, width=4, fill="#AAAAAA")

    def get_rotated_tire_points(cx, cy, width, length, angle_deg):
        angle_rad = math.radians(angle_deg)
        cos_a = math.cos(angle_rad)
        sin_a = math.sin(angle_rad)
        half_w = width / 2
        half_l = length / 2
        corners = [(-half_w, -half_l), (half_w, -half_l), (half_w, half_l), (-half_w, half_l)]
        
        rotated_coords = []
        for x, y in corners:
            xt = x * cos_a - y * sin_a
            yt = x * sin_a + y * cos_a
            rotated_coords.append((cx + xt, cy + yt))
        return rotated_coords

    left_points = get_rotated_tire_points(left_tire_x, tires_y_center, tire_width, tire_length, steer_angle)
    canvas.create_polygon(left_points, fill="#222222", outline="#444444", width=2)

    right_points = get_rotated_tire_points(right_tire_x, tires_y_center, tire_width, tire_length, steer_angle)
    canvas.create_polygon(right_points, fill="#222222", outline="#444444", width=2)
        
    text_cx = (left_tire_x + right_tire_x) / 2
    canvas.create_text(text_cx, tires_y_center + 60, text=f"Steer: {steer_angle:.1f}°", font=("Helvetica", 12, "bold"))

    # --- Reverse Indicator LED ---
    # Position the LED near the steering display
    led_cx, led_cy = text_cx - 30, tires_y_center + 85 # Below the steer text
    led_radius = 8
    
    led_fill_color = "#FF0000" if reverse_led_state == 1 else "#888888" # Red for ON, gray for OFF
    led_outline_color = "darkred" if reverse_led_state == 1 else "#555555"

    canvas.create_oval(led_cx - led_radius, led_cy - led_radius,
                       led_cx + led_radius, led_cy + led_radius,
                       fill=led_fill_color, outline=led_outline_color, width=1)
    canvas.create_text(led_cx + 40, led_cy, text="Reverse", font=("Helvetica", 10, "bold"), fill=led_fill_color)

    # --- Section 2: Throttle Gauge Simulation ---
    throttle_val = throttle_slider.get()
    cx_t, cy_t = 400, 160 
    r_t = 90              
    
    canvas.create_arc(cx_t - r_t, cy_t - r_t, cx_t + r_t, cy_t + r_t, start=54, extent=126, style=tk.ARC, width=6, outline="#4CAF50")
    canvas.create_arc(cx_t - r_t, cy_t - r_t, cx_t + r_t, cy_t + r_t, start=0, extent=54, style=tk.ARC, width=6, outline="#D32F2F")
    
    for tick_angle in range(0, 181, 18):
        tr = math.radians(tick_angle)
        x1 = cx_t + r_t * 0.75 * math.cos(tr)
        y1 = cy_t - r_t * 0.75 * math.sin(tr)
        x2 = cx_t + r_t * 0.95 * math.cos(tr)
        y2 = cy_t - r_t * 0.95 * math.sin(tr)
        tick_color = "#D32F2F" if tick_angle <= 54 else "#777777"
        canvas.create_line(x1, y1, x2, y2, width=2, fill=tick_color)
    
    needle_angle_deg = 180 - (throttle_val / 100.0) * 180
    needle_rad = math.radians(needle_angle_deg)
    
    nx = cx_t + r_t * 0.85 * math.cos(needle_rad)
    ny = cy_t - r_t * 0.85 * math.sin(needle_rad)
    base_radius = 6
    bx1 = cx_t + base_radius * math.cos(needle_rad + math.pi/2)
    by1 = cy_t - base_radius * math.sin(needle_rad + math.pi/2)
    bx2 = cx_t + base_radius * math.cos(needle_rad - math.pi/2)
    by2 = cy_t - base_radius * math.sin(needle_rad - math.pi/2)
    
    canvas.create_polygon([nx, ny, bx1, by1, bx2, by2], fill="#FF5722", outline="#B71C1C")
    canvas.create_oval(cx_t - 8, cy_t - 8, cx_t + 8, cy_t + 8, fill="#333333")
    
    text_color = "#D32F2F" if throttle_val > 70 else "#000000"
    canvas.create_text(cx_t, cy_t + 50, text=f"Throttle: {throttle_val}%", font=("Helvetica", 12, "bold"), fill=text_color)

# --- Main Window Setup ---
root = tk.Tk()
root.title("RC Remote Simulator - Wi-Fi Edition")
root.geometry("550x350")
root.configure(bg="#F0F0F0")

canvas = tk.Canvas(root, width=550, height=250, bg="#F0F0F0", highlightthickness=0)
canvas.pack()

slider_frame = tk.Frame(root, bg="#F0F0F0")
slider_frame.pack(fill=tk.X, padx=20, pady=10)

steer_slider = tk.Scale(slider_frame, from_=-60, to=60, orient=tk.HORIZONTAL, label="Steering Input", length=200, command=update_visuals, bg="#F0F0F0")
steer_slider.pack(side=tk.LEFT, padx=30)
steer_slider.set(0)

throttle_slider = tk.Scale(slider_frame, from_=0, to=100, orient=tk.HORIZONTAL, label="Throttle Input", length=200, command=update_visuals, bg="#F0F0F0")
throttle_slider.pack(side=tk.RIGHT, padx=30)
throttle_slider.set(0)

update_visuals()

# Start the Wi-Fi receiving loop
root.after(5, receive_wifi_data)

root.mainloop()