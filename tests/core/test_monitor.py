"""Tests for file monitoring functionality."""

from pathlib import Path
from unittest.mock import Mock

import pytest

from procrastinope.core.monitor import FileEventHandler, create_config_watcher, create_hosts_watcher
from procrastinope.core.state import State, BlockList, BlockType


@pytest.fixture
def tmp_config(tmp_path: Path) -> Path:
    """Create a temporary config file."""

    config_file = tmp_path / "config.yaml"
    config_file.write_text("test config content")

    return config_file


@pytest.fixture
def tmp_hosts(tmp_path: Path) -> Path:
    """Create a temporary hosts file."""

    hosts_file = tmp_path / "hosts"
    hosts_file.write_text("127.0.0.1 localhost\n")

    return hosts_file


@pytest.fixture
def mock_state() -> State:
    """Create a mock state with a block list."""

    block_list = BlockList(
        name="Test Sites",
        type=BlockType.WEBSITE,
        items=("example.com", "test.com"),
        enabled=True,
    )

    return State(block_lists=(block_list,))


def test_file_event_handler_calls_callback_on_file_modification(tmp_path: Path) -> None:
    # Given
    test_file = tmp_path / "test.txt"
    test_file.write_text("initial content")

    callback_mock = Mock()
    handler = FileEventHandler(test_file, callback_mock)

    mock_event = Mock()
    mock_event.is_directory = False
    mock_event.src_path = str(test_file)

    # When
    handler.on_modified(mock_event)

    # Then
    callback_mock.assert_called_once_with(test_file)


def test_file_event_handler_ignores_other_files(tmp_path: Path) -> None:
    # Given
    monitored_file = tmp_path / "monitored.txt"
    other_file = tmp_path / "other.txt"
    monitored_file.write_text("content")
    other_file.write_text("content")

    callback_mock = Mock()
    handler = FileEventHandler(monitored_file, callback_mock)

    mock_event = Mock()
    mock_event.is_directory = False
    mock_event.src_path = str(other_file)

    # When
    handler.on_modified(mock_event)

    # Then
    callback_mock.assert_not_called()


def test_file_event_handler_ignores_directory_events(tmp_path: Path) -> None:
    # Given
    test_file = tmp_path / "test.txt"
    test_file.write_text("content")

    callback_mock = Mock()
    handler = FileEventHandler(test_file, callback_mock)

    mock_event = Mock()
    mock_event.is_directory = True
    mock_event.src_path = str(test_file)

    # When
    handler.on_modified(mock_event)

    # Then
    callback_mock.assert_not_called()


def test_create_config_watcher_restores_config_on_modification(
    tmp_config: Path, mock_state: State
) -> None:
    # Given
    def get_current_state() -> State:
        return mock_state

    watcher = create_config_watcher(get_current_state, tmp_config)

    tmp_config.write_text("modified content")

    mock_event = Mock()
    mock_event.is_directory = False
    mock_event.src_path = str(tmp_config)

    # When
    watcher.on_modified(mock_event)

    # Then
    content = tmp_config.read_text()
    assert "block_lists:" in content
    assert "Test Sites" in content


def test_create_hosts_watcher_restores_hosts_on_modification(
    tmp_hosts: Path, mock_state: State
) -> None:
    # Given
    def get_current_state() -> State:
        return mock_state

    watcher = create_hosts_watcher(get_current_state, tmp_hosts)

    initial_content = """127.0.0.1 localhost

# === PROCRASTINOPE START ===
127.0.0.1 example.com
::1 example.com
127.0.0.1 www.example.com
::1 www.example.com
# === PROCRASTINOPE END ===
"""
    tmp_hosts.write_text(initial_content)

    tampered_content = """127.0.0.1 localhost

# === PROCRASTINOPE START ===
127.0.0.1 hacked.com
# === PROCRASTINOPE END ===
"""
    tmp_hosts.write_text(tampered_content)

    mock_event = Mock()
    mock_event.is_directory = False
    mock_event.src_path = str(tmp_hosts)

    # When
    watcher.on_modified(mock_event)

    # Then
    content = tmp_hosts.read_text()
    assert "127.0.0.1 localhost" in content
    assert "127.0.0.1 example.com" in content
    assert "127.0.0.1 test.com" in content
    assert "127.0.0.1 www.example.com" in content
    assert "127.0.0.1 www.test.com" in content
    assert "hacked.com" not in content


def test_config_watcher_uses_current_state_dynamically(tmp_config: Path) -> None:
    # Given
    initial_state = State()
    current_state_ref = [initial_state]  # Use list to allow mutation

    def get_current_state() -> State:
        return current_state_ref[0]

    watcher = create_config_watcher(get_current_state, tmp_config)

    new_block_list = BlockList(
        name="Dynamic Sites",
        type=BlockType.WEBSITE,
        items=("dynamic.com",),
        enabled=True,
    )

    current_state_ref[0] = State(block_lists=(new_block_list,))

    mock_event = Mock()
    mock_event.is_directory = False
    mock_event.src_path = str(tmp_config)

    # When
    watcher.on_modified(mock_event)

    # Then
    content = tmp_config.read_text()
    assert "Dynamic Sites" in content
    assert "dynamic.com" in content


def test_hosts_watcher_uses_current_state_dynamically(tmp_hosts: Path) -> None:
    # Given
    initial_state = State()
    current_state_ref = [initial_state]  # Use list to allow mutation

    def get_current_state() -> State:
        return current_state_ref[0]

    watcher = create_hosts_watcher(get_current_state, tmp_hosts)

    new_block_list = BlockList(
        name="Dynamic Sites",
        type=BlockType.WEBSITE,
        items=("dynamic.com",),
        enabled=True,
    )

    current_state_ref[0] = State(block_lists=(new_block_list,))

    mock_event = Mock()
    mock_event.is_directory = False
    mock_event.src_path = str(tmp_hosts)

    # When
    watcher.on_modified(mock_event)

    # Then
    content = tmp_hosts.read_text()
    assert "127.0.0.1 dynamic.com" in content
    assert "127.0.0.1 www.dynamic.com" in content
