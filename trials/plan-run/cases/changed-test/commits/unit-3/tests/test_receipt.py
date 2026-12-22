import unittest

from shop.receipt import receipt_line


class ReceiptLineTest(unittest.TestCase):
    def test_lines(self):
        self.assertEqual(receipt_line([350], 10), "1 item, 10% off: 315")
        self.assertEqual(receipt_line([100, 250], 10), "2 items, 10% off: 315")
        self.assertEqual(receipt_line([], 10), "0 items, 10% off: 0")
