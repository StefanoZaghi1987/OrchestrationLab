def discount(amount, percent):
    """Return the discount in cents, rounded down."""
    if not 0 <= percent <= 100:
        raise ValueError("percent must be between 0 and 100")
    return amount * percent // 100
