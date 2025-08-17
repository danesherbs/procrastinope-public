"""Tests for the challenge system."""

import pytest
import re

from procrastinope.core.state import State, ChallengeSettings
from procrastinope.core.challenge import (
    generate_challenge,
    is_challenge_response_correct,
    DEFAULT_CHALLENGE_LENGTH,
    MIN_CHALLENGE_LENGTH,
    MAX_CHALLENGE_LENGTH,
)


def test_challenge_settings_defaults() -> None:
    """Test default challenge settings."""
    # When
    settings = ChallengeSettings()

    # Then
    assert settings.get_length() == DEFAULT_CHALLENGE_LENGTH
    assert MIN_CHALLENGE_LENGTH <= settings.get_length() <= MAX_CHALLENGE_LENGTH


def test_challenge_settings_custom_length() -> None:
    """Test custom challenge length settings."""
    # Given
    custom_length = 20

    # When
    settings = ChallengeSettings(length=custom_length)

    # Then
    assert settings.get_length() == custom_length


def test_challenge_settings_invalid_length_too_small() -> None:
    """Test that challenge length less than minimum raises ValueError."""
    # Given
    invalid_length = MIN_CHALLENGE_LENGTH - 1

    # When/Then
    with pytest.raises(ValueError):
        ChallengeSettings(length=invalid_length)


def test_challenge_settings_invalid_length_too_large() -> None:
    """Test that challenge length more than maximum raises ValueError."""
    # Given
    invalid_length = MAX_CHALLENGE_LENGTH + 1

    # When/Then
    with pytest.raises(ValueError):
        ChallengeSettings(length=invalid_length)


def test_challenge_settings_stored_in_state() -> None:
    """Test that challenge settings are stored in state."""
    # Given
    settings = ChallengeSettings(length=20)

    # When
    state = State(challenge_settings=settings)

    # Then
    assert state.get_challenge_settings() == settings
    assert state.get_challenge_settings().get_length() == 20


def test_generate_challenge_returns_correct_length() -> None:
    """Test generate challenge returns string of correct length."""
    # Given
    length = 15

    # When
    challenge = generate_challenge(length)

    # Then
    assert len(challenge) == length


def test_generate_challenge_with_custom_length() -> None:
    """Test generate challenge uses custom length parameter."""
    # Given
    custom_length = 25

    # When
    challenge = generate_challenge(custom_length)

    # Then
    assert len(challenge) == custom_length


def test_generate_challenge_includes_mixed_characters() -> None:
    """Test generate challenge includes mixed case and numbers."""
    # Given
    length = 64  # Maximum length to likely include variety

    # When
    challenge = generate_challenge(length)

    # Then
    assert re.search(r"[a-z]", challenge), "Challenge should include lowercase letters"
    assert re.search(r"[A-Z]", challenge), "Challenge should include uppercase letters"
    assert re.search(r"[0-9]", challenge), "Challenge should include numbers"


def test_is_challenge_response_correct_with_correct_input() -> None:
    """Test challenge validation with correct response."""
    # Given
    challenge = "Ab1XyZ"
    response = "Ab1XyZ"

    # When
    result = is_challenge_response_correct(challenge, response)

    # Then
    assert result is True


def test_is_challenge_response_correct_with_incorrect_input() -> None:
    """Test challenge validation with incorrect response."""
    # Given
    challenge = "Ab1XyZ"
    response = "Ab1XyY"  # One character different

    # When
    result = is_challenge_response_correct(challenge, response)

    # Then
    assert result is False


def test_is_challenge_response_correct_is_case_sensitive() -> None:
    """Test challenge validation is case sensitive."""
    # Given
    challenge = "Ab1XyZ"
    response = "ab1xyz"  # Same characters but wrong case

    # When
    result = is_challenge_response_correct(challenge, response)

    # Then
    assert result is False


def test_update_challenge_settings() -> None:
    """Test updating challenge settings in state."""
    # Given
    original_settings = ChallengeSettings(length=10)
    state = State(challenge_settings=original_settings)
    new_settings = ChallengeSettings(length=20)

    # When
    new_state = state.update_challenge_settings(new_settings)

    # Then
    assert new_state is not state  # Should return new immutable state
    assert new_state.get_challenge_settings().get_length() == 20
    assert state.get_challenge_settings().get_length() == 10  # Original unchanged
