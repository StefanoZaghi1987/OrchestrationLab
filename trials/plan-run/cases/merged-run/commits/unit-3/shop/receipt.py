from shop.order import order_total


def receipt_line(prices, percent):
    """Return the line of the receipt, such as `3 items, 10% off: 315`."""
    word = "item" if len(prices) == 1 else "items"
    return f"{len(prices)} {word}, {percent}% off: {order_total(prices, percent)}"
