"""HostsFile abstraction for managing hosts file entries."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Union


PROCRASTINOPE_START_MARKER = "# === PROCRASTINOPE START ==="
PROCRASTINOPE_END_MARKER = "# === PROCRASTINOPE END ==="


@dataclass(frozen=True)
class HostsEntry:
    """Represents a single hosts file entry."""

    ip: str
    hostname: str
    is_managed: bool = False


class HostsFile:
    """Immutable hosts file representation with composable operations."""

    def __init__(self, entries: list[HostsEntry]) -> None:
        """Create hosts file from list of entries."""
        self.entries = entries.copy()

    @classmethod
    def from_str(cls, content: str) -> HostsFile:
        """Parse hosts file from string content."""
        entries = []
        lines = content.strip().split("\n")
        in_managed_section = False

        for line in lines:
            line = line.strip()

            # Track managed section boundaries
            if line == PROCRASTINOPE_START_MARKER:
                in_managed_section = True
                continue
            elif line == PROCRASTINOPE_END_MARKER:
                in_managed_section = False
                continue

            # Skip empty lines and comments (except section markers)
            if not line or line.startswith("#"):
                continue

            # Parse IP and hostname
            parts = line.split()
            if len(parts) >= 2:
                ip, hostname = parts[0], parts[1]
                entries.append(HostsEntry(ip, hostname, is_managed=in_managed_section))

        return cls(entries)

    def to_str(self) -> str:
        """Render hosts file to string content."""
        unmanaged_entries = [e for e in self.entries if not e.is_managed]
        managed_entries = [e for e in self.entries if e.is_managed]

        lines = []

        # Add unmanaged entries
        for entry in unmanaged_entries:
            lines.append(f"{entry.ip} {entry.hostname}")

        # Add managed section if there are managed entries
        if managed_entries:
            if lines:  # Add blank line before managed section if there are unmanaged entries
                lines.append("")
            lines.append(PROCRASTINOPE_START_MARKER)
            for entry in managed_entries:
                lines.append(f"{entry.ip} {entry.hostname}")
            lines.append(PROCRASTINOPE_END_MARKER)

        if managed_entries:
            return "\n".join(lines) + "\n"
        return "\n".join(lines)

    def add(self, entries: Union[HostsEntry, list[HostsEntry]]) -> HostsFile:
        """Add entries to hosts file."""
        if isinstance(entries, HostsEntry):
            entries = [entries]
        return HostsFile(self.entries + entries)

    def remove(self, predicate: Callable[[HostsEntry], bool]) -> HostsFile:
        """Remove entries matching predicate."""
        return HostsFile([e for e in self.entries if not predicate(e)])

    def replace(
        self, predicate: Callable[[HostsEntry], bool], new_entries: list[HostsEntry]
    ) -> HostsFile:
        """Replace entries matching predicate with new entries."""
        kept_entries = [e for e in self.entries if not predicate(e)]
        return HostsFile(kept_entries + new_entries)


def create_block_entry(domain: str) -> list[HostsEntry]:
    """Create block entries for a domain."""
    entries = []

    entries.extend(
        [
            HostsEntry("127.0.0.1", domain, is_managed=True),
            HostsEntry("::1", domain, is_managed=True),
        ]
    )

    if not domain.startswith("www."):
        www_domain = f"www.{domain}"
        entries.extend(
            [
                HostsEntry("127.0.0.1", www_domain, is_managed=True),
                HostsEntry("::1", www_domain, is_managed=True),
            ]
        )

    return entries
