import pytest
from pathlib import Path
from procrastinope.core.state import BlockList, BlockType, State
from procrastinope.core.website_blocker import (
    sync_website_blocks,
    normalize_domain,
    create_block_entries,
)
from procrastinope.core.hosts_file import (
    HostsEntry,
    PROCRASTINOPE_START_MARKER,
    PROCRASTINOPE_END_MARKER,
)


@pytest.fixture
def tmp_hosts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Creates a temporary hosts file for testing."""
    hosts_file = tmp_path / "hosts"
    hosts_file.write_text("127.0.0.1 localhost\n")
    monkeypatch.setattr("procrastinope.core.website_blocker.HOSTS_PATH", hosts_file)
    return hosts_file


@pytest.mark.parametrize(
    "url,expected",
    [
        # Removes protocol
        ("https://facebook.com", "facebook.com"),
        ("http://facebook.com", "facebook.com"),
        # Removes www prefix
        ("www.facebook.com", "facebook.com"),
        # Removes paths
        ("facebook.com/profile/123", "facebook.com"),
        ("facebook.com/profile/123?query=test", "facebook.com"),
        # Removes trailing slash
        ("facebook.com/", "facebook.com"),
        # Handles URL with protocol and trailing slash
        ("https://example.com/", "example.com"),
        ("http://twitter.com/", "twitter.com"),
        # Adds common domains
        ("facebook", "facebook.com"),
        ("twitter", "twitter.com"),
        # Handles subdomains properly
        ("news.bbc.co.uk", "news.bbc.co.uk"),
        ("mail.google.com", "mail.google.com"),
        # Real use case
        ("example.com", "example.com"),
    ],
)
def test_normalize_domain(url: str, expected: str) -> None:
    # When
    actual = normalize_domain(url)

    # Then
    assert actual == expected


def test_create_block_entries() -> None:
    """Test creating block entries for domains."""
    # Given
    domains = ["facebook.com", "twitter.com"]
    expected = [
        HostsEntry("127.0.0.1", "facebook.com", is_managed=True),
        HostsEntry("::1", "facebook.com", is_managed=True),
        HostsEntry("127.0.0.1", "twitter.com", is_managed=True),
        HostsEntry("::1", "twitter.com", is_managed=True),
        HostsEntry("127.0.0.1", "www.facebook.com", is_managed=True),
        HostsEntry("::1", "www.facebook.com", is_managed=True),
        HostsEntry("127.0.0.1", "www.twitter.com", is_managed=True),
        HostsEntry("::1", "www.twitter.com", is_managed=True),
    ]

    # When
    actual = create_block_entries(domains)

    # Then
    assert actual == expected


def test_sync_adds_website_blocks(tmp_hosts: Path) -> None:
    # Given
    block_list = BlockList(
        name="Social Media",
        type=BlockType.WEBSITE,
        items=("facebook.com", "twitter.com"),
        enabled=True,
    )
    state = State(block_lists=(block_list,))

    # When
    sync_website_blocks(state)
    content = tmp_hosts.read_text()

    # Then
    assert "127.0.0.1 localhost" in content

    assert PROCRASTINOPE_START_MARKER in content
    assert PROCRASTINOPE_END_MARKER in content

    assert "127.0.0.1 facebook.com" in content
    assert "::1 facebook.com" in content
    assert "127.0.0.1 twitter.com" in content
    assert "::1 twitter.com" in content

    assert "127.0.0.1 www.facebook.com" in content
    assert "::1 www.facebook.com" in content
    assert "127.0.0.1 www.twitter.com" in content
    assert "::1 www.twitter.com" in content


def test_sync_removes_website_blocks(tmp_hosts: Path) -> None:
    # Given an existing hosts file with blocks
    old_host = f"""127.0.0.1 localhost

{PROCRASTINOPE_START_MARKER}
127.0.0.1 facebook.com
::1 facebook.com
127.0.0.1 www.facebook.com
::1 www.facebook.com
127.0.0.1 twitter.com
::1 twitter.com
127.0.0.1 www.twitter.com
::1 www.twitter.com
{PROCRASTINOPE_END_MARKER}
"""
    state = State()  # Empty state

    # When
    tmp_hosts.write_text(old_host)
    sync_website_blocks(state)
    new_host = tmp_hosts.read_text()

    # Then
    # Original content is preserved
    assert "127.0.0.1 localhost" in new_host

    # Procrastinope blocks are removed
    assert PROCRASTINOPE_START_MARKER not in new_host
    assert PROCRASTINOPE_END_MARKER not in new_host
    assert "facebook.com" not in new_host
    assert "twitter.com" not in new_host


def test_sync_skips_disabled_lists(tmp_hosts: Path) -> None:
    # Given
    block_list = BlockList(
        name="Social Media",
        type=BlockType.WEBSITE,
        items=("facebook.com", "twitter.com"),
        enabled=False,
    )
    state = State(block_lists=(block_list,))

    # When
    sync_website_blocks(state)
    content = tmp_hosts.read_text()

    # Then
    assert "127.0.0.1 localhost" in content
    assert PROCRASTINOPE_START_MARKER not in content
    assert "facebook.com" not in content
    assert "twitter.com" not in content


def test_sync_handles_multiple_lists(tmp_hosts: Path) -> None:
    # Given
    social_list = BlockList(
        name="Social Media",
        type=BlockType.WEBSITE,
        items=("facebook.com", "twitter.com"),
        enabled=True,
    )
    news_list = BlockList(
        name="News Sites",
        type=BlockType.WEBSITE,
        items=("cnn.com", "bbc.com"),
        enabled=True,
    )
    disabled_list = BlockList(
        name="Disabled Sites",
        type=BlockType.WEBSITE,  # Should be ignored because disabled
        items=("example.com", "test.com"),
        enabled=False,
    )
    state = State(block_lists=(social_list, news_list, disabled_list))

    # When
    sync_website_blocks(state)
    content = tmp_hosts.read_text()

    # Then
    # Website items are added
    assert "127.0.0.1 facebook.com" in content
    assert "127.0.0.1 twitter.com" in content
    assert "127.0.0.1 cnn.com" in content
    assert "127.0.0.1 bbc.com" in content

    # Disabled list items are not added
    assert "127.0.0.1 example.com" not in content
    assert "127.0.0.1 test.com" not in content


def test_sync_replaces_existing_blocks_with_new_ones(tmp_hosts: Path) -> None:
    # Given
    old_host = f"""127.0.0.1 localhost

{PROCRASTINOPE_START_MARKER}
127.0.0.1 facebook.com
::1 facebook.com
127.0.0.1 www.facebook.com
::1 www.facebook.com
{PROCRASTINOPE_END_MARKER}
"""
    block_list = BlockList(
        name="Social Media",
        type=BlockType.WEBSITE,
        items=("twitter.com", "instagram.com"),
        enabled=True,
    )
    state = State(block_lists=(block_list,))

    # When
    tmp_hosts.write_text(old_host)
    sync_website_blocks(state)
    new_host = tmp_hosts.read_text()

    # Then
    # Original websites are removed
    assert "facebook.com" not in new_host
    assert "www.facebook.com" not in new_host

    # New websites are added
    assert "127.0.0.1 twitter.com" in new_host
    assert "127.0.0.1 instagram.com" in new_host


def test_sync_handles_urls_with_protocol_and_trailing_slash(tmp_hosts: Path) -> None:
    """Test that URLs with protocol and trailing slash are correctly blocked."""
    # Given
    block_list = BlockList(
        name="Examples",
        type=BlockType.WEBSITE,
        items=("https://example.com/", "http://test.com/"),
        enabled=True,
    )
    state = State(block_lists=(block_list,))

    # When
    sync_website_blocks(state)
    content = tmp_hosts.read_text()

    # Print the full content for debugging
    print(f"\nHosts file content:\n{content}")

    # Then
    # URLs should be normalized and added without protocols and trailing slashes
    assert "127.0.0.1 example.com" in content
    assert "127.0.0.1 www.example.com" in content
    assert "127.0.0.1 test.com" in content
    assert "127.0.0.1 www.test.com" in content

    # The original URLs with protocols should not be present
    assert "127.0.0.1 https://example.com/" not in content
    assert "127.0.0.1 http://test.com/" not in content


def test_sync_handles_multiple_domain_formats(tmp_hosts: Path) -> None:
    """Test blocking a domain with multiple input formats."""
    # Given
    # Create block lists with different formats of the same domain
    formats_block_list = BlockList(
        name="Formats Test",
        type=BlockType.WEBSITE,
        items=(
            "example.com",  # Plain domain
            "https://example.com/",  # With protocol and trailing slash
            "www.example.com",  # With www prefix
        ),
        enabled=True,
    )

    # When
    sync_website_blocks(State(block_lists=(formats_block_list,)))

    # Then
    content = tmp_hosts.read_text()

    # All formats should normalize to the same domains in hosts file
    # And both example.com and www.example.com should be blocked
    assert "127.0.0.1 example.com" in content
    assert "127.0.0.1 www.example.com" in content

    # Each should appear only once (no duplicates)
    assert content.count("127.0.0.1 example.com") == 1
    assert content.count("127.0.0.1 www.example.com") == 1
