import tkinter as tk
import math
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from matplotlib.patches import Polygon
import json
from matplotlib.collections import PatchCollection
from shapely.geometry import Polygon as ShapelyPoly
from shapely.ops import unary_union
from matplotlib.path import Path
from matplotlib.collections import PolyCollection

class MapPanel:
    def __init__(self, parent, master_logic, cpp_instance):
        self.parent = parent
        self.master = master_logic
        self.cpp = cpp_instance

        self.set_up_map()
        # Initiera rit-objekt
        self.path_line, = self.ax.plot([], [], 'b-', label="Robotens stig")
        self.robot_marker, = self.ax.plot([], [], 'ro', label="Robot")
        self.lookahead_dot, = self.ax.plot([], [], 'o', color='orange', markersize=8, label="Sikte")
        self.sight_line, = self.ax.plot([], [], '--', color='black', linewidth=1, alpha=0.6)
        self.fertilizer_patches = []
        self.fertilizer_collection = PolyCollection([], facecolor='green', alpha=0.5, edgecolor='none', zorder=10)
        self.ax.add_collection(self.fertilizer_collection)
        self.canvas.draw()

        self.ax.legend(loc='upper right', fontsize='small')

    def set_up_map(self):
        self.map_frame = tk.LabelFrame(
            self.parent,
            text="Karta (Matplotlib)",
            font=("Arial", 12, "bold")
        )
        self.map_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))

        # 1. Skapa Figure och Canvas EN gång
        self.fig = Figure(figsize=(12, 8), dpi=100)
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.map_frame)
        
        # 2. Skapa Axeln och spara referensen
        self.ax = self.fig.add_subplot(111)
        
        # 3. RITA ALLT (Här skapas alla linjer/markers)
        self.draw_map()           # Rita banan från CPP
        #self.init_plot_objects()   # Skapa path_line, robot_marker, fertilizer_collection, etc.

        # 4. Inställningar
        self.ax.set_aspect('equal')
        self.ax.grid(True)
        
        # 5. Packa och rendera
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        self.fig.tight_layout()

    def draw_map(self):
        self.ax.clear()
        if self.cpp:
            self.cpp.plot(self.ax)
        #self.canvas.draw()
    
    def load_and_draw_map(self, filename):
        try:
            with open(filename, "r") as f:
                data = json.load(f)
            self.draw_boundary(data)
            print(f"Karta inladdad: {len(data)} punkter ritade.")

        except FileNotFoundError:
            self.master.show_notification(f"Filfel: Kunde inte hitta {filename}")
        except json.JSONDecodeError:
            self.master.show_notification("Datafel: JSON-filen är trasig eller felformaterad.") 
        return

    def draw_boundary(self, boundary_data):
        max_x = max(p["x"] for p in boundary_data)
        max_y = max(p["y"] for p in boundary_data)

        self.scale = 700 / max(max_x, max_y)
        padding = 50

        pixel_coords = []
        for p in boundary_data:
            px = padding + (p["x"] * self.scale)
            py = 750 - (p["y"] * self.scale)
            pixel_coords.append(px)
            pixel_coords.append(py)

        self.canvas.create_polygon(
            pixel_coords,
            outline="black",
            fill="#f0f0f0",
            width=3,
            smooth=True,
        )
    
    def update_robot_path(self, x, y, pp_data=None):
        #print("update_robot_path\n")
        if self.master.previous_data:
            xs = [p[0] for p in self.master.previous_data]
            ys = [p[1] for p in self.master.previous_data]
            self.path_line.set_data(xs, ys)
        
        self.robot_marker.set_data([x], [y])
        self.draw_lookahead_vector(x,y,pp_data)
        #self.robot_marker.set_color(color="Red")
        self.ax.relim()
        self.ax.autoscale_view()
        #self.canvas.draw()

    def draw_lookahead_vector(self,x,y,pp_data=None):
        if pp_data and len(pp_data) >= 2:
            px = pp_data[0] if pp_data[0] is not None else 0
            py = pp_data[1] if pp_data[1] is not None else 0
        
        # Om vi faktiskt har en giltig lookahead-punkt (inte 0,0)
        if px != 0 or py != 0:
            self.lookahead_dot.set_data([px], [py])
            self.sight_line.set_data([x, px], [y, py])
        else:
            self.lookahead_dot.set_data([], [])
            self.sight_line.set_data([], [])

    def draw_gödsel(self, x, y, R, BOM):
        """
        fullbom = (BOM[0] << 16) | (BOM[1] << 8) | BOM[2]
        segments = self.get_segments(fullbom)
        
        if not segments or len(self.master.previous_data) < 2:
            return

        lamp_width = 20 #2cm
        old_x, old_y, old_R = self.master.previous_data[-2]

        # R[0] och R[1] är riktningen framåt (nosens riktning)

        # RIKTNING LÄNGS BOMMEN:
        # x-komponent = -R[1]  (motsvarar cos(theta + pi/2))
        # y-komponent =  R[0]  (motsvarar sin(theta + pi/2))

        for start_idx, end_idx in segments:

            d_left = (start_idx - 12) * lamp_width  #venster offset för ett segment
            d_right = (end_idx - 11) * lamp_width #höger offset för ett segment               
            
            p1 = [round(old_x + d_left * (-old_R[1]),2), round(old_y + d_left * old_R[0],2)]
            p2 = [round(old_x + d_right * (-old_R[1]),2), round(old_y + d_right * old_R[0],2)]

            # Hörnen för nya positionen
            p3 = [round(x + d_right * (-R[1]),2), round(y + d_right * R[0],2)]
            p4 = [round(x + d_left * (-R[1]),2),  round(y + d_left * R[0],2)]

            corners = [p1,p2,p3,p4]
            self.fertilizer_patches.append(corners)
            poly = Polygon(corners, closed=True, facecolor='green', alpha=0.5, edgecolor='none', zorder=10)
            #print("hörn",corners)
            
        self.fertilizer_collection.set_verts(self.fertilizer_patches)
    """
        fullbom = (BOM[0] << 16) | (BOM[1] << 8) | BOM[2]
        
        if not hasattr(self, 'active_segments'):
            self.active_segments = {}
            self.segment_start_pos = {} # För att mäta längd

        # --- 1. KOLLA TOLERANS (DRIFT) ---
        should_close = False
        
        if hasattr(self, 'last_R'):
            # Dot product mellan nuvarande nos och förra nosen
            # 0.9995 motsvarar ca 1.8 graders ändring
            dot = R[0]*self.last_R[0] + R[1]*self.last_R[1]
            
            if dot < 0.9995 or fullbom != self.last_fullbom:
                should_close = True
                
            # Kolla om segmentet blivit för långt (t.ex. 1000mm / 1m)
            for seg_id in self.segment_start_pos:
                s_pos = self.segment_start_pos[seg_id]
                dist = math.sqrt((x - s_pos[0])**2 + (y - s_pos[1])**2)
                if dist > 1000: 
                    should_close = True

        if should_close:
            self.close_active_segments()

        if fullbom == 0:
            return

        # --- 2. SKAPA/UPPDATERA ---
        vx, vy = -R[1], R[0]
        segments = self.get_segments(fullbom)
        
        for start_idx, end_idx in segments:
            seg_id = (start_idx, end_idx)
            d_left = (start_idx - 12) * 20
            d_right = (end_idx - 11) * 20
            
            p3 = [x + d_right * vx, y + d_right * vy]
            p4 = [x + d_left * vx, y + d_left * vy]

            if seg_id not in self.active_segments:
                # Starta nytt segment från förra kända punkten
                old_x, old_y, old_R = self.master.previous_data[-2]
                p1 = [old_x + d_left * (-old_R[1]), old_y + d_left * old_R[0]]
                p2 = [old_x + d_right * (-old_R[1]), old_y + d_right * old_R[0]]
                self.active_segments[seg_id] = [p1, p2, p3, p4]
                self.segment_start_pos[seg_id] = (x, y)
            else:
                # "Sträck ut" segmentet till nuvarande position
                self.active_segments[seg_id][2] = p3
                self.active_segments[seg_id][3] = p4

        # --- 3. RENDERING ---
        # Rita de gamla sparade + de pågående (fusa inte permanent än)
        current_verts = self.fertilizer_patches + list(self.active_segments.values())
        self.fertilizer_collection.set_verts(current_verts)

        self.last_R = R
        self.last_fullbom = fullbom

    def close_active_segments(self):
        if hasattr(self, 'active_segments'):
            for seg in self.active_segments.values():
                self.fertilizer_patches.append(seg)
            self.active_segments = {}
            self.segment_start_pos = {}

    def get_segments(self, full_bom):
        segments = []
        start_index = None
        
        for i in range(24):
            # Kolla om bit i är tänd (vi kollar från vänster till höger eller tvärtom)
            is_active = (full_bom >> (23 - i)) & 1
            
            if is_active and start_index is None:
                # Segment börjar
                start_index = i
            elif not is_active and start_index is not None:
                # Segment slutar
                segments.append((start_index, i - 1))
                start_index = None
                
        # Om sista biten var tänd, stäng segmentet
        if start_index is not None:
            segments.append((start_index, 23))
            
        return segments
    
    def update_fertilized_area(self):
        if not self.fertilizer_patches:
            return
        
        try:
            polys = []
            for p in self.fertilizer_patches:
                poly = ShapelyPoly(p)
                
                # 1. Kontrollera om polygonen är giltig
                if not poly.is_valid:
                    # .buffer(0) försöker laga geometrin (t.ex. själv-intersektioner)
                    poly = poly.buffer(0)
                
                # Lägg bara till om den faktiskt har en area och är giltig nu
                if not poly.is_empty:
                    polys.append(poly)

            if not polys:
                return

            # 2. Utför unionen. Om det ändå skiter sig, fånga felet.
            union_poly = unary_union(polys)
            
            # 3. Beräkna och uppdatera som vanligt
            total_field_area = self.cpp.polygon.area
            covered_area = union_poly.area
            covered_pct = (covered_area / total_field_area) * 100
            
            self.master.robot_data["Gödslat"].set(f"{covered_pct:.1f}%")
            
            # Beräkna överlapp (Summan av alla - unionen)
            total_sum = sum(p.area for p in polys)
            overlap_pct = ((total_sum - covered_area) / total_field_area) * 100
            self.master.robot_data["Dubbelgödslat"].set(f"{overlap_pct:.1f}%")

        except Exception as e:
            print(f"Kunde inte beräkna area pga geometri-fel: {e}")

        """
        total_field_area = self.cpp.polygon.area
        if total_field_area <= 0:
            return
        
        polys = [ShapelyPoly(p) for p in self.fertilizer_patches]

        #Beräkna täckt yta (union tar bort överlapp)
        union_poly = unary_union(polys)
        covered_area = union_poly.area

        #Beräkna överlapp
        total_sum_area = sum(p.area for p in polys)
        overlap_area = max(0, total_sum_area - covered_area)

        # Räkna ut procent
        covered_pct = (covered_area / total_field_area) * 100
        double_pct = (overlap_area / total_field_area) * 100

        # 6. Uppdatera den delade datan (detta ändrar texten i StatusPanel automatiskt)
        self.master.robot_data["Gödslat"].set(f"{covered_pct:.1f}%")
        self.master.robot_data["Dubbelgödslat"].set(f"{double_pct:.1f}%")
        """