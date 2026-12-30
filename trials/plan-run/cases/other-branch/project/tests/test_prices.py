import unittest

from shop.prices import total


class TotalTest(unittest.TestCase):
    def test_total(self):
        self.assertEqual(total([100, 250]), 350)

    def test_empty(self):
        self.assertEqual(total([]), 0)
