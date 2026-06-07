import socket
import threading
import time
from queue import Queue
import subprocess
import serial
import math

class SensorEstimation():
    def __init__(self):
        self.theta = 0
        self.x_position = 0
        self.y_position = 0

    def update_values(self, tid, data_L, data_R, gyro_raw):

        self.tid = tid.replace("\x00", "").strip()
        self.data_L = data_L.replace("\x00", "").strip()
        self.data_R = data_R.replace("\x00", "").strip()
        self.gyro_raw = gyro_raw.replace("\x00", "").strip()
        if self.data_L and self.data_R and self.gyro_raw:
            self.update_robot_position()
        else:
            print("Tomt paket ignorerat")

    def calculate_robot_rotation(self):
        OMEGA_BIAS = 14676
        OMEGA_SCALE = 1 / 6.6

        dw = (int(self.gyro_raw) - OMEGA_BIAS) * OMEGA_SCALE
        dtheta = dw * (1 / 10) * (math.pi / 180)
        return dtheta
    
    def calculate_encoder_rotation(self, wheel_base_mm):
        # dist i mm för hålla det konsekvent
        dist_L = float(self.data_L) * (1e-3)
        dist_R = float(self.data_R) * (1e-3)
        # vridning i radianer
        dtheta_encoders = (dist_R - dist_L) / wheel_base_mm
        return dtheta_encoders
    
    def get_fused_rotation(self):
        # 1. Hämta vinkeländring från gyro (radianer)
        dtheta_gyro = self.calculate_robot_rotation()
        
        # 2. Hämta vinkeländring från encoders (radianer)
        dtheta_encoders = self.calculate_encoder_rotation(135)        
        # 3. Fusion (Vägt medelvärde)
        #litar mer på gyrot så viktar den mer
        dtheta_fused = (0.8 * dtheta_gyro) + (0.2 * dtheta_encoders)

        return dtheta_fused
    
    def calculate_robot_distance(self):
        avg_dist = (self.data_L + self.data_R) / 2 # = Medelvärde i mikrometer
        #10**-3 (eller / 1000) = Konverterar mikrometer till millimeter

        #se över denna, fortfarande fel enhet??
        distance_mm = avg_dist *  (10**-3)
        return distance_mm
    
    def calculate_robot_distance(self):

        try:
            clean_L = self.data_L.replace("\x00", "").strip()
            clean_R = self.data_R.replace("\x00", "").strip()
            avg_dist = (int(clean_L) + int(clean_R)) / 2 # = Medelvärde i mikrometer
            distance_mm = avg_dist *  (10**-3)
            return distance_mm
        except ValueError as e:
            #print(f"Ogiltigt data_L='{self.data_L}' data_R='{self.data_R}': {e}")
            return 0.0

    def update_robot_position(self):
        #sträcka i mm
        distance = self.calculate_robot_distance()
        #print("klarar calculate_robot_distance ")

        #vinkeländring radianer
        dtheta = self.get_fused_rotation()

        #hämtar den fusade theta
        # Vi använder (theta + dtheta/2) för att få en jämnare kurva
        dx = distance * math.cos(self.theta + dtheta / 2)
        dy = distance * math.sin(self.theta + dtheta / 2)

        self.theta += dtheta
        self.x_position += dx
        self.y_position += dy

        # Normalisera theta så den håller sig mellan -pi och pi
        self.theta = (self.theta + math.pi) % (2 * math.pi) - math.pi
        self.update_R_matrix()
        #print("klarar update_R_matrix ")
        return self.x_position, self.y_position, self.theta
    
    def update_R_matrix(self):
        # Uppdaterar den interna matrisen baserat på aktuell theta
        self.R = [
            [math.cos(self.theta), -math.sin(self.theta)],
            [math.sin(self.theta), math.cos(self.theta)],
        ]

    def get_robot_position(self):
        # Returnerar koordinater och den aktuella rotationsmatrisen
        return self.x_position, self.y_position, self.R
