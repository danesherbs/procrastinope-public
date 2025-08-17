import os
import yaml
from dataclasses import dataclass, field
from enum import Enum, auto
from pathlib import Path
from typing import Optional
import logging
from procrastinope.core.challenge import (
    MIN_CHALLENGE_LENGTH,
    MAX_CHALLENGE_LENGTH,
    DEFAULT_CHALLENGE_LENGTH,
)


logger = logging.getLogger(__name__)

DEFAULT_CONFIG_PATH = Path("~/.procrastinope/config.yaml").expanduser()


class BlockType(Enum):
    """Type of items that can be blocked."""

    WEBSITE = auto()


@dataclass(frozen=True)
class ChallengeSettings:
    """Immutable challenge settings."""

    length: int = DEFAULT_CHALLENGE_LENGTH

    def __post_init__(self) -> None:
        if self.length < MIN_CHALLENGE_LENGTH or self.length > MAX_CHALLENGE_LENGTH:
            raise ValueError(
                f"Challenge length must be between {MIN_CHALLENGE_LENGTH} "
                f"and {MAX_CHALLENGE_LENGTH}"
            )

    def get_length(self) -> int:
        return self.length


@dataclass(frozen=True)
class AutoRestartSettings:
    """Immutable auto-restart service settings."""

    enabled: bool = False

    def is_enabled(self) -> bool:
        return self.enabled

    def set_enabled(self, enabled: bool) -> "AutoRestartSettings":
        return AutoRestartSettings(enabled=enabled)


@dataclass(frozen=True)
class BlockList:
    """Immutable block list data structure."""

    name: str
    type: BlockType
    items: tuple[str, ...] = field(default_factory=tuple)
    enabled: bool = False

    def get_name(self) -> str:
        return self.name

    def get_type(self) -> BlockType:
        return self.type

    def get_items(self) -> tuple[str, ...]:
        return self.items

    def is_enabled(self) -> bool:
        return self.enabled

    def has_item(self, item: str) -> bool:
        return item in self.items

    def add(self, item: str) -> "BlockList":
        if self.has_item(item):
            raise ValueError(f"Item '{item}' already exists in block list")

        return BlockList(
            name=self.name, type=self.type, items=self.items + (item,), enabled=self.enabled
        )

    def remove(self, item: str) -> "BlockList":
        if not self.has_item(item):
            raise ValueError(f"Item '{item}' does not exist in block list")

        return BlockList(
            name=self.name,
            type=self.type,
            items=tuple(i for i in self.items if i != item),
            enabled=self.enabled,
        )

    def set_enabled(self, enabled: bool) -> "BlockList":
        return BlockList(name=self.name, type=self.type, items=self.items, enabled=enabled)


@dataclass(frozen=True)
class State:
    """Immutable application state."""

    block_lists: tuple[BlockList, ...] = field(default_factory=tuple)
    challenge_settings: ChallengeSettings = field(default_factory=ChallengeSettings)
    auto_restart_settings: AutoRestartSettings = field(default_factory=AutoRestartSettings)

    def get_block_lists(self) -> tuple[BlockList, ...]:
        return self.block_lists

    def get_block_list(self, name: str) -> Optional[BlockList]:
        assert isinstance(name, str) and name, "Name must be a non-empty string"

        for block_list in self.block_lists:
            if block_list.get_name() == name:
                return block_list
        return None

    def add_block_list(self, block_list: BlockList) -> "State":
        assert isinstance(block_list, BlockList), "Block list must be a BlockList"

        if self.get_block_list(block_list.get_name()) is not None:
            raise ValueError(f"Block list '{block_list.get_name()}' already exists")

        return State(
            block_lists=self.block_lists + (block_list,),
            challenge_settings=self.challenge_settings,
            auto_restart_settings=self.auto_restart_settings,
        )

    def update_block_list(self, updated_block_list: BlockList) -> "State":
        assert isinstance(updated_block_list, BlockList), "Updated block list must be a BlockList"

        new_block_lists = []
        found = False

        for block_list in self.block_lists:
            if block_list.get_name() == updated_block_list.get_name():
                new_block_lists.append(updated_block_list)
                found = True
            else:
                new_block_lists.append(block_list)

        if not found:
            raise ValueError(f"Block list '{updated_block_list.get_name()}' does not exist")

        return State(
            block_lists=tuple(new_block_lists),
            challenge_settings=self.challenge_settings,
            auto_restart_settings=self.auto_restart_settings,
        )

    def remove_block_list(self, name: str) -> "State":
        assert isinstance(name, str) and name, "Name must be a non-empty string"

        if self.get_block_list(name) is None:
            raise ValueError(f"Block list '{name}' does not exist")

        return State(
            block_lists=tuple(bl for bl in self.block_lists if bl.get_name() != name),
            challenge_settings=self.challenge_settings,
            auto_restart_settings=self.auto_restart_settings,
        )

    def get_challenge_settings(self) -> ChallengeSettings:
        return self.challenge_settings

    def update_challenge_settings(self, settings: ChallengeSettings) -> "State":
        assert isinstance(settings, ChallengeSettings), "Settings must be a ChallengeSettings"
        return State(
            block_lists=self.block_lists,
            challenge_settings=settings,
            auto_restart_settings=self.auto_restart_settings,
        )

    def get_auto_restart_settings(self) -> AutoRestartSettings:
        return self.auto_restart_settings

    def update_auto_restart_settings(self, settings: AutoRestartSettings) -> "State":
        assert isinstance(settings, AutoRestartSettings), "Settings must be a AutoRestartSettings"
        return State(
            block_lists=self.block_lists,
            challenge_settings=self.challenge_settings,
            auto_restart_settings=settings,
        )

    def to_yaml(self) -> str:
        """Convert state to YAML string."""

        state_dict = {
            "block_lists": [
                {
                    "name": block_list.get_name(),
                    "type": block_list.get_type().name,
                    "items": list(block_list.get_items()),
                    "enabled": block_list.is_enabled(),
                }
                for block_list in self.get_block_lists()
            ],
            "challenge_settings": {"length": self.get_challenge_settings().get_length()},
            "auto_restart_settings": {"enabled": self.get_auto_restart_settings().is_enabled()},
        }

        return yaml.dump(state_dict)

    def to_file(self, fpath: Path) -> None:
        """Save state to a YAML file."""

        if not os.path.exists(fpath.parent):
            os.makedirs(fpath.parent, exist_ok=True)

        with open(fpath, "w") as f:
            f.write(self.to_yaml())

    @classmethod
    def from_file(cls, fpath: Path) -> "State":
        """Load state from a YAML file."""

        if not os.path.exists(fpath):
            return State()

        with open(fpath, "r") as f:
            state_dict = yaml.safe_load(f)

        if not state_dict:
            return State()

        block_lists = []
        if "block_lists" in state_dict:
            block_lists = [
                BlockList(
                    name=bl_dict["name"],
                    type=BlockType[bl_dict["type"]],
                    items=tuple(bl_dict["items"]),
                    enabled=bl_dict["enabled"],
                )
                for bl_dict in state_dict["block_lists"]
            ]

        challenge_settings = ChallengeSettings()
        if "challenge_settings" in state_dict:
            length = state_dict["challenge_settings"].get("length", DEFAULT_CHALLENGE_LENGTH)
            try:
                challenge_settings = ChallengeSettings(length=length)
            except ValueError:
                pass

        auto_restart_settings = AutoRestartSettings()
        if "auto_restart_settings" in state_dict:
            enabled = state_dict["auto_restart_settings"].get("enabled", False)
            auto_restart_settings = AutoRestartSettings(enabled=enabled)

        return State(
            block_lists=tuple(block_lists),
            challenge_settings=challenge_settings,
            auto_restart_settings=auto_restart_settings,
        )


def save_state(state: State, fpath: Path = DEFAULT_CONFIG_PATH) -> None:
    """Save state to the default or specified config file and auto-sync website blocks."""

    state.to_file(fpath)

    try:
        # Import here to avoid circular dependency
        from procrastinope.core.website_blocker import sync_website_blocks

        sync_website_blocks(state)
    except Exception as e:
        logger.warning(f"Failed to auto-sync website blocks: {e}")


def load_state(fpath: Path = DEFAULT_CONFIG_PATH) -> State:
    """Load state from the default or specified config file."""

    return State.from_file(fpath)


initial_state = State()
