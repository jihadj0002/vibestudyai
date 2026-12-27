"""Optional ClamAV INSTREAM hook for production deployments."""

from __future__ import annotations

import socket
import struct
from dataclasses import dataclass

from django.conf import settings


@dataclass
class ScanResult:
    status: str
    detail: str = ""

    @property
    def infected(self) -> bool:
        return self.status == "infected"


def scan_bytes(data: bytes) -> ScanResult:
    host = (getattr(settings, "CLAMAV_HOST", "") or "").strip()
    if not host:
        return ScanResult("skipped", "ClamAV is not configured.")
    port = int(getattr(settings, "CLAMAV_PORT", 3310))
    try:
        with socket.create_connection((host, port), timeout=10) as connection:
            connection.sendall(b"zINSTREAM\x00")
            for offset in range(0, len(data), 1024 * 1024):
                chunk = data[offset : offset + 1024 * 1024]
                connection.sendall(struct.pack("!I", len(chunk)) + chunk)
            connection.sendall(struct.pack("!I", 0))
            response = b""
            while b"\x00" not in response and len(response) < 4096:
                part = connection.recv(1024)
                if not part:
                    break
                response += part
    except OSError as exc:
        return ScanResult("error", f"ClamAV is unavailable: {exc}")
    banner = response.replace(b"\x00", b"").decode("utf-8", errors="replace").strip()
    if "FOUND" in banner:
        return ScanResult("infected", banner)
    if "OK" in banner:
        return ScanResult("clean", banner)
    return ScanResult("error", banner or "Unexpected ClamAV response.")
