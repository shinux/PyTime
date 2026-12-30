#!/usr/bin/env python
# encoding: utf-8

import datetime
import sys
import unittest
from unittest import mock

sys.path.insert(0, '.')
sys.path.insert(0, '../')

import pytime as pytime_pkg
from pytime import CanNotFormatError, pytime


class TestDynamicCurrentTime(unittest.TestCase):
    """Default date/time arguments must resolve dynamically, not freeze at import."""

    def test_today_tomorrow_yesterday_follow_clock(self):
        fake_day = datetime.date(2030, 7, 15)
        with mock.patch.object(pytime, '_today', return_value=fake_day):
            self.assertEqual(pytime.today(), fake_day)
            self.assertEqual(pytime.tomorrow(), datetime.date(2030, 7, 16))
            self.assertEqual(pytime.yesterday(), datetime.date(2030, 7, 14))
            self.assertEqual(pytime.last_day(), datetime.date(2030, 7, 31))
            self.assertEqual(pytime.midnight(), datetime.datetime(2030, 7, 15, 0, 0, 0))
            self.assertEqual(pytime.this_week(), (datetime.date(2030, 7, 15), datetime.date(2030, 7, 22)))
            self.assertEqual(pytime.this_month(), (datetime.date(2030, 7, 1), datetime.date(2030, 8, 1)))
            self.assertEqual(pytime.new_year(), datetime.date(2030, 1, 1))

    def test_today_leap_day_clamps_non_leap_year(self):
        with mock.patch.object(pytime, '_today', return_value=datetime.date(2024, 2, 29)):
            self.assertEqual(pytime.today(2025), datetime.date(2025, 2, 28))
            self.assertEqual(pytime.today(2028), datetime.date(2028, 2, 29))


class TestOffsetBackwardsCompatAndShift(unittest.TestCase):
    """before()/after() keep legacy midnight default; keep_time=True and shift() preserve time."""

    def test_before_after_legacy_default_and_keep_time(self):
        # Legacy default truncates time-of-day to 00:00:00
        self.assertEqual(
            pytime.before('2026-05-17 14:30:00', '1 hour'),
            datetime.datetime(2026, 5, 16, 23, 0, 0),
        )
        self.assertEqual(
            pytime.after('2026-05-17 14:30:00', '1 hour'),
            datetime.datetime(2026, 5, 17, 1, 0, 0),
        )
        # Opt-in keep_time=True preserves time-of-day
        self.assertEqual(
            pytime.before('2026-05-17 14:30:00', '1 hour', keep_time=True),
            datetime.datetime(2026, 5, 17, 13, 30, 0),
        )
        self.assertEqual(
            pytime.after('2026-05-17 14:30:00', '1 hour', keep_time=True),
            datetime.datetime(2026, 5, 17, 15, 30, 0),
        )

    def test_after_with_no_diff(self):
        self.assertEqual(pytime.after('2026-05-17'), datetime.datetime(2026, 5, 17, 0, 0, 0))

    def test_leap_day_year_and_multi_month_shifts(self):
        self.assertEqual(pytime.after('2024-02-29', '1 year'), datetime.datetime(2025, 2, 28))
        self.assertEqual(pytime.before('2024-02-29', '1 year'), datetime.datetime(2023, 2, 28))
        self.assertEqual(pytime.after('2024-02-29', '12 months'), datetime.datetime(2025, 2, 28))
        self.assertEqual(pytime.after('2024-02-29', '13 months'), datetime.datetime(2025, 3, 29))

    def test_shift_preserves_time_and_handles_signs(self):
        self.assertEqual(
            pytime.shift('2026-01-31 14:30:15', '+1 month'),
            datetime.datetime(2026, 2, 28, 14, 30, 15),
        )
        self.assertEqual(
            pytime.shift('2026-01-31 14:30:15', '-2 hours 30 minutes'),
            datetime.datetime(2026, 1, 31, 12, 0, 15),
        )
        self.assertEqual(
            pytime.shift('2026-01-31 14:30:15', '1 day'),
            datetime.datetime(2026, 2, 1, 14, 30, 15),
        )


class TestParsingExtensions(unittest.TestCase):
    """Time strings and ISO 8601 datetimes parse cleanly."""

    def test_parse_time(self):
        self.assertEqual(pytime.parse('23:23:23'), datetime.time(23, 23, 23))
        self.assertEqual(pytime.parse('23:23:23.123456'), datetime.time(23, 23, 23, 123456))
        self.assertEqual(pytime.parse(' 23:23:23 '), datetime.time(23, 23, 23))
        self.assertEqual(pytime.parse('23:23'), datetime.time(23, 23, 0))
        self.assertEqual(pytime.parse('5:14'), datetime.time(5, 14, 0))
        self.assertEqual(pytime.parse('5:2'), datetime.time(5, 2, 0))
        with self.assertRaises(CanNotFormatError):
            pytime.parse('25:99')

    def test_parse_iso8601(self):
        self.assertEqual(
            pytime.parse('2026-12-14T18:30:00'),
            datetime.datetime(2026, 12, 14, 18, 30, 0),
        )
        self.assertEqual(
            pytime.parse('2026-12-14T18:30:00Z'),
            datetime.datetime(2026, 12, 14, 18, 30, 0, tzinfo=datetime.timezone.utc),
        )
        tz_plus8 = datetime.timezone(datetime.timedelta(hours=8))
        self.assertEqual(
            pytime.parse('2026-12-14T18:30:00+08:00'),
            datetime.datetime(2026, 12, 14, 18, 30, 0, tzinfo=tz_plus8),
        )
        self.assertEqual(
            pytime.parse('2026-12-14T18:30:00+0800'),
            datetime.datetime(2026, 12, 14, 18, 30, 0, tzinfo=tz_plus8),
        )
        self.assertEqual(
            pytime.parse('2026-12-14 18:30+08:00'),
            datetime.datetime(2026, 12, 14, 18, 30, 0, tzinfo=tz_plus8),
        )
        self.assertEqual(
            pytime.parse('2026-12-14 18:30:00.123456'),
            datetime.datetime(2026, 12, 14, 18, 30, 0, 123456),
        )

    def test_parse_datetime_without_seconds(self):
        expected = datetime.datetime(2026, 12, 14, 18, 30)
        self.assertEqual(pytime.parse('2026-12-14T18:30'), expected)
        self.assertEqual(pytime.parse('2026-12-14 18:30'), expected)

    def test_parse_datetime_and_date_edge_cases(self):
        # Single-digit month/day/hour, non-hyphen separators, microseconds, extra whitespace
        cases = [
            (' 2026-12-14 18:30:00 ', datetime.datetime(2026, 12, 14, 18, 30, 0)),
            (' 2026-12-14  18:30 ', datetime.datetime(2026, 12, 14, 18, 30, 0)),
            ('2015-5-1 23:23:23', datetime.datetime(2015, 5, 1, 23, 23, 23)),
            ('2015-5-17 23:23', datetime.datetime(2015, 5, 17, 23, 23, 0)),
            ('2026-12-14 8:30', datetime.datetime(2026, 12, 14, 8, 30, 0)),
            ('2026/12/14 18:30:00', datetime.datetime(2026, 12, 14, 18, 30, 0)),
            ('2026/12/14 18:30', datetime.datetime(2026, 12, 14, 18, 30, 0)),
            ('2026.12.14 18:30:00', datetime.datetime(2026, 12, 14, 18, 30, 0)),
            ('2026.12.14 18:30:00.123456', datetime.datetime(2026, 12, 14, 18, 30, 0, 123456)),
            ('5/17/2015 18:30', datetime.datetime(2015, 5, 17, 18, 30, 0)),
            (' 2026-12-14 ', datetime.date(2026, 12, 14)),
            (' 2015/5/1 ', datetime.date(2015, 5, 1)),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                self.assertEqual(pytime.parse(raw), expected)

        # Invalid date/datetime/empty strings consistently raise CanNotFormatError
        for bad in ('', '   ', '2026-12', '2026-99-99', '2026-99-99 18:30:00', '2015-5-17 25:99:00'):
            with self.subTest(bad=bad):
                with self.assertRaises(CanNotFormatError):
                    pytime.parse(bad)


class TestNewHelpersAndTopLevelExports(unittest.TestCase):
    """Test new quarter/year/workday/timezone/humanize helpers and package exports."""

    def test_top_level_exports_and_legacy_submodule(self):
        self.assertIs(pytime_pkg.parse, pytime.parse)
        self.assertIs(pytime_pkg.shift, pytime.shift)
        self.assertIs(pytime_pkg.pytime, pytime)

    def test_quarter_ranges(self):
        d = datetime.date(2026, 2, 15)  # Q1
        self.assertEqual(pytime.this_quarter(d), (datetime.date(2026, 1, 1), datetime.date(2026, 4, 1)))
        self.assertEqual(pytime.this_quarter(d, True), (datetime.date(2026, 1, 1), datetime.date(2026, 3, 31)))
        self.assertEqual(pytime.last_quarter(d), (datetime.date(2025, 10, 1), datetime.date(2026, 1, 1)))
        self.assertEqual(pytime.last_quarter(d, True), (datetime.date(2025, 10, 1), datetime.date(2025, 12, 31)))
        self.assertEqual(pytime.next_quarter(d), (datetime.date(2026, 4, 1), datetime.date(2026, 7, 1)))
        self.assertEqual(pytime.next_quarter(d, True), (datetime.date(2026, 4, 1), datetime.date(2026, 6, 30)))

        # Q4 -> next year Q1 wrap
        q4 = datetime.date(2026, 11, 10)
        self.assertEqual(pytime.next_quarter(q4), (datetime.date(2027, 1, 1), datetime.date(2027, 4, 1)))

    def test_year_ranges(self):
        d = datetime.date(2026, 6, 15)
        self.assertEqual(pytime.this_year(d), (datetime.date(2026, 1, 1), datetime.date(2027, 1, 1)))
        self.assertEqual(pytime.this_year(d, True), (datetime.date(2026, 1, 1), datetime.date(2026, 12, 31)))
        self.assertEqual(pytime.last_year(d), (datetime.date(2025, 1, 1), datetime.date(2026, 1, 1)))
        self.assertEqual(pytime.last_year(d, True), (datetime.date(2025, 1, 1), datetime.date(2025, 12, 31)))
        self.assertEqual(pytime.next_year(d), (datetime.date(2027, 1, 1), datetime.date(2028, 1, 1)))
        self.assertEqual(pytime.next_year(d, True), (datetime.date(2027, 1, 1), datetime.date(2027, 12, 31)))

    def test_day_boundaries_and_workdays(self):
        self.assertEqual(pytime.start_of_day('2026-12-14 15:20:00'), datetime.datetime(2026, 12, 14, 0, 0, 0))
        self.assertEqual(
            pytime.end_of_day('2026-12-14'),
            datetime.datetime(2026, 12, 14, 23, 59, 59, 999999),
        )
        # 2026-12-11 (Fri) .. 2026-12-14 (Mon) -> only Mon and Fri are workdays
        self.assertEqual(
            pytime.workdays_range('2026-12-11', '2026-12-14'),
            [datetime.date(2026, 12, 14), datetime.date(2026, 12, 11)],
        )

    def test_to_timezone(self):
        shanghai = pytime.to_timezone('2026-12-14T10:00:00Z', 'Asia/Shanghai')
        self.assertEqual(shanghai.hour, 18)
        self.assertEqual(shanghai.date(), datetime.date(2026, 12, 14))

        naive_converted = pytime.to_timezone('2026-12-14 10:00:00', 'Asia/Shanghai', assume_tz='UTC')
        self.assertEqual(naive_converted.hour, 18)
        self.assertEqual(pytime.to_tz('2026-12-14T10:00:00Z', 'Asia/Shanghai'), shanghai)

    def test_humanize(self):
        base = datetime.datetime(2026, 12, 14, 12, 0, 0)
        self.assertEqual(pytime.humanize(base + datetime.timedelta(seconds=10), base), 'just now')
        self.assertEqual(pytime.humanize(base - datetime.timedelta(minutes=5), base), '5 minutes ago')
        self.assertEqual(pytime.humanize(base + datetime.timedelta(hours=2), base), 'in 2 hours')
        self.assertEqual(pytime.humanize(base - datetime.timedelta(days=1), base), 'yesterday')
        self.assertEqual(pytime.humanize(base + datetime.timedelta(days=1), base), 'tomorrow')
        self.assertEqual(pytime.humanize(base - datetime.timedelta(days=5), base), '5 days ago')
        self.assertEqual(pytime.humanize(base + datetime.timedelta(days=65), base), 'in 2 months')
        self.assertEqual(pytime.humanize(base - datetime.timedelta(days=800), base), '2 years ago')
        # Direct timedelta inputs
        self.assertEqual(pytime.humanize(datetime.timedelta(seconds=20)), 'just now')
        self.assertEqual(pytime.humanize(datetime.timedelta(hours=-2)), '2 hours ago')
        self.assertEqual(pytime.humanize(datetime.timedelta(days=3)), 'in 3 days')


class TestNaturalLanguageParsing(unittest.TestCase):
    """Test parse_natural() and parse() integration with natural-language phrases."""

    def test_keywords(self):
        ref = datetime.datetime(2026, 12, 16, 10, 30, 0)  # Wednesday
        self.assertEqual(pytime.parse_natural('now', base=ref), ref)
        self.assertEqual(pytime.parse_natural('today', base=ref), datetime.date(2026, 12, 16))
        self.assertEqual(pytime.parse_natural('yesterday', base=ref), datetime.date(2026, 12, 15))
        self.assertEqual(pytime.parse_natural('tomorrow', base=ref), datetime.date(2026, 12, 17))
        self.assertEqual(pytime.parse_natural('the day before yesterday', base=ref), datetime.date(2026, 12, 14))
        self.assertEqual(pytime.parse_natural('the day after tomorrow', base=ref), datetime.date(2026, 12, 18))

    def test_relative_offsets_and_clamping(self):
        ref = datetime.datetime(2026, 12, 16, 10, 30, 0)
        self.assertEqual(pytime.parse_natural('2 days ago', base=ref), datetime.date(2026, 12, 14))
        self.assertEqual(pytime.parse_natural('a week ago', base=ref), datetime.date(2026, 12, 9))
        self.assertEqual(pytime.parse_natural('an hour ago', base=ref), datetime.datetime(2026, 12, 16, 9, 30, 0))
        self.assertEqual(pytime.parse_natural('in 3 days', base=ref), datetime.date(2026, 12, 19))
        self.assertEqual(
            pytime.parse_natural('in two hours and 30 minutes', base=ref),
            datetime.datetime(2026, 12, 16, 13, 0, 0),
        )
        self.assertEqual(pytime.parse_natural('5 days from now', base=ref), datetime.date(2026, 12, 21))
        self.assertEqual(pytime.parse_natural('3 hours later', base=ref), datetime.datetime(2026, 12, 16, 13, 30, 0))
        # Month/year day clamping
        self.assertEqual(pytime.parse_natural('1 month ago', base='2026-03-31'), datetime.date(2026, 2, 28))
        self.assertEqual(pytime.parse_natural('1 year ago', base='2024-02-29'), datetime.date(2023, 2, 28))

    def test_weekdays_and_periods(self):
        wed = datetime.date(2026, 12, 16)  # Wednesday
        self.assertEqual(pytime.parse_natural('next monday', base=wed), datetime.date(2026, 12, 21))
        self.assertEqual(pytime.parse_natural('last friday', base=wed), datetime.date(2026, 12, 11))
        self.assertEqual(pytime.parse_natural('this friday', base=wed), datetime.date(2026, 12, 18))
        # Same weekday: next is +7, last is -7
        self.assertEqual(pytime.parse_natural('next wednesday', base=wed), datetime.date(2026, 12, 23))
        self.assertEqual(pytime.parse_natural('last wed', base=wed), datetime.date(2026, 12, 9))
        self.assertEqual(pytime.parse_natural('next week', base=wed), datetime.date(2026, 12, 23))
        self.assertEqual(pytime.parse_natural('last month', base='2026-03-31'), datetime.date(2026, 2, 28))
        self.assertEqual(pytime.parse_natural('next year', base='2024-02-29'), datetime.date(2025, 2, 28))

    def test_boundaries_and_at_time(self):
        wed = datetime.date(2026, 12, 16)
        self.assertEqual(pytime.parse_natural('start of this week', base=wed), datetime.date(2026, 12, 14))
        self.assertEqual(pytime.parse_natural('end of this week', base=wed), datetime.date(2026, 12, 20))
        self.assertEqual(pytime.parse_natural('end of this month', base=wed), datetime.date(2026, 12, 31))
        self.assertEqual(pytime.parse_natural('start of next month', base=wed), datetime.date(2027, 1, 1))
        self.assertEqual(pytime.parse_natural('start of last year', base=wed), datetime.date(2025, 1, 1))
        self.assertEqual(pytime.parse_natural('end of this year', base=wed), datetime.date(2026, 12, 31))

        self.assertEqual(
            pytime.parse_natural('yesterday at 14:30', base=wed),
            datetime.datetime(2026, 12, 15, 14, 30, 0),
        )
        self.assertEqual(
            pytime.parse_natural('next monday at 9:30 am', base=wed),
            datetime.datetime(2026, 12, 21, 9, 30, 0),
        )
        self.assertEqual(
            pytime.parse_natural('tomorrow at 12pm', base=wed),
            datetime.datetime(2026, 12, 17, 12, 0, 0),
        )
        self.assertEqual(
            pytime.parse_natural('today at 12am', base=wed),
            datetime.datetime(2026, 12, 16, 0, 0, 0),
        )

    def test_parse_integration_and_strict_rejection(self):
        # Integration with pytime.parse()
        self.assertEqual(pytime.parse('yesterday'), datetime.date.today() - datetime.timedelta(days=1))
        # Existing parse_diff strings must NOT be intercepted
        diff_result = pytime.parse('2years 3mon')
        self.assertIsInstance(diff_result, dict)
        self.assertEqual(diff_result['years'], 2)
        self.assertEqual(diff_result['months'], 3)
        # Invalid phrases must raise CanNotFormatError
        for bad in ('not a date', 'ago', 'next funday', '2 lightyears ago', 'yesterday at 25:00', 'in 2 days!!'):
            with self.assertRaises(CanNotFormatError):
                pytime.parse_natural(bad)


if __name__ == '__main__':
    unittest.main()
