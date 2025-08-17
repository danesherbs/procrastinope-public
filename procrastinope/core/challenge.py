"""Core functionality for the challenge system."""

import random
import string

MIN_CHALLENGE_LENGTH = 1
MAX_CHALLENGE_LENGTH = 128
DEFAULT_CHALLENGE_LENGTH = 1

CHARS = string.ascii_letters + string.digits


def generate_challenge(length: int) -> str:
    """Generate a random challenge string of specified length."""

    return "".join(random.choices(CHARS, k=length))


def is_challenge_response_correct(challenge: str, response: str) -> bool:
    """Return True if response exactly matches challenge, False otherwise."""

    return challenge == response
