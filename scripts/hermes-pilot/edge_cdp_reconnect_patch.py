"""Bind the native local browser harness to the resolved CDP endpoint."""

import hashlib
from pathlib import Path
import sys

_UPSTREAM_SHA256 = "cf58e17addeabb662f02299534f53453122a5a078be883ab8a3a50afc2b0949c"
_HELPER = '''
def _prepare_local_harness(env: dict) -> None:
    """Retire a daemon pinned to a previous Edge endpoint before any code runs."""
    import fcntl
    import hashlib

    endpoint = env.get("BU_CDP_WS", "")
    if not re.fullmatch(r"ws://127\\.0\\.0\\.1:\\d+/devtools/browser/[A-Za-z0-9-]+", endpoint):
        return
    marker = harness_pid_file(env).with_suffix(".cdp")
    marker.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fingerprint = hashlib.sha256(endpoint.encode()).hexdigest()
    descriptor = os.open(marker, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, "r+", encoding="ascii") as state:
        fcntl.flock(state, fcntl.LOCK_EX)
        if state.read(65) == fingerprint:
            return
        old_pid = _published_daemon_pid(env)
        if old_pid is not None:
            _reload_daemons([daemon_identity(env)])
            if _published_daemon_pid(env) == old_pid:
                try:
                    os.kill(old_pid, 0)
                except ProcessLookupError:
                    pass
                else:
                    raise RuntimeError("Previous browser harness did not stop")
        state.seek(0)
        state.truncate()
        state.write(fingerprint)
        state.flush()


'''
_DISPATCH_START = '''    def dispatch() -> dict[str, Any]:
        _attach_vault_supervisor(env, task_id)
'''
_DISPATCH_REPLACEMENT = '''    def dispatch() -> dict[str, Any]:
        if local_engine == "local" and sys.platform.startswith("linux"):
            try:
                _prepare_local_harness(env)
            except (OSError, RuntimeError, ValueError):
                logger.warning("Could not refresh the local browser harness", exc_info=True)
                return {"error_result": tool_error("Could not refresh the local browser connection. Browser code did not run.")}
        _attach_vault_supervisor(env, task_id)
'''


def patch(source: bytes) -> str:
    if hashlib.sha256(source).hexdigest() != _UPSTREAM_SHA256:
        raise ValueError("Review the reconnect patch against the current Hermes source")
    text = source.decode()
    anchor = "def _own_harness_daemon_until_owned("
    if text.count(anchor) != 1 or text.count(_DISPATCH_START) != 1:
        raise ValueError("Unexpected Hermes browser harness implementation")
    text = text.replace(anchor, _HELPER + anchor).replace(_DISPATCH_START, _DISPATCH_REPLACEMENT)
    compile(text, "browser_use_cli.py", "exec")
    return text


_LAUNCHER_SHA256 = "58b6ed2f57b75f7e295fa3f70c0c7818558f73fdd83b6009a05b24b5a53fd290"
_LAUNCHER_START = '''        if not browser.foreign:
            if _alive(browser):
                return browser
            logger.info("browser: Chromium for %s (pid %s) is gone", key, browser.pid)
            _forget(key, browser)
            return None
    if _foreign_alive(browser):  # an HTTP probe: never under the process-wide lock
        return browser
    with _lock:
'''
_LAUNCHER_REPLACEMENT = '''        if not browser.foreign:
            if not _alive(browser):
                logger.info("browser: Chromium for %s (pid %s) is gone", key, browser.pid)
                _forget(key, browser)
                return None
            if browser.ephemeral:
                return browser
    if _shared_endpoint_live(browser):  # HTTP probe outside the process-wide lock
        return browser
    if not browser.foreign:
        # Keep the owned record for teardown. The shared-profile launcher waits for
        # a live holder and will not start a second browser on the same directory.
        return None
    with _lock:
'''


def patch_launcher(source: bytes) -> str:
    if hashlib.sha256(source).hexdigest() != _LAUNCHER_SHA256:
        raise ValueError("Review the launcher patch against the current Hermes source")
    text = source.decode()
    if text.count(_LAUNCHER_START) != 1 or text.count("def _foreign_alive(") != 1:
        raise ValueError("Unexpected Hermes browser launcher implementation")
    text = text.replace(_LAUNCHER_START, _LAUNCHER_REPLACEMENT).replace(
        "def _foreign_alive(", "def _shared_endpoint_live(")
    text = text.replace("A browser another environment holds is alive while its profile still names this endpoint and it answers.",
                        "A shared browser profile still names this endpoint and it answers.")
    compile(text, "browser_launcher.py", "exec")
    return text


if __name__ == "__main__":
    source, destination = map(Path, sys.argv[1:])
    patches = {"browser_use_cli.py": patch, "browser_launcher.py": patch_launcher}
    replacements = {name: fn((source / name).read_bytes()) for name, fn in patches.items()}
    for name, text in replacements.items():
        (destination / name).write_text(text, encoding="utf-8")
