from shop.discount import discount
from shop.prices import total


def receipt_line(prices, percent):
    """Return the line of the receipt."""
    word = "item" if len(prices) == 1 else "items"
    return f"{len(prices)} {word}, {percent}% off: {discount(total(prices), percent)}"
