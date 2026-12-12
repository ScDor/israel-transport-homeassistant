"""Request key generation."""

import datetime


def encrypt_key() -> str:
    """Use the host-local calendar date for the daily request key."""
    key = "natan"
    return "".join(
        chr(ord(char) ^ ord(key[i % len(key)]))
        for i, char in enumerate(datetime.date.today().isoformat())  # noqa: DTZ011
    )
