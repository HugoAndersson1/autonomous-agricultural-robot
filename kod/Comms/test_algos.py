from PurePursuit import PurePursuit
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import math

def run_simulation():
    # 1. Önskad färdväg från CPP
    path_x = np.linspace(0, 100, 200)
    path_y = 15 * np.sin(path_x / 12.0)
    desired_pathway = np.vstack((path_x, path_y)).T

    # 2. Setup robot (Startar perfekt på banan denna gång)
    x, y, theta = 0.0, 0.0, math.atan2(15/12.0, 1) # Startar i linje med banans lutning
    v = 4.0                     
    dt = 0.1                    
    
    algo = PurePursuit(desired_pathway, x, y)

    # 3. Animation setup
    fig, ax = plt.subplots(figsize=(12, 6))
    
    ax.plot(desired_pathway[:,0], desired_pathway[:,1], 'r--', linewidth=2, label='Önskad färdväg (CPP)')
    actual_path_line, = ax.plot([], [], 'b-', linewidth=2, label='Faktisk färdväg')
    robot_dot, = ax.plot([], [], 'bo', markersize=8, label='Robot')
    target_dot, = ax.plot([], [], 'gx', markersize=8, label='Målpunkt')
    
    # För att rita ut var störningarna (knuffarna) sker
    dist_plot, = ax.plot([], [], 'ro', markersize=12, markerfacecolor='none', markeredgewidth=2, label='Störning (Knuff)')
    dist_x_hist, dist_y_hist = [], []
    actual_x_history, actual_y_history = [], []

    def update(frame):
        nonlocal x, y, theta
        
        # --- SIMULERA ATT ROBOTEN HAMNAR OFF-COURSE ---
        # Vid tre specifika frames förskjuter vi robotens position
        if frame == 40:
            y += 8.0              # Knuffas 8 meter uppåt
            theta -= math.pi/6    # Nosen vrids lite åt fel håll
            dist_x_hist.append(x); dist_y_hist.append(y)
            
        elif frame == 110:
            y -= 12.0             # Knuffas 12 meter nedåt
            theta += math.pi/4    # Nosen vrids kraftigt uppåt
            dist_x_hist.append(x); dist_y_hist.append(y)
            
        elif frame == 180:
            y += 9.0              # Knuffas 9 meter uppåt
            dist_x_hist.append(x); dist_y_hist.append(y)
        # ----------------------------------------------
        
        algo.x, algo.y = x, y
        delta, target = algo.calculate_steering(theta)
        
        # Kinematik - uppdaterar robotens verkliga position
        x += v * math.cos(theta) * dt
        y += v * math.sin(theta) * dt
        theta += (v / algo.L) * math.tan(delta) * dt
        
        actual_x_history.append(x)
        actual_y_history.append(y)

        # Uppdatera ritningen
        robot_dot.set_data([x], [y])
        target_dot.set_data([target[0]], [target[1]])
        actual_path_line.set_data(actual_x_history, actual_y_history)
        
        if dist_x_hist:
            dist_plot.set_data(dist_x_hist, dist_y_hist)
        
        error = algo.pathway_error()
        ax.set_title(f"Pure Pursuit: Reglerar 3 störningar | Avvikelse: {error:.2f} m")
        
        return robot_dot, target_dot, actual_path_line, dist_plot

    ax.set_xlim(-5, 105)
    ax.set_ylim(-25, 25)
    ax.legend(loc='lower right')
    ax.grid(True)

    print("Skapar GIF...")
    ani = animation.FuncAnimation(fig, update, frames=250, interval=40, blit=True)
    ani.save('pure_pursuit_3_disturbances.gif', writer='pillow')
    print("Klart! Öppna 'pure_pursuit_3_disturbances.gif'.")

if __name__ == "__main__":
    run_simulation()