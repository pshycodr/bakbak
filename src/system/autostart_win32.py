RUN_REGISTRY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_VALUE_NAME = "BakBak"


def sync_autostart_win32(exec_command: str, *, is_enabled: bool) -> None:
    import winreg

    access = winreg.KEY_SET_VALUE
    if is_enabled:
        with winreg.CreateKeyEx(
            winreg.HKEY_CURRENT_USER, RUN_REGISTRY_PATH, 0, access
        ) as key:
            winreg.SetValueEx(key, APP_VALUE_NAME, 0, winreg.REG_SZ, exec_command)
        return

    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_REGISTRY_PATH, 0, access
        ) as key:
            winreg.DeleteValue(key, APP_VALUE_NAME)
    except FileNotFoundError:
        pass
