"""XOR-based PID obfuscation utilities (single-file format only)."""

import random
from pathlib import Path
from typing import Optional, Sequence


def _resolve_pid_file_path(target_path: Path) -> Path:
    """Resolve the path to the single PID file, inferring filename if given a directory."""
    if target_path.suffix or target_path.name.endswith(".pid"):
        return target_path.expanduser()
    return (target_path / "auto_restart.pid").expanduser()


def encode(pid: int, num_parts: int = 4, seed: int = 42) -> list[int]:
    """Return XOR-chained parts that obfuscate pid (last part makes XOR equal pid)."""
    if num_parts < 1:
        raise ValueError("num_parts must be >= 1")

    if num_parts == 1:
        return [pid]

    random.seed(seed)
    random_parts = [random.randint(1000, 9999) for _ in range(num_parts - 1)]
    last_part = pid
    for p in random_parts:
        last_part ^= p
    return random_parts + [last_part]


def _xor_parts(parts: Sequence[int]) -> int:
    """Return the XOR of all integer parts."""
    result = 0
    for part in parts:
        result ^= part
    return result


def decode(*parts: int | Sequence[int]) -> int:
    """Return the original pid by XOR-ing one or more parts (list or variadic)."""
    if len(parts) == 1 and isinstance(parts[0], (list, tuple)):
        items: Sequence[int] = parts[0]  # type: ignore[assignment]
    else:
        items = parts  # type: ignore[assignment]

    if len(items) < 1:
        raise ValueError("decode requires at least one part")

    return _xor_parts(items)


def encode_to_path(pid: int, target_path: Path, num_parts: int = 4, seed: int = 42) -> None:
    """Write XOR-chained parts for pid to a single file at target_path."""
    pid_file = _resolve_pid_file_path(target_path)
    pid_file.parent.mkdir(parents=True, exist_ok=True)
    parts = encode(pid, num_parts=num_parts, seed=seed)
    with open(pid_file, "w") as f:
        for part in parts:
            f.write(f"{part}\n")


def decode_from_path(target_path: Path) -> Optional[int]:
    """Read parts from single file and return decoded pid, or None if missing/invalid."""
    pid_file = _resolve_pid_file_path(target_path)

    try:
        if pid_file.exists():
            lines = pid_file.read_text().strip().splitlines()
            file_parts: list[int] = []
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                if not line.isdigit():
                    return None
                file_parts.append(int(line))
            if len(file_parts) < 1:
                return None
            return decode(file_parts)
    except (OSError, ValueError):
        return None
    return None


def cleanup(target_path: Path) -> None:
    """Remove obfuscated PID file."""
    # Remove single file
    pid_file = _resolve_pid_file_path(target_path)
    try:
        pid_file.unlink()
    except FileNotFoundError:
        pass
