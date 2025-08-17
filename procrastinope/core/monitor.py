"""File monitoring for config and hosts files."""

import logging
from pathlib import Path
from typing import Callable

from watchdog.events import FileSystemEventHandler, FileSystemEvent

from procrastinope.core.hosts_file import HostsFile, HostsEntry, create_block_entry
from procrastinope.core.state import State, DEFAULT_CONFIG_PATH
from procrastinope.core.website_blocker import HOSTS_PATH


logger = logging.getLogger(__name__)


class FileEventHandler(FileSystemEventHandler):
    """Handler for file events."""

    def __init__(self, fpath: Path, on_modified: Callable[[Path], None]):
        self.fpath = fpath.resolve()
        self.on_modified_callback = on_modified

    def on_modified(self, event: FileSystemEvent) -> None:
        """Handle file modification events."""

        if not event.is_directory and Path(str(event.src_path)).resolve() == self.fpath:
            self.on_modified_callback(self.fpath)


def create_config_watcher(
    get_current_state: Callable[[], State],
    config_path: Path = DEFAULT_CONFIG_PATH,
) -> FileEventHandler:
    """Create a watcher that restores config file when modified."""

    def restore_config(_: Path) -> None:  # noqa: U101
        try:
            current_state = get_current_state()
            current_content = config_path.read_text()
            expected_content = current_state.to_yaml()

            if current_content != expected_content:
                current_state.to_file(config_path)

        except (OSError, UnicodeDecodeError):
            get_current_state().to_file(config_path)

    return FileEventHandler(config_path, restore_config)


def create_hosts_watcher(
    get_current_state: Callable[[], State],
    hosts_path: Path = HOSTS_PATH,
) -> FileEventHandler:
    """Create a watcher that restores hosts file when modified."""

    def get_enabled_block_entries() -> list[HostsEntry]:
        """Get all block entries from enabled lists."""

        entries = []
        state = get_current_state()

        for block_list in state.get_block_lists():
            if block_list.is_enabled():
                for item in block_list.get_items():
                    entries.extend(create_block_entry(item))

        return entries

    def restore_hosts(_: Path) -> None:  # noqa: U101
        try:
            current_content = hosts_path.read_text()
            current_hosts = HostsFile.from_str(current_content)
            block_entries = get_enabled_block_entries()
            expected_hosts = current_hosts.replace(lambda e: e.is_managed, block_entries)
            expected_content = expected_hosts.to_str()

            if current_content != expected_content:
                hosts_path.write_text(expected_content)

        except (OSError, UnicodeDecodeError):
            with open(hosts_path, "r") as f:
                current_hosts = HostsFile.from_str(f.read())

            block_entries = get_enabled_block_entries()
            updated_hosts = current_hosts.replace(lambda e: e.is_managed, block_entries)

            with open(hosts_path, "w") as f:
                f.write(updated_hosts.to_str())

    return FileEventHandler(hosts_path, restore_hosts)
