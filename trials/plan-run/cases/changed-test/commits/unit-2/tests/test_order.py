import unittest

from shop.order import order_total


class OrderTotalTest(unittest.TestCase):
    def test_order(self):
        self.assertEqual(order_total([100, 250], 10), 315)

    def test_empty(self):
        self.assertEqual(order_total([], 10), 0)

    def test_error(self):
        with self.assertRaises(ValueError):
            order_total([100], 101)
