"""Windows DPAPI helpers for local secrets and sensitive stored values."""

import base64
import ctypes
import ctypes.wintypes
import os
import subprocess
from pathlib import Path


CRYPTPROTECT_UI_FORBIDDEN = 0x1


class _Blob(ctypes.Structure):
    _fields_ = [("cbData", ctypes.wintypes.DWORD),
                ("pbData", ctypes.POINTER(ctypes.c_byte))]


if os.name == "nt":
    _crypt32 = ctypes.WinDLL("Crypt32.dll")
    _crypt32.CryptProtectData.argtypes = [
        ctypes.POINTER(_Blob), ctypes.wintypes.LPCWSTR, ctypes.c_void_p,
        ctypes.c_void_p, ctypes.c_void_p, ctypes.wintypes.DWORD,
        ctypes.POINTER(_Blob),
    ]
    _crypt32.CryptProtectData.restype = ctypes.wintypes.BOOL
    _crypt32.CryptUnprotectData.argtypes = [
        ctypes.POINTER(_Blob), ctypes.POINTER(ctypes.wintypes.LPWSTR),
        ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.wintypes.DWORD,
        ctypes.POINTER(_Blob),
    ]
    _crypt32.CryptUnprotectData.restype = ctypes.wintypes.BOOL
    _kernel32 = ctypes.WinDLL("Kernel32.dll")
    _kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    _kernel32.LocalFree.restype = ctypes.c_void_p


def _protect(raw: bytes) -> bytes:
    if os.name != "nt":
        raise RuntimeError("DPAPI secure storage is available only on Windows.")
    source = (ctypes.c_byte * len(raw)).from_buffer_copy(raw)
    plain = _Blob(len(raw), ctypes.cast(source, ctypes.POINTER(ctypes.c_byte)))
    protected = _Blob()
    if not _crypt32.CryptProtectData(
            ctypes.byref(plain), None, None, None, None,
            CRYPTPROTECT_UI_FORBIDDEN, ctypes.byref(protected)):
        raise RuntimeError("Windows DPAPI could not protect the value.")
    try:
        return ctypes.string_at(protected.pbData, protected.cbData)
    finally:
        _kernel32.LocalFree(protected.pbData)


def _unprotect(raw: bytes) -> bytes:
    if os.name != "nt":
        raise RuntimeError("DPAPI secure storage is available only on Windows.")
    source = (ctypes.c_byte * len(raw)).from_buffer_copy(raw)
    protected = _Blob(len(raw), ctypes.cast(source, ctypes.POINTER(ctypes.c_byte)))
    plain = _Blob()
    if not _crypt32.CryptUnprotectData(
            ctypes.byref(protected), None, None, None, None,
            CRYPTPROTECT_UI_FORBIDDEN, ctypes.byref(plain)):
        raise RuntimeError("Windows DPAPI could not read the protected value.")
    try:
        return ctypes.string_at(plain.pbData, plain.cbData)
    finally:
        _kernel32.LocalFree(plain.pbData)


def encrypt_text(value: str) -> str:
    payload = _protect(value.encode("utf-8"))
    return "dpapi:" + base64.urlsafe_b64encode(payload).decode("ascii")


def decrypt_text(value: str) -> str:
    if not value.startswith("dpapi:"):
        return value
    try:
        payload = base64.urlsafe_b64decode(value.removeprefix("dpapi:").encode("ascii"))
        return _unprotect(payload).decode("utf-8")
    except (ValueError, UnicodeDecodeError, RuntimeError):
        return "[Protected data could not be decrypted]"


def save_secret(path: Path, name: str, value: str) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    secrets = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if "=" in line:
                key, encrypted = line.split("=", 1)
                secrets[key] = encrypted
    secrets[name] = encrypt_text(value)
    path.write_text(
        "".join(f"{key}={encrypted}\n" for key, encrypted in secrets.items()),
        encoding="utf-8",
    )
    restrict_file_permissions(path)


def load_secret(path: Path, name: str) -> str:
    path = Path(path)
    if not path.exists():
        return ""
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" not in line:
            continue
        key, encrypted = line.split("=", 1)
        if key == name:
            return decrypt_text(encrypted)
    return ""


def restrict_file_permissions(path: Path) -> None:
    """Limit a Windows file to the current user and fail if ACL hardening fails."""
    if os.name != "nt":
        return
    try:
        identity = subprocess.run(
            ["whoami"], check=True, capture_output=True, text=True, timeout=5,
        ).stdout.strip()
        result = subprocess.run(
            [
                "icacls", str(path), "/inheritance:r", "/grant:r", f"{identity}:(F)",
                "/remove:g", "*S-1-1-0", "*S-1-5-11", "*S-1-5-32-545", "/c",
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        raise RuntimeError("Could not verify or restrict Windows file permissions.") from None
    if result.returncode:
        raise RuntimeError("Could not restrict Windows file permissions.")
