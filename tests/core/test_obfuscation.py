"""Tests for PID obfuscation."""

import tempfile
from pathlib import Path

from procrastinope.core.obfuscation import encode_to_path, decode_from_path, cleanup
from hypothesis import given, strategies as st


def test_encode_decode_roundtrip_typical_pid() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        # Given
        base_dir = Path(temp_dir)
        pid = 12345

        # When
        encode_to_path(pid, base_dir)
        actual = decode_from_path(base_dir)

        # Then
        assert actual == pid


def test_encode_decode_roundtrip_small_pid() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        # Given
        base_dir = Path(temp_dir)
        pid = 1

        # When
        encode_to_path(pid, base_dir)
        actual = decode_from_path(base_dir)

        # Then
        assert actual == pid


def test_encode_decode_roundtrip_large_pid() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        # Given
        base_dir = Path(temp_dir)
        pid = 65535

        # When
        encode_to_path(pid, base_dir)
        actual = decode_from_path(base_dir)

        # Then
        assert actual == pid


def test_decode_missing_files_returns_none() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        # Given
        base_dir = Path(temp_dir)

        # When
        actual = decode_from_path(base_dir)

        # Then
        assert actual is None


def test_decode_corrupted_files_returns_none() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        # Given
        base_dir = Path(temp_dir)
        (base_dir / "auto_restart.pid").write_text("not_a_number\n123\n456\n789\n")

        # When
        actual = decode_from_path(base_dir)

        # Then
        assert actual is None


def test_encode_creates_single_pid_file_with_four_parts() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        # Given
        base_dir = Path(temp_dir)
        pid = 12345

        # When
        encode_to_path(pid, base_dir)

        # Then
        pid_file = base_dir / "auto_restart.pid"
        assert pid_file.exists()
        lines = [ln.strip() for ln in pid_file.read_text().splitlines() if ln.strip()]
        assert len(lines) >= 4
        for ln in lines[:4]:
            assert ln.isdigit()


def test_cleanup_removes_pid_file() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        # Given
        base_dir = Path(temp_dir)
        pid = 12345
        encode_to_path(pid, base_dir)

        pid_file = base_dir / "auto_restart.pid"
        assert pid_file.exists()

        # When
        cleanup(base_dir)

        # Then
        assert not pid_file.exists()


def test_cleanup_handles_missing_files_gracefully() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        # Given
        base_dir = Path(temp_dir)

        # When
        cleanup(base_dir)

        # Then - no exception should be raised


def test_deterministic_encoding() -> None:
    with tempfile.TemporaryDirectory() as temp_dir_1, tempfile.TemporaryDirectory() as temp_dir_2:

        # Given
        base_dir_1 = Path(temp_dir_1)
        base_dir_2 = Path(temp_dir_2)
        pid = 12345

        # When
        encode_to_path(pid, base_dir_1)
        encode_to_path(pid, base_dir_2)

        file_1 = (base_dir_1 / "auto_restart.pid").read_text()
        file_2 = (base_dir_2 / "auto_restart.pid").read_text()

        # Then
        assert file_1 == file_2


@given(
    pid=st.integers(min_value=1, max_value=1_000_000_000),
    num_parts=st.integers(min_value=1, max_value=10),
)
def test_encode_decode_roundtrip_property_based(pid: int, num_parts: int) -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        # Given
        base_dir = Path(temp_dir)

        # When
        encode_to_path(pid, base_dir, num_parts=num_parts)
        # Ensure parts are written in the single pid file as expected
        pid_file = base_dir / "auto_restart.pid"
        assert pid_file.exists()
        lines = [ln.strip() for ln in pid_file.read_text().splitlines() if ln.strip()]
        assert len(lines) >= num_parts
        for ln in lines[:num_parts]:
            assert ln.isdigit()

        actual = decode_from_path(base_dir)

        # Then
        assert actual is not None
        assert actual == pid
