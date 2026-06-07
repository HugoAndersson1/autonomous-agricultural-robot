import math

import numpy as np

# import numpy as np


class PurePursuit:

    def __init__(self, wheelbase, lookahead, k, CPP):
        self.cpp = CPP
        self.wheelbase = wheelbase  # WB
        self.Ld = lookahead  # Lfc – bas-lookahead
        self.k = k  # look forward gain (skalerar Ld med hastighet, ej använt än)
        self.index = None  # nearest point index, None = ej initierad
        self.px = None
        self.py = None
        self.alpha = None
        self.delta = None
        self.headland = True

        path = self.cpp.get_path()
        #print(path)


    """
    # Hitta lookahead point
    def find_lookahead_point(self, x, y):
        path = self.cpp.get_path()

        # Initiera nearest index första gången (från referenskoden: "only first time")
        if self.index is None:
            px, py = path[0]
            self.index = 0
            return px, py

        # Avancera nearest index så länge nästa punkt är närmare (från referenskoden)
        dist_this = math.hypot(path[self.index][0] - x, path[self.index][1] - y)

        if dist_this < self.Ld:
            for i in range(self.index, len(path)):
                dist = math.hypot(path[i][0] - x, path[i][1] - y)
                if dist > self.Ld:
                    self.index = i
                    return path[i]

        return path[self.index]
        """

    def find_lookahead_point(self, x, y):
        path = self.cpp.get_path()
        # path = [(0,0), (2000, 0), (2000, 2000), (0,0), (2000, 0), (2000, 2000), (0,0), (2000, 0), (2000, 2000)]
        if self.index is None:
            self.index = 0

        # Avancera index tills vi hittar en punkt på lookahead-avstånd
        while self.index <= len(path) - 1:
            print("Här kommer path[index]: ", path[self.index])
            if path[self.index] == (-999999, -999999):
                print("Kommer in i flagga")
                self.headland = False
                self.index += 1
                continue
            try:
                dist = math.hypot(path[self.index][0] - x, path[self.index][1] - y)
                if dist >= self.Ld:
                    print("Här kommer self.headland: ", self.headland)
                    self.px, self.py = path[self.index] # för visualisering GUI
                    return path[self.index], path[self.index + 1], self.index, self.headland
                self.index += 1  # punkten är för nära, gå vidare till nästa
            except IndexError:
                return path[self.index], path[0], self.index, self.headland

        # Nådde slutet
        self.px,self.py = path[0] #för visualisering GUI
        return path[0], path[0], "slut", self.headland

    def compute_steering(self, x, y, R):

        k = 0.1  # exempelvis, högre k dämpar svängning

        (p1x, p1y), (p2x, p2y), index_or_slut, headland = self.find_lookahead_point(x, y)
        # print("lookaheads:", p1x, p1y, p2x, p2y)
        dx = p1x - x
        dy = p1y - y
        ddx = p1x - p2x
        ddy = p1y - p2y

        #print("Här kommer look-aheads: dx, dy, ddx, ddy:", dx, dy, ddx, ddy)

        lateral = R[3] * dx + R[4] * dy
        forward = R[0] * dx + R[1] * dy

        # lade till detta för visualisering
        # lateral = R[0]*dx + R[3]*dy  # byt kolumn
        # forward = R[1]*dx + R[4]*dy

        L = math.sqrt(dx**2 + dy**2)

        # Normera dx, dy
        dx_n = dx / L
        dy_n = dy / L

        # Normera ddx, ddy
        L2 = math.hypot(ddx, ddy)
        if ddx == 0 and ddy == 0:
            ddx_n = 0
            ddy_n = 0
        else:
            ddx_n = ddx / L2
            ddy_n = ddy / L2

        if L < 150:  # inom 150mm från målet
            return 0, 0, index_or_slut, headland

        if forward < 200:  # för att utnyttja svängradie

            if lateral < 0:
                return 60, 188, index_or_slut, headland
            else:
                return 188, 60, index_or_slut, headland
        
        else:
            # print("Nu ska vi ta dot")
            dot = abs(np.dot((dx_n, dy_n), (ddx_n, ddy_n)))
            # print("DOT:", dot)
            # hjulbas skalas linjärt med avstånd till punkten
            hjulbas = 300 + (1200 - 300) * min(L / 2000, 1.0)
            v_max = max(60, 127 * dot)
            # L=0    → hjulbas=300
            # L=1000 → hjulbas=750
            # L=2000 → hjulbas=1200

            if abs(lateral) < 1 and forward > 0:
                return v_max, v_max, index_or_slut, headland # kör rakt framåt
            
            R_kurva = (L**2) / (2 * lateral)

            omega = v_max / R_kurva

            v = v_max / (1 + k * abs(omega))  # långsammare när omega är stor

            v_right = v + omega * hjulbas / 2
            v_left = v - omega * hjulbas / 2

            max_val = max(abs(v_right), abs(v_left))
            if max_val > v_max:
                v_right = (v_right / max_val) * v_max
                v_left = (v_left / max_val) * v_max

            v_right = max(0.0, v_right)
            v_left = max(0.0, v_left)

            return v_right, v_left, index_or_slut, headland
    
    def return_data(self):
        return self.px, self.py
