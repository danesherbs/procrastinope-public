"""Auto-restart daemon that monitors and restarts the API server."""

import socket
import os
import sys
import time
import signal
import psutil
import logging
import subprocess
from pathlib import Path
from typing import Optional

from procrastinope.core.state import load_state
from procrastinope.core import obfuscation


logger = logging.getLogger(__name__)

DEFAULT_SERVER_PORT = 8000
DEFAULT_CHECK_INTERVAL = 2  # seconds
CONFIG_DIR = Path("~/.procrastinope").expanduser()
PID_FILE = Path("~/.procrastinope/auto_restart.pid").expanduser()
LOG_FILE = Path("~/.procrastinope/auto_restart.log").expanduser()


class AutoRestartDaemon:
    """Daemon that monitors and auto-restarts the API server."""

    def __init__(
        self, server_port: int = DEFAULT_SERVER_PORT, check_interval: int = DEFAULT_CHECK_INTERVAL
    ):
        self.server_port = server_port
        self.check_interval = check_interval
        self.running = True
        self.server_process: Optional[subprocess.Popen] = None

    def _setup_logging(self) -> None:
        """Setup logging to file."""
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            handlers=[logging.FileHandler(LOG_FILE), logging.StreamHandler()],
        )

    def _is_server_running(self) -> bool:
        """Check if the API server is accepting connections on the configured port.

        Uses a direct TCP connection attempt to avoid requiring elevated privileges
        that psutil.net_connections() may need on some systems.
        """
        try:
            with socket.create_connection(("127.0.0.1", self.server_port), timeout=0.5):
                return True
        except OSError:
            return False

    def _start_server(self) -> None:
        """Start the API server."""
        try:
            # Use uvicorn to start the server
            cmd = [
                sys.executable,
                "-m",
                "uvicorn",
                "procrastinope.api.app:app",
                "--host",
                "0.0.0.0",
                "--port",
                str(self.server_port),
            ]

            self.server_process = subprocess.Popen(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                preexec_fn=os.setsid,  # Create new process group
            )

            logger.info(f"Started server process: {self.server_process.pid}")

        except Exception as e:
            logger.error(f"Failed to start server: {e}")

    def _stop_server(self) -> None:
        """Stop the current server process."""
        if self.server_process and self.server_process.poll() is None:
            try:
                # Kill the entire process group
                os.killpg(os.getpgid(self.server_process.pid), signal.SIGTERM)
                self.server_process.wait(timeout=5)
                logger.info("Server process stopped")
            except (ProcessLookupError, subprocess.TimeoutExpired):
                # Force kill if still running
                try:
                    os.killpg(os.getpgid(self.server_process.pid), signal.SIGKILL)
                except ProcessLookupError:
                    pass
            finally:
                self.server_process = None

    def _is_auto_restart_enabled(self) -> bool:
        """Check if auto-restart is enabled in the config."""
        try:
            state = load_state()
            return state.get_auto_restart_settings().is_enabled()
        except Exception as e:
            logger.warning(f"Failed to check auto-restart setting: {e}")
            return False

    def _handle_signal(self, signum: int, frame: object | None) -> None:  # noqa: U100
        """Handle shutdown signals."""
        logger.info(f"Received signal {signum}, shutting down")
        self.running = False

    def start(self) -> None:
        """Start the auto-restart daemon."""
        self._setup_logging()

        # Setup signal handlers
        signal.signal(signal.SIGTERM, self._handle_signal)
        signal.signal(signal.SIGINT, self._handle_signal)

        # Write obfuscated PID (single-file format)
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        obfuscation.encode_to_path(os.getpid(), PID_FILE)

        logger.info("Auto-restart daemon started")

        try:
            while self.running:
                if self._is_auto_restart_enabled():
                    if not self._is_server_running():
                        logger.warning("Server not running, attempting restart...")
                        self._start_server()
                        # Give server time to start
                        time.sleep(1)
                else:
                    # Auto-restart disabled: do not manage server lifecycle; just skip monitoring
                    pass

                time.sleep(self.check_interval)

        except KeyboardInterrupt:
            logger.info("Received keyboard interrupt")
        finally:
            self._cleanup()

    def _cleanup(self) -> None:
        """Cleanup daemon resources."""
        logger.info("Cleaning up auto-restart daemon")

        obfuscation.cleanup(PID_FILE)


def is_daemon_running() -> bool:
    """Check if the auto-restart daemon is currently running."""
    # Keep the simple existence check style
    if not PID_FILE.exists():
        return False

    pid = obfuscation.decode_from_path(PID_FILE)
    if pid is None:
        return False

    # Check if process is still running
    return bool(psutil.pid_exists(pid))


def start_daemon(server_port: int = DEFAULT_SERVER_PORT) -> bool:
    """Start the auto-restart daemon as a detached background process.

    Returns True if a new daemon was started, False if already running or failed.
    """
    if is_daemon_running():
        logger.warning("Auto-restart daemon is already running")
        return False

    try:
        # Ensure log directory exists for capturing child output
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

        cmd = [
            sys.executable,
            "-m",
            "procrastinope.core.auto_restart",
            "run",
            str(server_port),
        ]

        # Detach into its own session so it survives parent termination (Ctrl+C)
        with open(LOG_FILE, "a") as log_fp:
            subprocess.Popen(
                cmd,
                stdout=log_fp,
                stderr=log_fp,
                start_new_session=True,
                close_fds=True,
            )

        # Wait briefly for the daemon to create its PID file (existence check like before)
        for _ in range(50):  # up to ~5 seconds
            if PID_FILE.exists():
                return True
            time.sleep(0.1)

        return PID_FILE.exists()
    except Exception as e:
        logger.error(f"Failed to spawn auto-restart daemon: {e}")
        return False


def stop_daemon() -> bool:
    """Stop the auto-restart daemon."""
    # Keep the simple existence check style
    if not PID_FILE.exists():
        return False

    try:
        pid = obfuscation.decode_from_path(PID_FILE)
        if pid is None:
            # PID file present but unreadable/invalid; clean up
            obfuscation.cleanup(PID_FILE)
            return False
        if psutil.pid_exists(pid):
            os.kill(pid, signal.SIGTERM)
            return True
        else:
            # PID files exist but process is dead, clean up
            obfuscation.cleanup(PID_FILE)
            return False

    except (OSError, ProcessLookupError):
        return False


def run_daemon_forever(server_port: int = DEFAULT_SERVER_PORT) -> None:
    """Run the daemon loop in the current process (intended for the spawned child)."""
    daemon = AutoRestartDaemon(server_port=server_port)
    daemon.start()


if __name__ == "__main__":
    # CLI usage:
    #   python -m procrastinope.core.auto_restart run [port]
    # Without args, spawn a detached daemon using default port
    if len(sys.argv) >= 2 and sys.argv[1] == "run":
        port = DEFAULT_SERVER_PORT
        if len(sys.argv) >= 3:
            try:
                port = int(sys.argv[2])
            except ValueError:
                pass
        run_daemon_forever(server_port=port)
    else:
        start_daemon()
