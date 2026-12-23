def parse(text):
    """Return the cents of a text such as 12.50."""
    whole, _, part = text.partition(".")
    return int(whole) * 100 + int(part.ljust(2, "0")[:2] or 0)
