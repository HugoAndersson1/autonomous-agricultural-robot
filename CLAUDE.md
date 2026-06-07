# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Swedish-language agricultural robotics project — an autonomous robot that navigates fields and distributes fertilizer. Source code lives under `kod/`; everything else is project documentation (reports, specs, plans) in Swedish.

## Commands

**Lint Python code:**
```bash
ruff check kod/
ruff format kod/
```

**Run tests:**
```bash
python -m pytest kod/Reglering/test_bana.py
python -m pytest kod/Reglering/test_lidar.py
python -m pytest kod/Reglering/test_algos.py
```

**Run the robot (on Raspberry Pi):**
```bash
python kod/Comms/robot_main.py
```

**Run the control GUI (on a separate PC):**
```bash
python kod/Comms/gränssnitt.py
```

**C/AVR firmware** is compiled with avr-gcc targeting ATmega328P/256P. Source is in `kod/Styrmodul/` and `kod/sensormodul/`.

## Code Style

Configured in `pyproject.toml`: Python 3.10+, Ruff linter, 88-char line length, 4-space indentation.

## Architecture

The system has two microcontrollers and a Raspberry Pi:

- **ATmega Control** (`kod/Styrmodul/styrmodulkod.c`) — receives steering commands over UART, drives motors via PWM and direction pins.
- **ATmega Sensor** (`kod/sensormodul/main.c`) — reads quadrature encoders + gyro, sends raw counts over UART.
- **Raspberry Pi** (`kod/Comms/robot_main.py`) — runs the main control loop, hosts all Python logic.

### Threading in robot_main.py

Four concurrent threads:
| Thread | Role |
|---|---|
| `PC_RPI_main` | TCP/IP server, receives JSON commands from the GUI into `PC_queue` |
| `send_drive_cmd_to_ATmega` | Drains `PC_queue`, serializes commands to the control ATmega over UART |
| `position_R_loop` | Runs at ~30 Hz, updates global position from QTM vision |
| main thread | Runs Pure Pursuit control loop (autonomous mode) |

### Positioning: Vision + Sensor Fusion

`kod/Reglering/Visionen_to_Pi.py` connects asynchronously to a **Qualisys QTM** optical motion capture system and provides `(x, y, R)` — position and rotation matrix.

When vision is unavailable, `kod/Comms/position.py` fuses encoder odometry and gyro into a fallback estimate. The fusion weights gyro at ~80%.

### Path Planning & Control

`kod/Reglering/cpp.py` (Circular Path Planner) loads a boundary from `kod/Reglering/bana.json` and generates ordered waypoints.

`kod/Reglering/PurePursuit.py` implements the Pure Pursuit steering algorithm — given the robot's current pose and the next lookahead waypoint, it computes a steering angle sent to the control ATmega.

### LIDAR

`kod/Reglering/lidar_processor.py` integrates an RPLIDAR A2 for obstacle detection. It scans, clusters point clouds, and identifies obstacles in the robot's path.

### GUI

`kod/Comms/gränssnitt.py` is a Tkinter application that connects to the Pi over TCP. It provides:
- Manual joystick control (keyboard → JSON → Pi)
- Real-time map with robot position and path
- Sensor telemetry display

### Key External Dependencies

- `qtm` — Qualisys motion capture SDK
- `rplidar` — LIDAR driver
- `pyserial` — UART to ATmega boards
- `matplotlib`, `tkinter` — GUI visualization
- `numpy`, `pandas`, `sklearn` — path/sensor math
