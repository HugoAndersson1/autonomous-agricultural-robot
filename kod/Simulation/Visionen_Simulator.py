import numpy as np

class PathSimulator:
    def __init__(self, num_points=1000):
        self.points = []  # Lista för (x, y)
        self.r_matrices = []  # Lista för R-matriser
        self.generate_path(num_points)
        self.index = 0

    def generate_path(self, num_points):
        # Skapa en tidsaxel/stegaxel
        t = np.linspace(0, 4000 * np.pi, num_points)
        
        for i in range(num_points):
            # 1. Beräkna x och y (sinuskurva längs x-axeln)
            x = float(t[i])
            y = float(1000*np.sin(t[i]))
            self.points.append((x, y))
            
            # 2. Beräkna riktningen (vinkeln på kurvan)
            # Derivatan av sin(t) är cos(t), vilket ger oss riktningsvektorn
            angle = np.arctan2(np.cos(t[i]), 1.0)
            
            # 3. Skapa en 3x3 rotationsmatris (för 2D-rotation kring Z-axeln)
            # En 3x3 matris krävs ofta av standardbibliotek även för 2D
            c, s = np.cos(angle), np.sin(angle)
            
            # R-matris som en tuple med 9 element (flattened 3x3)
            # [r11, r12, r13, r21, r22, r23, r31, r32, r33]
            r_tuple = (
                float(c), float(-s), 0.0,
                float(s), float(c),  0.0,
                0.0,      0.0,       1.0
            )
            
            # Lägg till i listan som begärt: en lista med ett element (tuplen)
            self.r_matrices.append([r_tuple])

    def get_data(self):
        """Hämtar specifika värden för att simulera nätverkspaket."""
        if self.index < len(self.points):
            x, y = self.points[self.index]
            r_list = self.r_matrices[self.index]

            self.points.pop()
            self.r_matrices.pop()
            self.index + 1
            # Vinkeln kan extraheras från R-matrisen vid behov i GUI:t
            self.index = self.index +1
            return x, y, r_list
        return None