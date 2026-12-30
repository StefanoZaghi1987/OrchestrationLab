import unittest

from shop.receipt import receipt_line


class ReceiptLineTest(unittest.TestCase):
    def test_lines(self):
        self.assertEqual(receipt_line([630], 50), "1 item, 50% off: 315")
        self.assertEqual(receipt_line([130, 500], 50), "2 items, 50% off: 315")
        self.assertEqual(receipt_line([], 50), "0 items, 50% off: 0")
