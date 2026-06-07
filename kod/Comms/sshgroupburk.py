import platform
import subprocess

def start_up():
    user = "groupburk1"
    ip = "192.168.0.125"
    script_path = "home/groupburk1/Desktop/docs/kod/Comms/robot_main.py"

    ssh_command = f"ssh {user}@{ip} 'python3 {script_path}; exec bash'"

    try:
        system = platform.system()

        if system == "Darwin":
            script = f'tell application "Terminal" to do script "{ssh_command}"'
            subprocess.run(["osascript", "-e", script])
        elif system == "Windows":
            subprocess.run(["cmd.exe", "/c", "start", "cmd.exe", "/k", ssh_command])
        elif system == "Linux":
            subprocess.run(["x-terminal-emulator", "-e", ssh_command])
        else:
            print(f"Okänt operativsystem: {system}")

    except Exception as e:
        print(f"Kunde inte starta session: {e}")

if __name__ == "__main__":
    start_up()