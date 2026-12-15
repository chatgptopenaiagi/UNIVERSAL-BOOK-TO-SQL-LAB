"""Offline playback of a local WAV file through Windows multimedia."""
import ctypes
import os
from pathlib import Path
import uuid

class WavePlayer:
    def __init__(self):
        if os.name!="nt":raise OSError("Native WAV controls require Windows")
        self.alias="ubsl"+uuid.uuid4().hex
        self.open=False

    def _command(self,command):
        dll=ctypes.windll.winmm
        reply=ctypes.create_unicode_buffer(512)
        err=dll.mciSendStringW(command,reply,len(reply),None)
        if err:
            dll.mciGetErrorStringW(err,reply,len(reply))
            raise OSError(reply.value)
        return reply.value

    def load(self,file):
        path=Path(file).resolve(strict=True)
        if path.suffix.lower()!=".wav" or '"' in str(path):raise ValueError("Select a local WAV recording")
        self.close()
        self._command(f'open "{path}" type waveaudio alias {self.alias}')
        self.open=True

    def control(self,action):
        if action not in {"play","pause","resume","stop"}:raise ValueError("Unknown playback action")
        if not self.open:raise ValueError("Open a WAV recording first")
        if action=="play":self._command(f"seek {self.alias} to start")
        return self._command(action+" "+self.alias)

    def close(self):
        if self.open:
            self._command("close "+self.alias)
            self.open=False
