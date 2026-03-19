import tkinter as tk
import math

def update_visuals(val=None):
    # Clear the canvas for redrawing updated graphics
    canvas.delete("all")
    
    # --- Section 1: Car Tires Steering Simulation (Top-Down View) ---
    steer_angle = steer_slider.get() # Angle from -45 to +45
    
    # Define parameters for the tires
    tire_width = 30
    tire_length = 70
    tires_y_center = 150
    left_tire_x = 80
    right_tire_x = 220
    
    # Connection "axle" line for visual context
    canvas.create_line(left_tire_x, tires_y_center, right_tire_x, tires_y_center, width=4, fill="#AAAAAA")

    # Helper function to calculate rotated rectangle corners for a tire
    def get_rotated_tire_points(cx, cy, width, length, angle_deg):
        angle_rad = math.radians(angle_deg)
        cos_a = math.cos(angle_rad)
        sin_a = math.sin(angle_rad)
        
        half_w = width / 2
        half_l = length / 2
        
        # 4 corners relative to center (0,0) before rotation
        corners = [
            (-half_w, -half_l),
            (half_w, -half_l),
            (half_w, half_l),
            (-half_w, half_l)
        ]
        
        rotated_coords = []
        for x, y in corners:
            # Apply standard 2D rotation matrix
            xt = x * cos_a - y * sin_a
            yt = x * sin_a + y * cos_a
            # Translate back to absolute canvas coordinates
            rotated_coords.append((cx + xt, cy + yt))
        return rotated_coords

    # Draw Left Tire
    left_points = get_rotated_tire_points(left_tire_x, tires_y_center, tire_width, tire_length, steer_angle)
    canvas.create_polygon(left_points, fill="#222222", outline="#444444", width=2)

    # Draw Right Tire
    right_points = get_rotated_tire_points(right_tire_x, tires_y_center, tire_width, tire_length, steer_angle)
    canvas.create_polygon(right_points, fill="#222222", outline="#444444", width=2)
        
    # Display the current steering angle below the tires
    text_cx = (left_tire_x + right_tire_x) / 2
    canvas.create_text(text_cx, tires_y_center + 120, text=f"Steer: {steer_angle}°", font=("Helvetica", 12, "bold"))

    # --- Section 2: Throttle Gauge Simulation (Needle & Redline) ---
    throttle_val = throttle_slider.get()
    cx_t, cy_t = 400, 160 # Center coordinates of the throttle gauge
    r_t = 90              # Radius of the throttle gauge
    
    # Draw the normal arc (0% to 70%) -> Angles 54 to 180 degrees
    canvas.create_arc(cx_t - r_t, cy_t - r_t, cx_t + r_t, cy_t + r_t, 
                      start=54, extent=126, style=tk.ARC, width=6, outline="#4CAF50")
                      
    # Draw the redline arc (70% to 100%) -> Angles 0 to 54 degrees
    canvas.create_arc(cx_t - r_t, cy_t - r_t, cx_t + r_t, cy_t + r_t, 
                      start=0, extent=54, style=tk.ARC, width=6, outline="#D32F2F")
    
    # Draw tick marks on the throttle gauge
    for tick_angle in range(0, 181, 18):
        tr = math.radians(tick_angle)
        x1 = cx_t + r_t * 0.75 * math.cos(tr)
        y1 = cy_t - r_t * 0.75 * math.sin(tr)
        x2 = cx_t + r_t * 0.95 * math.cos(tr)
        y2 = cy_t - r_t * 0.95 * math.sin(tr)
        
        # Color ticks red if they are in the redline zone (angle <= 54)
        tick_color = "#D32F2F" if tick_angle <= 54 else "#777777"
        canvas.create_line(x1, y1, x2, y2, width=2, fill=tick_color)
    
    # Calculate needle angle (0% = 180 deg left, 100% = 0 deg right)
    needle_angle_deg = 180 - (throttle_val / 100.0) * 180
    needle_rad = math.radians(needle_angle_deg)
    
    # Draw a realistic needle using a polygon
    # 1. Tip of the needle
    nx = cx_t + r_t * 0.85 * math.cos(needle_rad)
    ny = cy_t - r_t * 0.85 * math.sin(needle_rad)
    
    # 2. Base of the needle (left and right points for thickness)
    base_radius = 6
    bx1 = cx_t + base_radius * math.cos(needle_rad + math.pi/2)
    by1 = cy_t - base_radius * math.sin(needle_rad + math.pi/2)
    bx2 = cx_t + base_radius * math.cos(needle_rad - math.pi/2)
    by2 = cy_t - base_radius * math.sin(needle_rad - math.pi/2)
    
    # Draw the needle shape
    canvas.create_polygon([nx, ny, bx1, by1, bx2, by2], fill="#FF5722", outline="#B71C1C")
    
    # Draw the center pin of the gauge
    canvas.create_oval(cx_t - 8, cy_t - 8, cx_t + 8, cy_t + 8, fill="#333333")
    
    # Display the current throttle percentage (turns red in redline)
    text_color = "#D32F2F" if throttle_val > 70 else "#000000"
    canvas.create_text(cx_t, cy_t + 50, text=f"Throttle: {throttle_val}%", font=("Helvetica", 12, "bold"), fill=text_color)

# --- Main Window Setup ---
root = tk.Tk()
root.title("RC Remote Simulator - Pro Dashboard")
root.geometry("550x350")
root.configure(bg="#F0F0F0")

# Create a Canvas for drawing the visual elements
canvas = tk.Canvas(root, width=550, height=250, bg="#F0F0F0", highlightthickness=0)
canvas.pack()

# --- Create Sliders for Simulation Input ---
slider_frame = tk.Frame(root, bg="#F0F0F0")
slider_frame.pack(fill=tk.X, padx=20, pady=10)

# Steering slider (-45 to 45 degrees)
steer_slider = tk.Scale(slider_frame, from_=-45, to=45, orient=tk.HORIZONTAL, 
                        label="Steering Input", length=200, command=update_visuals, bg="#F0F0F0")
steer_slider.pack(side=tk.LEFT, padx=30)
steer_slider.set(0) # Set initial straight value

# Throttle slider (0 to 100 percent)
throttle_slider = tk.Scale(slider_frame, from_=0, to=100, orient=tk.HORIZONTAL, 
                           label="Throttle Input", length=200, command=update_visuals, bg="#F0F0F0")
throttle_slider.pack(side=tk.RIGHT, padx=30)
throttle_slider.set(0) # Set initial zero value

# Initial call to draw the graphics
update_visuals()

# Start the main event loop
root.mainloop()