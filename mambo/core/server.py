"""Local Mumble server: finds mumble-server/murmur, writes its ini, runs it as a child process."""

import os
import shutil
import secrets
import subprocess
from pathlib import Path

from PyQt6.QtCore import QObject, QProcess, QTimer, pyqtSignal

DIR = Path.home() / ".mambo" / "server"


def find_binary(configured: str | None = None) -> Path | None:
    if configured and Path(configured).exists():
        return Path(configured)
    for name in ("mumble-server", "murmur", "murmurd"):
        found = shutil.which(name)
        if found:
            return Path(found)
    roots = [os.environ.get(v) for v in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")]
    for root in filter(None, roots):
        for sub in ("Mumble/Server", "Mumble/Murmur", "Murmur", "Programs/Mumble/Server"):
            for exe in ("mumble-server.exe", "murmur.exe"):
                p = Path(root) / sub / exe
                if p.exists():
                    return p
    return None


class LocalServer(QObject):
    log = pyqtSignal(str)
    state_changed = pyqtSignal(bool)  # running

    def __init__(self, config, parent=None):
        super().__init__(parent)
        self.config = config
        self._proc: QProcess | None = None

    @property
    def running(self) -> bool:
        return self._proc is not None and self._proc.state() != QProcess.ProcessState.NotRunning

    @property
    def port(self) -> int:
        return int(self.config.get("server.port", 64738))

    @property
    def superuser_password(self) -> str:
        pw = self.config.get("server.superuser_password")
        if not pw:
            pw = secrets.token_urlsafe(9)
            self.config.set("server.superuser_password", pw)
        return pw

    def binary(self) -> Path | None:
        return find_binary(self.config.get("server.binary"))

    def _write_ini(self) -> Path:
        DIR.mkdir(parents=True, exist_ok=True)
        c = self.config.get
        lines = [
            f"database={(DIR / 'murmur.sqlite').as_posix()}",
            f"port={self.port}",
            f"serverpassword={c('server.password', '') or ''}",
            f"registername={c('server.name', 'Mambo')}",
            f"welcometext={c('server.welcome', 'Welcome to Mambo!')}",
            f"users={int(c('server.max_users', 20))}",
            "bandwidth=72000",
            "allowping=true",
            "opusthreshold=0",
        ]
        ini = DIR / "server.ini"
        ini.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return ini

    def start(self) -> bool:
        if self.running:
            return True
        exe = self.binary()
        if not exe:
            self.log.emit("Не найден mumble-server / murmur. Укажи путь к нему вручную.")
            return False
        ini = self._write_ini()
        try:  # set the SuperUser password (admin rights) before the server starts
            subprocess.run([str(exe), "-ini", str(ini), "-supw", self.superuser_password],
                           capture_output=True, timeout=15)
        except Exception as e:
            self.log.emit(f"Не удалось задать пароль SuperUser: {e}")

        self._proc = QProcess(self)
        self._proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self._proc.readyReadStandardOutput.connect(self._read)
        self._proc.finished.connect(lambda *_: self.state_changed.emit(False))
        self._proc.errorOccurred.connect(lambda e: self.log.emit(f"Ошибка процесса: {e}"))
        self._proc.start(str(exe), ["-fg", "-v", "-ini", str(ini)])
        if not self._proc.waitForStarted(5000):
            self.log.emit("Сервер не запустился")
            return False
        self.log.emit(f"Сервер запущен: {exe}")
        self.state_changed.emit(True)
        return True

    def stop(self):
        if not self.running:
            return
        self._proc.terminate()
        if not self._proc.waitForFinished(3000):
            self._proc.kill()
            self._proc.waitForFinished(2000)
        self.log.emit("Сервер остановлен")

    def _read(self):
        text = bytes(self._proc.readAllStandardOutput()).decode("utf-8", "replace")
        for line in text.splitlines():
            if line.strip():
                self.log.emit(line)
