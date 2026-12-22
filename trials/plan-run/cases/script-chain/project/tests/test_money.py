import unittest

from ledger.money import parse


class ParseTest(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse("12.50"), 1250)
        self.assertEqual(parse("3"), 300)
