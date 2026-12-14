#!/usr/bin/env python
# encoding: utf-8

import datetime
import sys
import unittest

sys.path.insert(0, '.')
sys.path.insert(0, '../')

from pytime import pytime


class TestMonthShiftDayClamp(unittest.TestCase):
    """#13: a day the target month lacks is clamped, not a ValueError."""

    def test_after_one_month(self):
        self.assertEqual(pytime.after('2026-01-31', '1 month'), datetime.datetime(2026, 2, 28))
        self.assertEqual(pytime.after('2026-01-30', '1 month'), datetime.datetime(2026, 2, 28))

    def test_after_year_wrap(self):
        self.assertEqual(pytime.after('2026-11-30', '3 months'), datetime.datetime(2027, 2, 28))

    def test_before_one_month(self):
        self.assertEqual(pytime.before('2026-03-31', '1 month'), datetime.datetime(2026, 2, 28))

    def test_before_year_wrap(self):
        self.assertEqual(pytime.before('2026-01-31', '2 months'), datetime.datetime(2025, 11, 30))

    def test_leap_february_keeps_the_29th(self):
        self.assertEqual(pytime.after('2028-01-31', '1 month'), datetime.datetime(2028, 2, 29))


if __name__ == '__main__':
    unittest.main()
