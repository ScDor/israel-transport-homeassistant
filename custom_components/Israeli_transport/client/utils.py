"""Request key generation."""

# Preserve the existing module binding used for the daily key.
import datetime  # noqa: ICN001


def encrypt_key() -> str:
    """Use the host-local calendar date for the daily request key."""
    key = "natan"
    return "".join(
        chr(ord(char) ^ ord(key[i % len(key)]))
        for i, char in enumerate(datetime.date.today().isoformat())  # noqa: DTZ011
    )
