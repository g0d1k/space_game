import tkinter as tk
import math
import random
import pyttsx3
import threading
import pygame
import time

class SpaceGame:
    def __init__(self, root):
        self.root = root
        self.root.title("Space Explorer - Master Edition")
        
        self.width = 1100
        self.height = 800
        self.canvas = tk.Canvas(root, width=self.width, height=self.height, bg="#000008", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        # 1. Initialize Sound and Voice
        self.speech_lock = threading.Lock()
        self.last_spoken = None
        
        try:
            # Voice Setup
            self.engine = pyttsx3.init('espeak')
            voices = self.engine.getProperty('voices')
            if len(voices) > 8:
                self.engine.setProperty('voice', voices[8].id) 
            self.engine.setProperty('rate', 150)
            self.engine.setProperty('pitch', 160)
            print("Voice system initialized!")
        except Exception as e:
            print(f"Voice Error: {e}")

        try:
            # Music Setup
            pygame.mixer.init()
            pygame.mixer.music.load("space_music.mp3") 
            pygame.mixer.music.set_volume(0.2)
            pygame.mixer.music.play(-1) 
            print("Music started!")
        except:
            print("Music file not found, skipping music.")

        # 2. Game State
        self.t = 0
        self.planets = []
        self.create_stars()
        
        # The Sun
        self.canvas.create_oval(self.width//2-50, self.height//2-50, 
                               self.width//2+50, self.height//2+50, 
                               fill="#FFA500", outline="") 
        self.sun = self.canvas.create_oval(self.width//2-35, self.height//2-35, 
                                          self.width//2+35, self.height//2+35, 
                                          fill="#FFD700", outline="#FFFFFF", width=2)

        # Planet Data
        planet_data = [
            ("Mercury", "#A5A5A5", 10, 80, 0.04),
            ("Venus",   "#E3BB76", 18, 120, 0.025),
            ("Earth",   "#2271B3", 20, 170, 0.018),
            ("Mars",    "#E27B58", 15, 220, 0.014),
            ("Jupiter", "#D39C7E", 45, 300, 0.008),
            ("Saturn",  "#C5AB6E", 38, 400, 0.006),
            ("Uranus",  "#BBE1E4", 28, 480, 0.004),
            ("Neptune", "#6081FF", 28, 550, 0.003),
        ]

        # for name, color, size, dist, speed in planet_data:
        #     ring_id = None
        #     moon_id = None
        #     land_id = None
        #     if name == "Saturn":
        #         ring_id = self.canvas.create_oval(0, 0, 0, 0, outline="#99855C", width=6)
        #     if name == "Earth":
        #         moon_id = self.canvas.create_oval(0, 0, 8, 8, fill="#DDDDDD", outline="white")
            
        #     obj = self.canvas.create_oval(0, 0, size*2, size*2, fill=color, outline="white", width=2)
        #     label = self.canvas.create_text(0, 0, text="", fill="white", font=("Comic Sans MS", 20, "bold"))
            
        #     self.planets.append({
        #         "id": obj, 
        #         "ring_id": ring_id,
        #         "moon_id": moon_id,
        #         "land_id": land_id,
        #         "label": label, 
        #         "name": name, 
        #         "dist": dist, 
        #         "angle": 0,
        #         "speed": speed, 
        #         "original_speed": speed,
        #         "base_size": size,
        #         "current_size": size
        #     })

        for name, color, size, dist, speed in planet_data:
            ring_id = None
            moon_id = None
            land_id = None

            # 1. Create the main Planet circle first
            obj = self.canvas.create_oval(0, 0, size*2, size*2, fill=color, outline="white", width=2)
            
            # 2. Create accessories AFTER the planet so they stay on top
            if name == "Saturn":
                ring_id = self.canvas.create_oval(0, 0, 0, 0, outline="#99855C", width=6)
            if name == "Earth":
                moon_id = self.canvas.create_oval(0, 0, 8, 8, fill="#DDDDDD", outline="white")
                # Bright green for the land
                land_id = self.canvas.create_oval(0, 0, 0, 0, fill="#32CD32", outline="")
            
            label = self.canvas.create_text(0, 0, text="", fill="white", font=("Comic Sans MS", 20, "bold"))
            
            self.planets.append({
                "id": obj, 
                "ring_id": ring_id,
                "moon_id": moon_id,
                "land_id": land_id,
                "label": label, 
                "name": name, 
                "dist": dist, 
                "angle": random.uniform(0, 6.28), # Spreads them out!
                "speed": speed,
                "original_speed": speed,
                "base_size": size,
                "current_size": size
            })

        self.last_mouse_time = time.time()
        self.comet_id = self.canvas.create_oval(-20, -20, 0, 0, fill="cyan", outline="white", width=2)
        self.comet_active = False
        self.comet_glow = self.canvas.create_oval(-25, -25, 5, 5, fill="#00FFFF", outline="", state='hidden')

        self.trail_particles = []
        self.rocket = self.canvas.create_text(0, 0, text="🚀", font=("Arial", 40))
        self.canvas.bind("<Motion>", self.move_rocket)
        self.canvas.bind("<Button-1>", self.click_planet)
        self.canvas.bind("<Button-3>", self.reset_speeds) # Right-click to reset
        # Optional: bind the 's' key as well
        self.root.bind("<s>", self.reset_speeds)
        self.update_game()

    def create_stars(self):
        self.star_ids = [] # Create a list to hold the stars
        for _ in range(150):
            x = random.randint(0, self.width)
            y = random.randint(0, self.height)
            # Save the ID of the star we just made
            s_id = self.canvas.create_oval(x, y, x+2, y+2, fill="white", outline="")
            self.star_ids.append(s_id)

    def move_rocket(self, event):
        self.canvas.coords(self.rocket, event.x, event.y)
        self.last_mouse_time = time.time()

    def reset_speeds(self, event):
        for p in self.planets:
            p["speed"] = p["original_speed"]
        print("Speeds reset to normal!")

    def speak_name(self, name):
        if self.last_spoken != name:
            self.last_spoken = name
            threading.Thread(target=self._run_speech, args=(name,), daemon=True).start()

    def _run_speech(self, name):
        # The Lock ensures only one voice runs at a time
        if not self.speech_lock.locked():
            with self.speech_lock:
                try:
                    self.engine.say(name)
                    self.engine.runAndWait()
                except:
                    pass

    def move_rocket(self, event):
        self.canvas.coords(self.rocket, event.x, event.y)
        self.last_mouse_time = time.time()
        
        # --- ADD THE DUST DROPPER ---
        # Create a tiny "glow" particle behind the rocket
        dot = self.canvas.create_oval(event.x-2, event.y-2, event.x+2, event.y+2, 
                                     fill="orange", outline="")
        # Store the particle ID and the time it was created
        self.trail_particles.append([dot, time.time()])

    def update_game(self):
        self.t += 1
        cx, cy = self.width // 2, self.height // 2
        now = time.time()
        
        # --- DUST FADE LOGIC ---
        # Look at the list and remove old particles
        new_trail = []
        for dot, spawn_time in self.trail_particles:
            if now - spawn_time > 0.5: # If it's older than half a second
                self.canvas.delete(dot)
            else:
                new_trail.append([dot, spawn_time])
        self.trail_particles = new_trail

        
        # 1. Get Rocket Position
        rocket_coords = self.canvas.coords(self.rocket)
        rx, ry = rocket_coords[0], rocket_coords[1]
        
        # 2. Twinkle Stars (Indented 8 spaces)
        random_star_id = self.star_ids[random.randint(0, 149)]
        current_color = random.choice(["yellow", "white", "#555555"])
        self.canvas.itemconfig(random_star_id, fill=current_color)

        # 3. Planet Loop (Indented 8 spaces)
        # for p in self.planets:
        #     p["angle"] += p["speed"] # The planet moves by its speed amount
        #     px = cx + p["dist"] * math.cos(p["angle"])
        #     py = cy + (p["dist"] * 0.6) * math.sin(p["angle"])

        #     if p["land_id"]:
        #         # We place the land slightly off-center from the Earth's middle
        #         # so it looks like it's "on" the planet
        #         lx = px + (r * 0.3) 
        #         ly = py - (r * 0.2)
        #         l_size = r * 0.5 # The land is half the size of the planet
        #         self.canvas.coords(p["land_id"], lx-l_size, ly-l_size, lx+l_size, ly+l_size)
        #         # Keep the land on top of the blue circle
        #         self.canvas.tag_raise(p["land_id"])

        for p in self.planets:
            # 1. Move by adding speed to angle (Independent of self.t)
            p["angle"] += p["speed"] 
            px = cx + p["dist"] * math.cos(p["angle"])
            py = cy + (p["dist"] * 0.6) * math.sin(p["angle"])
            
            # 2. Slow down logic
            if p["speed"] > p["original_speed"]:
                p["speed"] *= 0.92 # Quick slow down
                if p["speed"] < p["original_speed"] + 0.001:
                    p["speed"] = p["original_speed"]

            # 3. DRAW THE LAND (Earth)
            if p["land_id"]:
                r = p["current_size"]
                # Position the land on the 'face' of the earth
                lx, ly = px + (r*0.2), py - (r*0.2)
                l_r = r * 0.4
                self.canvas.coords(p["land_id"], lx-l_r, ly-l_r, lx+l_r, ly+l_r)
                # Keep it on top!
                self.canvas.tag_raise(p["land_id"])
            
            
            # Earth's Moon
            if p["moon_id"]:
                # The moon also needs to step forward, or just use p["angle"] * 5
                m_angle = p["angle"] * 5 
                mx = px + 40 * math.cos(m_angle)
                my = py + (40 * 0.6) * math.sin(m_angle)
                self.canvas.coords(p["moon_id"], mx-4, my-4, mx+4, my+4)

            # Planet Proximity (Detection)
            dist = math.sqrt((px - rx)**2 + (py - ry)**2)
            
            if dist < 80:
                p["current_size"] = p["base_size"] * 1.6
                self.canvas.itemconfig(p["label"], text=p["name"])
                self.canvas.coords(p["label"], px, py - p["current_size"] - 40)
                self.speak_name(p["name"])
            else:
                p["current_size"] = p["base_size"]
                self.canvas.itemconfig(p["label"], text="")
                if self.last_spoken == p["name"]:
                    self.last_spoken = None

            # Render Planet & Rings
            r = p["current_size"]
            if p["ring_id"]:
                self.canvas.coords(p["ring_id"], px-r*2.2, py-r*0.5, px+r*2.2, py+r*0.5)
            self.canvas.coords(p["id"], px-r, py-r, px+r, py+r)

        # # 4. COMET LOGIC (Indented 8 spaces - OUTSIDE the planet loop)
        # now = time.time()
        # if now - self.last_mouse_time > 3 and not self.comet_active:
        #     self.comet_active = True
        # #   self.canvas.coords(self.comet_id, self.width + 50, random.randint(50, self.height-50))
        #     self.canvas.coords(self.comet_id, -50, random.randint(100, self.height-100))
        #   # self.canvas.coords(self.comet_id, -50, random.randint(50, self.height-50))
        
        # # if self.comet_active:
        # #     self.canvas.move(self.comet_id, -15, 0) 
        # if self.comet_active:
        #     self.canvas.move(self.comet_id, 18, 2)
        #     coords = self.canvas.coords(self.comet_id)
        #     if coords[0] > self.width + 100:
        #         self.comet_active = False
        #         self.last_mouse_time = now - 2.0
        #     #    self.last_mouse_time = time.time()

        # --- BULLETPROOF COMET LOGIC ---
        now = time.time()
        
# --- DYNAMIC COMET/SHOOTING STAR LOGIC ---
        now = time.time()
        
        if now - self.last_mouse_time > 3 and not self.comet_active:
            self.comet_active = True
            
            # Pick a random side to start from (0 = Left, 1 = Right)
            side = random.randint(0, 1)
            spawn_y = random.randint(100, self.height - 100)
            
            # Randomize the color to make it exciting
            colors = ["#00FFFF", "#FF00FF", "#FFFF00", "#FFFFFF", "#00FF00"]
            chosen_color = random.choice(colors)
            self.canvas.itemconfig(self.comet_id, fill=chosen_color)
            
            if side == 0: # Start Left, move Right
                self.comet_speed = 20
                start_x = -50
            else: # Start Right, move Left
                self.comet_speed = -20
                start_x = self.width + 50
            
            # Snap to start position
            self.canvas.coords(self.comet_id, start_x, spawn_y, start_x + 15, spawn_y + 15)
        
        if self.comet_active:
            # Move horizontally based on the speed we set
            self.canvas.move(self.comet_id, self.comet_speed, 0) 
            
            # Check if it's off-screen (Left or Right)
            pos = self.canvas.coords(self.comet_id)
            if pos[0] > self.width + 100 or pos[0] < -100:
                self.comet_active = False
                self.last_mouse_time = now - 1.0 # Buffer so next one comes in 2s

        # 5. LOOP TIMER (Indented 8 spaces)
        self.root.after(20, self.update_game)

    def click_planet(self, event):
        for p in self.planets:
            coords = self.canvas.coords(p["id"])
            px, py = (coords[0] + coords[2])/2, (coords[1] + coords[3])/2
            dist = math.sqrt((px - event.x)**2 + (py - event.y)**2)
            
            if dist < 50:
                # Set speed to a high "Turbo" value
                p["speed"] = 0.5

if __name__ == "__main__":
    root = tk.Tk()
    if hasattr(root, 'attributes'):
        root.attributes('-zoomed', True)
    game = SpaceGame(root)
    root.mainloop()