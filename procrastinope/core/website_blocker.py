"""Core functionality for blocking websites by modifying hosts file."""

from urllib.parse import urlparse
from procrastinope.core.state import State, BlockType
from procrastinope.core.hosts_file import HostsFile, HostsEntry
from pathlib import Path


HOSTS_PATH = Path("/etc/hosts")


def normalize_domain(url: str) -> str:
    """Normalize a URL or domain to a consistent format."""
    if not url.startswith(("http://", "https://")):
        url = f"http://{url}"

    parsed = urlparse(url)
    domain = parsed.netloc or parsed.path

    if domain.startswith("www."):
        domain = domain.replace("www.", "", 1)

    if "." not in domain:
        domain = f"{domain}.com"

    return domain


def create_block_entries(domains: list[str]) -> list[HostsEntry]:
    """Create block entries for domains."""

    entries = []
    normalized_domains = {normalize_domain(domain) for domain in domains}
    domains_with_www = set()

    for domain in normalized_domains:
        domains_with_www.add(domain)
        domains_with_www.add(f"www.{domain}")

    for domain in sorted(domains_with_www):
        entries.append(HostsEntry("127.0.0.1", domain, is_managed=True))
        entries.append(HostsEntry("::1", domain, is_managed=True))

    return entries


def sync_website_blocks(state: State) -> None:
    """Synchronize hosts file with the website blocks in the state."""
    if not HOSTS_PATH.exists():
        raise FileNotFoundError(f"Hosts file not found at {HOSTS_PATH}")

    domains_to_block: list[str] = []
    for block_list in state.get_block_lists():
        if block_list.is_enabled() and block_list.get_type() == BlockType.WEBSITE:
            domains_to_block.extend(block_list.get_items())

    with open(HOSTS_PATH, "r") as file:
        current_hosts = HostsFile.from_str(file.read())

    block_entries = create_block_entries(domains_to_block)
    updated_hosts = current_hosts.replace(lambda e: e.is_managed, block_entries)

    with open(HOSTS_PATH, "w") as file:
        file.write(updated_hosts.to_str())
