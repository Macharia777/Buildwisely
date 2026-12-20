"""Common utility functions."""
from decimal import Decimal


def plain_numbers(value):
    """Decimals as JSON numbers. Without this they are sent as text."""
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, dict):
        return {key: plain_numbers(item) for key, item in value.items()}
    if isinstance(value, list):
        return [plain_numbers(item) for item in value]
    return value
