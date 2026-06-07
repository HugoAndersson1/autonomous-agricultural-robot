import math

from shapely.geometry import Point, Polygon

from Coverage_Path_Planning.cpp import CPP

#I full fart kör roboten gissningsvis 50mm per iteration

class Fertilization:
    def __init__(self, CPP):
        self.grid = {}
        self.cpp = CPP
        self.bom_length = 440
        self.compartments = 3
        self.grid_size = self.bom_length/(self.compartments)
        #self.led_amount = 24
        #self.led_spacing = self.bom_length/self.led_amount
        #self.led_spacing = self.bom_length // self.led_amount
        self.border_points = self.cpp.border_points.copy()
        self.halv_bom = self.bom_length / 2
        self.all_coords = []
        self.all_old_coords = []
        #self.step_size = self.led_spacing/2 # storleken / 3 på våra grids
        self.old_cells = [None] * self.compartments
        self.state = [0] * self.compartments
        self.make_grid(self.grid_size)

    def make_grid(self, grid_size=None):
        self.grid_size = grid_size if grid_size is not None else self.grid_size
        poly = Polygon(self.border_points)
        self.min_x, self.min_y, max_x, max_y = poly.bounds

        x = self.min_x
        while x <= max_x:
            y = self.min_y
            while y <= max_y:
                mitt_x = round(x + self.grid_size / 2, 2)
                mitt_y = round(y + self.grid_size / 2, 2)

                if poly.contains(Point(mitt_x, mitt_y)):
                    self.grid[(mitt_x, mitt_y)] = 0

                y += self.grid_size
            x += self.grid_size

    def make_local_coord(self, x, y, R):
        self.all_coords = []

        R01 = R[1]
        R04 = R[4]

        for i in range(self.compartments):
            local_x = self.halv_bom - (i + 0.5) * self.bom_length/self.compartments

            led_x = x + R01 * local_x
            led_y = y + R04 * local_x

            self.all_coords.append((led_x, led_y))

    def world_to_cell(self, led_x, led_y):
        col = math.floor((led_x - self.min_x) / self.grid_size)
        row = math.floor((led_y - self.min_y) / self.grid_size)
        mitt_x = round(self.min_x + col * self.grid_size + self.grid_size / 2, 2)
        mitt_y = round(self.min_y + row * self.grid_size + self.grid_size / 2, 2)
        return (mitt_x, mitt_y)

    def check_compartment(self, cell, i, headland):
    
        if self.old_cells[i] is None:
            self.old_cells[i] = cell

        if cell not in self.grid:
            return 0

        if not headland:
            if cell == self.old_cells[i]:
                return 2

            else:
                self.old_cells[i] = cell

                if self.grid[cell] == 0:
                    self.grid[cell] = 1
                    return 1

                return 0
        
        self.grid[cell] = 1
        return 1
            
    def compute_leds(self, x, y, R, index, headland):

        if index == 0 or index == 1 or index == "slut":
            return (0, 0, 0)
        elif headland:
            return (255, 255, 255)
        self.make_local_coord(x, y, R)

        for i in range(self.compartments):

            led_x, led_y = self.all_coords[i]
            cell = self.world_to_cell(led_x, led_y)

            check = self.check_compartment(cell, i, headland)

            if check == 0:
                self.state[i] = 0

            elif check == 1:
                self.state[i] = 255

        return (self.state[0], self.state[1], self.state[2])
        # om Return == 2 vill vi inte ändra staten på lamporna  

            
        
"""
class Fertilization:
    def __init__(self):
        self.grid = {}
        self.bom_length = 440
        self.led_amount = 24
        self.led_spacing = self.bom_length/self.led_amount
        #self.led_spacing = self.bom_length // self.led_amount
        self.cpp = CPP()
        self.border_points = self.cpp.border_points.copy()
        self.halv_bom = self.bom_length / 2
        self.all_coords = []
        self.all_old_coords = []
        self.step_size = self.led_spacing/2 # storleken / 3 på våra grids

        self.make_grid(self.led_spacing)

    def make_grid(self, grid_size=None):
        self.grid_size = grid_size if grid_size is not None else self.led_spacing
        poly = Polygon(self.border_points)
        self.min_x, self.min_y, max_x, max_y = poly.bounds

        x = self.min_x
        while x <= max_x:
            y = self.min_y
            while y <= max_y:
                mitt_x = round(x + self.grid_size / 2, 2)
                mitt_y = round(y + self.grid_size / 2, 2)

                if poly.contains(Point(mitt_x, mitt_y)):
                    self.grid[(mitt_x, mitt_y)] = 0

                y += self.grid_size
            x += self.grid_size

    def set_leds(self):
        byte3 = sum(self.led_states[i] << i for i in range(8))
        byte2 = sum(self.led_states[i + 8] << i for i in range(8))
        byte1 = sum(self.led_states[i + 16] << i for i in range(8))
        return byte3, byte2, byte1

    def make_local_coord(self, x, y, R):
        self.all_coords = []
        self.led_states = [0] * self.led_amount

        R01 = R[1]
        R04 = R[4]

        for i in range(self.led_amount):
            local_x = self.halv_bom - (i + 0.5) * self.led_spacing

            led_x = x + R01 * local_x
            led_y = y + R04 * local_x

            self.all_coords.append((led_x, led_y))

    def world_to_cell(self, led_x, led_y):
        col = math.floor((led_x - self.min_x) / self.grid_size)
        row = math.floor((led_y - self.min_y) / self.grid_size)
        mitt_x = round(self.min_x + col * self.grid_size + self.grid_size / 2, 2)
        mitt_y = round(self.min_y + row * self.grid_size + self.grid_size / 2, 2)
        return (mitt_x, mitt_y)

    def which_led_to_turn_on(self):
        for i, (led_x, led_y) in enumerate(self.all_coords):
            cell = self.world_to_cell(led_x, led_y)
            if cell not in self.grid:
                self.led_states[i] = 0
            elif self.grid[cell] >= 1:
                self.led_states[i] = 0
            else:
                self.led_states[i] = 1
                self.grid[cell] += 1


    def interpolate(self):

        if len(self.all_old_coords) != self.led_amount:
            return
        if self.all_old_coords == self.all_coords:
            return
        
        for i in range(self.led_amount):
            if self.led_states[i] == 1:
                old_x, old_y = self.all_old_coords[i]
                new_x, new_y = self.all_coords[i]
                distance = math.hypot(new_x - old_x, new_y - old_y)
                steps = max(1, math.ceil(distance / self.step_size))

                for j in range(1, steps):
                    t = j / steps # vi får värden från 0 -> 1 som vi skalar x och y differansen med

                    interpolate_x = old_x + (new_x - old_x) * t
                    interpolate_y = old_y + (new_y - old_y) * t

                    #returnerar vilken cell som lampar ligger i 
                    cell = self.world_to_cell(interpolate_x, interpolate_y)
                    if cell in self.grid:
                        self.grid[cell] += 1
            

    def update(self, x, y, R):
        self.all_old_coords = self.all_coords.copy()
        self.make_local_coord(x, y, R)
        
        self.which_led_to_turn_on()    # sätt led_states först
        
        #if self.all_old_coords:
            #self.interpolate()         # interpolera med korrekta led_states
        
        return self.set_leds()

"""