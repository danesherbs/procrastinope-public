"""Tests for HostsFile abstraction."""

from procrastinope.core.hosts_file import (
    HostsEntry,
    HostsFile,
    create_block_entry,
)


def test_create_block_entry_for_regular_domain() -> None:
    """Test creating block entries for regular domain."""
    # Given
    domain = "facebook.com"
    expected = [
        HostsEntry("127.0.0.1", "facebook.com", is_managed=True),
        HostsEntry("::1", "facebook.com", is_managed=True),
        HostsEntry("127.0.0.1", "www.facebook.com", is_managed=True),
        HostsEntry("::1", "www.facebook.com", is_managed=True),
    ]

    # When
    actual = create_block_entry(domain)

    # Then
    assert actual == expected


def test_create_block_entry_for_www_domain() -> None:
    """Test creating block entries for www domain doesn't duplicate."""
    # Given
    domain = "www.facebook.com"
    expected = [
        HostsEntry("127.0.0.1", "www.facebook.com", is_managed=True),
        HostsEntry("::1", "www.facebook.com", is_managed=True),
    ]

    # When
    actual = create_block_entry(domain)

    # Then
    assert actual == expected


def test_hosts_file_from_str_with_managed_section() -> None:
    """Test parsing hosts file from string marks managed entries."""
    # Given
    content = """127.0.0.1 localhost
::1 localhost

# === PROCRASTINOPE START ===
127.0.0.1 facebook.com
127.0.0.1 www.facebook.com
# === PROCRASTINOPE END ===

# Other entries
127.0.0.1 example.com"""

    expected = [
        HostsEntry("127.0.0.1", "localhost", is_managed=False),
        HostsEntry("::1", "localhost", is_managed=False),
        HostsEntry("127.0.0.1", "facebook.com", is_managed=True),
        HostsEntry("127.0.0.1", "www.facebook.com", is_managed=True),
        HostsEntry("127.0.0.1", "example.com", is_managed=False),
    ]

    # When
    actual = HostsFile.from_str(content)

    # Then
    assert actual.entries == expected


def test_hosts_file_from_str_without_managed_section() -> None:
    """Test parsing hosts file from string with no managed section."""
    # Given
    content = """127.0.0.1 localhost
::1 localhost"""
    expected = [
        HostsEntry("127.0.0.1", "localhost", is_managed=False),
        HostsEntry("::1", "localhost", is_managed=False),
    ]

    # When
    actual = HostsFile.from_str(content)

    # Then
    assert actual.entries == expected


def test_hosts_file_to_str_with_managed_entries() -> None:
    """Test rendering hosts file to string with managed entries."""
    # Given
    hosts_file = HostsFile(
        [
            HostsEntry("127.0.0.1", "localhost", is_managed=False),
            HostsEntry("::1", "localhost", is_managed=False),
            HostsEntry("127.0.0.1", "facebook.com", is_managed=True),
            HostsEntry("127.0.0.1", "www.facebook.com", is_managed=True),
        ]
    )
    expected = """127.0.0.1 localhost
::1 localhost

# === PROCRASTINOPE START ===
127.0.0.1 facebook.com
127.0.0.1 www.facebook.com
# === PROCRASTINOPE END ===
"""

    # When
    actual = hosts_file.to_str()

    # Then
    assert actual == expected


def test_hosts_file_to_str_without_managed_entries() -> None:
    """Test rendering hosts file to string without managed entries."""
    # Given
    hosts_file = HostsFile(
        [
            HostsEntry("127.0.0.1", "localhost", is_managed=False),
            HostsEntry("::1", "localhost", is_managed=False),
        ]
    )
    expected = """127.0.0.1 localhost
::1 localhost"""

    # When
    actual = hosts_file.to_str()

    # Then
    assert actual == expected


def test_hosts_file_add_single_entry() -> None:
    """Test adding single entry to hosts file."""
    # Given
    original = HostsFile([HostsEntry("127.0.0.1", "localhost", is_managed=False)])
    new_entry = HostsEntry("127.0.0.1", "facebook.com", is_managed=True)
    expected = [
        HostsEntry("127.0.0.1", "localhost", is_managed=False),
        HostsEntry("127.0.0.1", "facebook.com", is_managed=True),
    ]

    # When
    actual = original.add(new_entry)

    # Then
    assert actual.entries == expected


def test_hosts_file_add_multiple_entries() -> None:
    """Test adding multiple entries to hosts file."""
    # Given
    original = HostsFile([HostsEntry("127.0.0.1", "localhost", is_managed=False)])
    new_entries = [
        HostsEntry("127.0.0.1", "facebook.com", is_managed=True),
        HostsEntry("127.0.0.1", "twitter.com", is_managed=True),
    ]
    expected = [
        HostsEntry("127.0.0.1", "localhost", is_managed=False),
        HostsEntry("127.0.0.1", "facebook.com", is_managed=True),
        HostsEntry("127.0.0.1", "twitter.com", is_managed=True),
    ]

    # When
    actual = original.add(new_entries)

    # Then
    assert actual.entries == expected


def test_hosts_file_remove_entries() -> None:
    """Test removing entries matching predicate."""
    # Given
    original = HostsFile(
        [
            HostsEntry("127.0.0.1", "localhost", is_managed=False),
            HostsEntry("127.0.0.1", "facebook.com", is_managed=True),
            HostsEntry("127.0.0.1", "twitter.com", is_managed=True),
        ]
    )
    expected = [HostsEntry("127.0.0.1", "localhost", is_managed=False)]

    # When
    actual = original.remove(lambda e: e.is_managed)

    # Then
    assert actual.entries == expected


def test_hosts_file_replace_entries() -> None:
    """Test replacing entries matching predicate."""
    # Given
    original = HostsFile(
        [
            HostsEntry("127.0.0.1", "localhost", is_managed=False),
            HostsEntry("127.0.0.1", "facebook.com", is_managed=True),
            HostsEntry("127.0.0.1", "twitter.com", is_managed=True),
        ]
    )
    new_entries = [HostsEntry("127.0.0.1", "instagram.com", is_managed=True)]
    expected = [
        HostsEntry("127.0.0.1", "localhost", is_managed=False),
        HostsEntry("127.0.0.1", "instagram.com", is_managed=True),
    ]

    # When
    actual = original.replace(lambda e: e.is_managed, new_entries)

    # Then
    assert actual.entries == expected
