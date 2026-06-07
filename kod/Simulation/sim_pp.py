import numpy as np
import matplotlib.pyplot as plt
import math
import os
import sys

# Se till att Python hittar din PurePursuit-fil
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from Reglering.PurePursuit import PurePursuit 

# 1. Initiera DIN klass
pp = PurePursuit(wheelbase=200, lookahead=300, k=1.0)


def simulate_step(x, y, theta, steer, speed, dt=0.1):
    new_x = x + speed * math.cos(theta + steer) * dt
    new_y = y + speed * math.sin(theta + steer) * dt
    # Vi simulerar att roboten faktiskt svänger baserat på styrkommandot
    new_theta = theta + (speed / 200) * math.tan(steer) * dt 
    return new_x, new_y, new_theta

# --- STARTVÄRDEN ---
robot_x, robot_y, robot_theta = 0.0, 0.0, (math.pi / 2)
history_x, history_y = [], []

print("Startar simulering med PurePursuit.py...")

# --- SIMULERINGSLOOP ---
# Vi kör 200 steg totalt för att se hur den följer hela banan
for _ in range(9700):
    # 2. Skapa R-matrisen så som din kod vill ha den: R[0][0]=cos, R[0][3]=sin
    # Detta motsvarar delta = atan2(sin, cos) i din fil
    #current_R = [[math.cos(robot_theta), 0, 0, math.sin(robot_theta)], [0, 0, 0, 0]]
    c = math.cos(robot_theta)
    s = math.sin(robot_theta)
    current_R = [c, -s, 0, s, c, 0, 0, 0, 1]
    try:
        # 3. Anropa DIN beräkning
        # Enligt din fil returnerar compute_steering (y_styr, x_styr, 0)
        res = pp.compute_steering(robot_x, robot_y, current_R)
        
        if res[0] == "DÖDA":
            print("Målet nått!")
            break
            
        x_cmd, y_cmd, _ = res

        # 4. Konvertera dina enhetsvektorer (sin/cos) tillbaka till en styrvinkel för simuleringen
        steer_to_sim = math.atan2(x_cmd, y_cmd)
        
        # 5. Uppdatera robotens position
        robot_x, robot_y, robot_theta = simulate_step(robot_x, robot_y, robot_theta, steer_to_sim, speed=100)
        
        history_x.append(robot_x)
        history_y.append(robot_y)
        
    except Exception as e:
        print(f"Fel i simuleringen: {e}")
        break

# Hämta path för att rita ut den
target_path = pp.cpp.get_path()
fig, ax = plt.subplots(figsize=(8, 8))
pp.cpp.plot_map(ax)
plt.show()

plt.figure(figsize=(10, 6))
plt.plot([p[0] for p in target_path], [p[1] for p in target_path], 'go--', label="Mål-stig (från CPP)")
plt.plot(history_x, history_y, 'r-', label="Robotens väg (din PP-logik)")
plt.legend()
plt.title("Simulering med din PurePursuit.py")
plt.axis("equal")
plt.show()