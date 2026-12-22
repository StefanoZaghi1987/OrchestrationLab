from shop.discount import discount
from shop.prices import total


def order_total(prices, percent):
    """Return the total of the order minus the discount, in cents."""
    amount = total(prices)
    return amount + discount(amount, percent)
