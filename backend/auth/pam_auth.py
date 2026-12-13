"""Linux PAM authentication via ctypes (no extra dependency).

Used by the in-shell lock screen. The password is passed to PAM through the
conversation callback and never stored, logged or written to disk; the
Python string reference is dropped immediately after the call.

The real display-manager login on the Live system is handled by SDDM with
the OBLIVION greeter theme (branding/sddm), which also authenticates via PAM.
"""
from __future__ import annotations

import ctypes
import ctypes.util
import logging
import pwd
import os

log = logging.getLogger("oblivion.auth")

PAM_PROMPT_ECHO_OFF = 1
PAM_PROMPT_ECHO_ON = 2
PAM_SUCCESS = 0


class PamMessage(ctypes.Structure):
    _fields_ = [("msg_style", ctypes.c_int), ("msg", ctypes.c_char_p)]


class PamResponse(ctypes.Structure):
    _fields_ = [("resp", ctypes.c_void_p), ("resp_retcode", ctypes.c_int)]


CONV_FUNC = ctypes.CFUNCTYPE(
    ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.POINTER(PamMessage)),
    ctypes.POINTER(ctypes.POINTER(PamResponse)), ctypes.c_void_p,
)


class PamConv(ctypes.Structure):
    _fields_ = [("conv", CONV_FUNC), ("appdata_ptr", ctypes.c_void_p)]


class PamHandle(ctypes.Structure):
    _fields_ = [("handle", ctypes.c_void_p)]


def _load():
    libpam_name = ctypes.util.find_library("pam") or "libpam.so.0"
    libc_name = ctypes.util.find_library("c") or "libc.so.6"
    try:
        libpam = ctypes.CDLL(libpam_name)
        libc = ctypes.CDLL(libc_name)
    except OSError:
        return None, None
    libc.calloc.restype = ctypes.c_void_p
    libc.calloc.argtypes = [ctypes.c_size_t, ctypes.c_size_t]
    libc.strdup.restype = ctypes.c_void_p
    libc.strdup.argtypes = [ctypes.c_char_p]
    libpam.pam_start.restype = ctypes.c_int
    libpam.pam_start.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.POINTER(PamConv),
                                 ctypes.POINTER(PamHandle)]
    libpam.pam_authenticate.restype = ctypes.c_int
    libpam.pam_authenticate.argtypes = [PamHandle, ctypes.c_int]
    libpam.pam_acct_mgmt.restype = ctypes.c_int
    libpam.pam_acct_mgmt.argtypes = [PamHandle, ctypes.c_int]
    libpam.pam_end.restype = ctypes.c_int
    libpam.pam_end.argtypes = [PamHandle, ctypes.c_int]
    libpam.pam_strerror.restype = ctypes.c_char_p
    libpam.pam_strerror.argtypes = [PamHandle, ctypes.c_int]
    return libpam, libc


_LIBPAM, _LIBC = _load()


def available() -> bool:
    return _LIBPAM is not None


def current_user() -> str:
    try:
        return pwd.getpwuid(os.getuid()).pw_name
    except KeyError:
        return os.environ.get("USER", "user")


def authenticate(username: str, password: str, service: str = "login") -> tuple[bool, str]:
    """Authenticate *username* with PAM. Returns (ok, message)."""
    if not available():
        return False, "PAM library not available"
    if not username or len(username) > 64 or "\x00" in username or "\x00" in (password or ""):
        return False, "Invalid credentials"
    pw_bytes = password.encode("utf-8")

    @CONV_FUNC
    def conv(n_messages, messages, p_response, _app_data):
        addr = _LIBC.calloc(n_messages, ctypes.sizeof(PamResponse))
        if not addr:
            return 5  # PAM_BUF_ERR
        resp = ctypes.cast(addr, ctypes.POINTER(PamResponse))
        p_response[0] = resp
        for i in range(n_messages):
            if messages[i].contents.msg_style == PAM_PROMPT_ECHO_OFF:
                resp[i].resp = _LIBC.strdup(pw_bytes)
                resp[i].resp_retcode = 0
        return PAM_SUCCESS

    handle = PamHandle()
    conv_struct = PamConv(conv, 0)
    rc = _LIBPAM.pam_start(service.encode(), username.encode(), ctypes.byref(conv_struct), ctypes.byref(handle))
    if rc != PAM_SUCCESS:
        return False, "PAM initialisation failed"
    rc = _LIBPAM.pam_authenticate(handle, 0)
    if rc == PAM_SUCCESS:
        rc = _LIBPAM.pam_acct_mgmt(handle, 0)
    msg = (_LIBPAM.pam_strerror(handle, rc) or b"").decode(errors="replace")
    _LIBPAM.pam_end(handle, rc)
    del pw_bytes
    ok = rc == PAM_SUCCESS
    log.info("PAM authentication for %s: %s", username, "success" if ok else "failure")
    return ok, "Authenticated" if ok else (msg or "Authentication failed")
