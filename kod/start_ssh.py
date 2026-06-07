import platform
import subprocess


def start_up():
    user = "groupburk1"
    ip = ["192.168.2.227", "102.166.1.155"]

    try:

        for ip_address in ip:
            ssh_command = f"ssh {user}@{ip_address}"
            system = platform.system()
    except Exception as e:
        print(f"Kunde inte skapa SSH-kommandot: {e}")
        return

    try:
        if system == "Darwin":  # macOS
            script = f'tell application "Terminal" to do script "{ssh_command}"'
            subprocess.run(["osascript", "-e", script])

        elif system == "Windows":
            # 'start' öppnar ett nytt fönster i Windows
            subprocess.run(["cmd.exe", "/c", "start", "cmd.exe", "/k", ssh_command])

        elif system == "Linux":
            # Linux är klurigt eftersom olika distros har olika terminaler.
            # x-terminal-emulator är en vanlig standard.
            subprocess.run(["x-terminal-emulator", "-e", ssh_command])

        else:
            print(f"Okänt operativsystem: {system}")

    except Exception as e:
        print(f"Kunde inte starta sessionen: {e}")


if __name__ == "__main__":
    start_up()
