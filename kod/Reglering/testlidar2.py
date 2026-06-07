from Reglering.testlidar2 import RPLidar

lidar = RPLidar("/dev/ttyUSB0")
info = lidar.get_info()
print(info)

for scan in lidar.iter_scans():
    print(scan)
    break
lidar.stop()
lidar.disconnect()
