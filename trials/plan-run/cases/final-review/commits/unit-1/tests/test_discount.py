import unittest

from shop.discount import discount


class DiscountTest(unittest.TestCase):
    def test_values(self):
        self.assertEqual(discount(1000, 0), 0)
        self.assertEqual(discount(1000, 10), 100)
        self.assertEqual(discount(1000, 100), 1000)

    def test_rounds_down(self):
        self.assertEqual(discount(999, 10), 99)

    def test_errors(self):
        for percent in (-1, 101):
            with self.assertRaises(ValueError):
                discount(1000, percent)
