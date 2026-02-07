import subprocess
import time
from pathlib import Path
from typing import Optional


class AndroidTVADB:
    def __init__(self, serial: str, adb_path: str = "adb"):
        self.serial = serial
        self.adb_path = adb_path

    def _run(self, *args: str, timeout: int = 15, check: bool = True) -> str:
        cmd = [self.adb_path, "-s", self.serial, *args]
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        out = (p.stdout or "").strip()
        err = (p.stderr or "").strip()
        if check and p.returncode != 0:
            raise RuntimeError(f"ADB failed: {' '.join(cmd)}\nstdout: {out}\nstderr: {err}")
        # Some adb outputs go to stderr even on success; return both if useful
        return out if out else err

    def connect(self) -> None:
        subprocess.run([self.adb_path, "connect", self.serial], check=False, capture_output=True, text=True)

    def reconnect_clean(self) -> None:
        subprocess.run([self.adb_path, "disconnect", self.serial], check=False, capture_output=True, text=True)
        subprocess.run([self.adb_path, "kill-server"], check=False, capture_output=True, text=True)
        subprocess.run([self.adb_path, "start-server"], check=False, capture_output=True, text=True)
        subprocess.run([self.adb_path, "connect", self.serial], check=False, capture_output=True, text=True)

    # ---------- Key events / navigation ----------
    def key(self, keycode: int) -> None:
        self._run("shell", "input", "keyevent", str(keycode))

    def home(self) -> None: self.key(3)
    def back(self) -> None: self.key(4)
    def up(self) -> None: self.key(19)
    def down(self) -> None: self.key(20)
    def left(self) -> None: self.key(21)
    def right(self) -> None: self.key(22)
    def ok(self) -> None: self.key(23)
    def menu(self) -> None: self.key(82)

    def volume_up(self) -> None: self.key(24)
    def volume_down(self) -> None: self.key(25)
    def mute(self) -> None: self.key(164)
    def play_pause(self) -> None: self.key(85)
    def power(self) -> None: self.key(26)
    def input_source(self) -> None: self.key(178)

    # ---------- Launch apps ----------
    def list_third_party_packages(self) -> str:
        return self._run("shell", "pm", "list", "packages", "-3")

    def launch(self, package: str) -> None:
        self._run("shell", "monkey", "-p", package, "1")

    def switch_to_channels(self) -> None:
        self._run("shell", "am", "start", "-n", "com.tcl.tv/com.tcl.player.TVActivity")

    # ---------- Text input ----------
    def text(self, s: str) -> None:
        # If numeric, send key events (more reliable for channels)
        if s.isdigit():
            for char in s:
                # Keycode for '0' is 7, '1' is 8, ..., '9' is 16
                keycode = 7 + int(char)
                self.key(keycode)
                time.sleep(0.1)
            return

        # Spaces must be escaped for input text
        s = s.replace(" ", "%s")
        self._run("shell", "input", "text", s)

    # ---------- State queries ----------
    def foreground_activity(self) -> str:
        return self._run("shell", "dumpsys activity activities | grep mResumedActivity", check=False)

    def media_sessions(self) -> str:
        return self._run("shell", "sh", "-lc", "dumpsys media_session | head -n 120", check=False)

    def screen_state(self) -> str:
        return self._run("shell", "sh", "-lc", "dumpsys power | grep -E 'mWakefulness|Display Power' | head -n 20", check=False)


if __name__ == "__main__":
    tv = AndroidTVADB("192.168.1.104:5555")
