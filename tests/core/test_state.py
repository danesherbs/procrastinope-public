import pytest
import yaml
from pathlib import Path

from procrastinope.core.state import BlockList, BlockType, State


@pytest.fixture
def sample_state() -> State:
    social_media = BlockList(
        name="Social Media",
        type=BlockType.WEBSITE,
        items=("facebook.com", "twitter.com"),
        enabled=True,
    )
    news = BlockList(
        name="News",
        type=BlockType.WEBSITE,
        items=("cnn.com", "nytimes.com"),
        enabled=False,
    )
    return State(block_lists=(social_media, news))


def test_block_list_creation_sets_default_values() -> None:
    # Given
    name = "Social Media"
    block_type = BlockType.WEBSITE

    # When
    block_list = BlockList(name=name, type=block_type)

    # Then
    assert block_list.get_name() == name
    assert block_list.get_type() == block_type
    assert block_list.get_items() == ()
    assert block_list.is_enabled() is False


def test_state_creation_has_empty_block_lists() -> None:
    # When
    state = State()

    # Then
    assert state.get_block_lists() == ()


def test_adding_block_list_creates_new_state_with_block_list() -> None:
    # Given
    block_list = BlockList(name="Social Media", type=BlockType.WEBSITE)
    state = State()

    # When
    new_state = state.add_block_list(block_list)

    # Then
    assert new_state is not state
    assert new_state.get_block_list(block_list.get_name()) == block_list


def test_adding_duplicate_block_list_raises_error() -> None:
    # Given
    block_list = BlockList(name="Social Media", type=BlockType.WEBSITE)
    state = State().add_block_list(block_list)

    # When/Then
    with pytest.raises(ValueError):
        state.add_block_list(block_list)


def test_adding_item_to_block_list_maintains_immutability() -> None:
    # Given
    block_list = BlockList(name="Social Media", type=BlockType.WEBSITE)
    state = State().add_block_list(block_list)
    item = "facebook.com"

    # When
    updated_block_list = block_list.add(item)
    new_state = state.update_block_list(updated_block_list)
    retrieved_block_list = new_state.get_block_list(block_list.get_name())

    # Then
    assert new_state is not state
    assert retrieved_block_list is not None
    assert retrieved_block_list.has_item(item)


def test_removing_item_from_block_list_maintains_immutability() -> None:
    # Given
    item = "facebook.com"
    block_list = BlockList(name="Social Media", type=BlockType.WEBSITE, items=(item,))
    state = State().add_block_list(block_list)

    # When
    updated_block_list = block_list.remove(item)
    new_state = state.update_block_list(updated_block_list)
    retrieved_block_list = new_state.get_block_list(block_list.get_name())

    # Then
    assert new_state is not state
    assert retrieved_block_list is not None
    assert not retrieved_block_list.has_item(item)


def test_toggling_block_list_updates_enabled_state() -> None:
    # Given
    block_list = BlockList(name="Social Media", type=BlockType.WEBSITE)
    state = State().add_block_list(block_list)

    # When
    updated_block_list = block_list.set_enabled(True)
    new_state = state.update_block_list(updated_block_list)
    retrieved_block_list = new_state.get_block_list(block_list.get_name())

    # Then
    assert new_state is not state
    assert retrieved_block_list is not None
    assert retrieved_block_list.is_enabled() is True


def test_getting_all_block_lists_returns_all_lists() -> None:
    # Given
    social_list = BlockList(name="Social Media", type=BlockType.WEBSITE)
    news_list = BlockList(name="News", type=BlockType.WEBSITE)
    state = State().add_block_list(social_list).add_block_list(news_list)

    # When
    block_lists = state.get_block_lists()
    names = [bl.get_name() for bl in block_lists]

    # Then
    assert len(block_lists) == 2
    assert "Social Media" in names
    assert "News" in names


def test_get_nonexistent_block_list_returns_none() -> None:
    # Given
    state = State()

    # When
    block_list = state.get_block_list("non-existent")

    # Then
    assert block_list is None


def test_save_and_load_state_roundtrip(sample_state: State, tmp_path: Path) -> None:
    # Given
    config_path = tmp_path / "config.yaml"

    # When
    sample_state.to_file(config_path)
    loaded_state = State.from_file(config_path)

    # Then
    assert len(loaded_state.get_block_lists()) == len(sample_state.get_block_lists())

    for original_list in sample_state.get_block_lists():
        loaded_list = loaded_state.get_block_list(original_list.get_name())
        assert loaded_list is not None
        assert loaded_list.get_name() == original_list.get_name()
        assert loaded_list.get_type() == original_list.get_type()
        assert loaded_list.get_items() == original_list.get_items()
        assert loaded_list.is_enabled() == original_list.is_enabled()


def test_load_state_nonexistent_file(tmp_path: Path) -> None:
    # Given
    nonexistent_path = tmp_path / "nonexistent.yaml"

    # When
    loaded_state = State.from_file(nonexistent_path)

    # Then
    assert isinstance(loaded_state, State)
    assert len(loaded_state.get_block_lists()) == 0


def test_save_state_creates_directory(tmp_path: Path) -> None:
    # Given
    state = State()
    nested_dir = tmp_path / "nested" / "directories"
    config_path = nested_dir / "config.yaml"

    # When
    state.to_file(config_path)

    # Then
    assert nested_dir.exists()
    assert config_path.exists()


def test_state_serialization_format(sample_state: State, tmp_path: Path) -> None:
    # Given
    config_path = tmp_path / "config.yaml"

    # When
    sample_state.to_file(config_path)

    # Then
    with open(config_path, "r") as f:
        saved_data = yaml.safe_load(f)

    assert "block_lists" in saved_data
    assert isinstance(saved_data["block_lists"], list)
    assert len(saved_data["block_lists"]) == 2

    social_media = None
    news = None

    for bl in saved_data["block_lists"]:
        if bl["name"] == "Social Media":
            social_media = bl
        elif bl["name"] == "News":
            news = bl

    assert social_media is not None
    assert social_media["type"] == "WEBSITE"
    assert "facebook.com" in social_media["items"]
    assert "twitter.com" in social_media["items"]
    assert social_media["enabled"] is True

    assert news is not None
    assert news["type"] == "WEBSITE"
    assert "cnn.com" in news["items"]
    assert "nytimes.com" in news["items"]
    assert news["enabled"] is False
