import os
import re
import time
import sys
from datetime import datetime

if sys.platform == 'win32':
    try:
        import winreg
    except ImportError:
        winreg = None
else:
    winreg = None


def get_steam_path():
    if sys.platform == 'win32':
        if winreg:
            try:
                hkey = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam")
                steam_path, _ = winreg.QueryValueEx(hkey, "SteamPath")
                winreg.CloseKey(hkey)
                return os.path.normpath(steam_path)
            except Exception:
                return r"C:\Program Files (x86)\Steam"
        return r"C:\Program Files (x86)\Steam"

    elif sys.platform == 'darwin':
        return os.path.expanduser("~/Library/Application Support/Steam")

    else:
        linux_paths = [
            os.path.expanduser("~/.steam/steam"),
            os.path.expanduser("~/.local/share/Steam")
        ]
        for path in linux_paths:
            if os.path.exists(path):
                return path
        return linux_paths[0]


def get_game_name(steam_path, app_id):
    if not app_id:
        return "Неизвестная игра"

    steamapps_path = os.path.join(steam_path, "steamapps")
    manifest_file = os.path.join(steamapps_path, f"appmanifest_{app_id}.acf")

    if os.path.exists(manifest_file):
        try:
            with open(manifest_file, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                match = re.search(r'"name"\s+"([^"]+)"', content)
                if match:
                    return match.group(1)
        except Exception:
            pass

    return f"AppID {app_id}"


def monitor_steam_downloads(duration_minutes=5):
    steam_path = get_steam_path()
    log_file_path = os.path.join(steam_path, "logs", "content_log.txt")

    print(f"--- Мониторинг Steam запущен ({sys.platform}) ---")
    print(f"Путь к Steam: {steam_path}")
    print(f"Лог-файл: {log_file_path}")

    if not os.path.exists(log_file_path):
        print(f"Внимание: Файл лога не найден по указанному пути.")
        print(f"Убедитесь, что Steam запущен и путь корректен.")

    print(f"Период мониторинга: {duration_minutes} минут\n")

    last_pos = 0
    if os.path.exists(log_file_path):
        last_pos = os.path.getsize(log_file_path)

    start_time = time.time()
    end_time = start_time + (duration_minutes * 60)

    current_app_id = None
    interval = 60

    while time.time() < end_time:
        found_new_data = False
        if os.path.exists(log_file_path):
            with open(log_file_path, 'r', encoding='utf-8', errors='ignore') as f:
                if os.path.getsize(log_file_path) < last_pos:
                    last_pos = 0

                f.seek(last_pos)
                lines = f.readlines()
                last_pos = f.tell()

                latest_speed = None
                latest_unit = None

                for line in lines:
                    appid_match = re.search(r'AppID (\d+)', line)
                    if appid_match:
                        current_app_id = appid_match.group(1)

                    speed_match = re.search(r'Current download rate: ([\d.]+) (Mbps|Kbps|B/s)', line)
                    if speed_match:
                        latest_speed = speed_match.group(1)
                        latest_unit = speed_match.group(2)
                        found_new_data = True

                if found_new_data:
                    game_name = get_game_name(steam_path, current_app_id)
                    timestamp = datetime.now().strftime("%H:%M:%S")
                    status = "Загрузка..." if float(latest_speed) > 0 else "Пауза"
                    print(
                        f"[{timestamp}] Игра: {game_name} | Скорость: {latest_speed} {latest_unit} | Статус: {status}",
                        flush=True)

        if not found_new_data:
            timestamp = datetime.now().strftime("%H:%M:%S")
            if current_app_id:
                game_name = get_game_name(steam_path, current_app_id)
                print(f"[{timestamp}] Игра: {game_name} | Скорость: 0 Mbps | Статус: Пауза/Ожидание", flush=True)
            else:
                print(f"[{timestamp}] Активных загрузок не обнаружено.", flush=True)

        time.sleep(interval)

    print(f"\nМониторинг завершен.")


if __name__ == "__main__":
    try:
        monitor_steam_downloads(5)
    except KeyboardInterrupt:
        print("\nМониторинг остановлен пользователем.")
