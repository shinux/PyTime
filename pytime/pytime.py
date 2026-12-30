#!/usr/bin/env python
# encoding: utf-8

"""
    pytime
    ~~~~~~~~~~~~~

    An easy-to-use module to parse and calculate dates and times from strings.

    :copyright: (c) 2015 by Sinux <nsinux@gmail.com>
    :license: MIT, see LICENSE for more details.
"""

import calendar
import datetime
from typing import Any, List, Optional, Tuple, Union

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover - Python < 3.9
    ZoneInfo = None  # type: ignore[assignment,misc]

from .filter import BaseParser

DateLike = Union[str, int, float, datetime.date, datetime.datetime]
TzLike = Union[str, datetime.tzinfo]

bp = BaseParser.main
dp = BaseParser.parse_diff


def _today() -> datetime.date:
    return datetime.date.today()


def _now() -> datetime.datetime:
    return datetime.datetime.now()


def parse(value: Any) -> Any:
    return bp(value)


def parse_natural(
    text: str,
    base: Optional[DateLike] = None,
) -> Union[datetime.date, datetime.datetime]:
    """
    Parse an English natural-language relative date/time phrase (e.g.
    ``'yesterday'``, ``'2 days ago'``, ``'in an hour'``, ``'next monday at 9am'``,
    ``'end of this month'``).

    :param text: natural-language phrase
    :param base: optional reference date/datetime/string (defaults to current time)
    :return: ``datetime.date`` or ``datetime.datetime``
    """
    resolved_base = None if base is None else parse(base)
    return BaseParser.parse_natural(text, base=resolved_base)


def count(value1: DateLike, value2: DateLike) -> datetime.timedelta:
    _val1, _val2 = parse(value1), parse(value2)
    if type(_val1) == type(_val2):
        return _val1 - _val2
    else:
        _val1 = _val1 if isinstance(_val1, datetime.datetime) else midnight(_val1)
        _val2 = _val2 if isinstance(_val2, datetime.datetime) else midnight(_val2)
        return _val1 - _val2


# Deprecated import-time snapshots kept only for backwards compatibility.
# All functions now resolve the current date/time dynamically on each call.
_date = datetime.date.today()
_datetime = datetime.datetime.now()
_year = _date.year
_month = _date.month
_day = _date.day

_SEVEN_DAYS = datetime.timedelta(days=7)
_ONE_DAY = datetime.timedelta(days=1)


def today(year: Optional[Union[int, str]] = None) -> datetime.date:
    """Return today's date, optionally in a different year.

    If today is Feb 29 and ``year`` is not a leap year, the day is clamped
    to Feb 28 instead of raising ``ValueError``.
    """
    current = _today()
    if year:
        target_year = int(year)
        last = calendar.monthrange(target_year, current.month)[1]
        return datetime.date(target_year, current.month, min(current.day, last))
    return current


def tomorrow(date: Optional[DateLike] = None) -> Union[datetime.date, datetime.datetime]:
    """Return tomorrow's date (or one day after ``date``)."""
    if date is None:
        return _today() + _ONE_DAY
    else:
        current_date = parse(date)
        return current_date + _ONE_DAY


def yesterday(date: Optional[DateLike] = None) -> Union[datetime.date, datetime.datetime]:
    """Return yesterday's date (or one day before ``date``)."""
    if date is None:
        return _today() - _ONE_DAY
    else:
        current_date = parse(date)
        return current_date - _ONE_DAY


########################
# function method
########################


def days_range(
    first: Optional[DateLike] = None,
    second: Optional[DateLike] = None,
    wipe: bool = False,
) -> List[Union[datetime.date, datetime.datetime]]:
    """
    Get all days between ``first`` and ``second`` (descending).

    :param first: datetime, date or string
    :param second: datetime, date or string
    :param wipe: excludes first and last date from range when True. Default is False.
    :return: list
    """
    _first, _second = parse(first), parse(second)
    (_start, _end) = (_second, _first) if _first > _second else (_first, _second)
    days_between = (_end - _start).days
    date_list = [_end - datetime.timedelta(days=x) for x in range(0, days_between + 1)]
    if wipe and len(date_list) >= 2:
        date_list = date_list[1:-1]
    return date_list


def workdays_range(
    first: Optional[DateLike] = None,
    second: Optional[DateLike] = None,
    wipe: bool = False,
) -> List[Union[datetime.date, datetime.datetime]]:
    """
    Get all weekdays (Monday through Friday) between ``first`` and ``second`` (descending).

    :param first: datetime, date or string
    :param second: datetime, date or string
    :param wipe: excludes endpoints before filtering weekdays when True. Default is False.
    :return: list
    """
    return [d for d in days_range(first, second, wipe=wipe) if d.weekday() < 5]


def last_day(year: Optional[int] = None, month: Optional[int] = None) -> datetime.date:
    """
    Get the specified (or current) month's last day.

    :param year: defaults to current year
    :param month: defaults to current month
    :return: month's last day
    """
    current = _today()
    target_year = current.year if year is None else year
    target_month = current.month if month is None else month
    day = calendar.monthrange(target_year, target_month)[1]
    return datetime.date(year=target_year, month=target_month, day=day)


def midnight(arg: Optional[DateLike] = None) -> datetime.datetime:
    """
    Convert a date/datetime/string to midnight (00:00:00), or get today's midnight.

    :param arg: string, timestamp, or date/datetime
    :return: datetime at 00:00:00
    """
    if arg is not None:
        _arg = parse(arg)
        if isinstance(_arg, datetime.datetime):
            return datetime.datetime.combine(_arg.date(), datetime.datetime.min.time())
        elif isinstance(_arg, datetime.date):
            return datetime.datetime.combine(_arg, datetime.datetime.min.time())
    return datetime.datetime.combine(_today(), datetime.datetime.min.time())


def start_of_day(arg: Optional[DateLike] = None) -> datetime.datetime:
    """Return ``00:00:00`` for ``arg`` (or today if omitted). Alias for ``midnight()``."""
    return midnight(arg)


def end_of_day(arg: Optional[DateLike] = None) -> datetime.datetime:
    """Return ``23:59:59.999999`` for ``arg`` (or today if omitted)."""
    target_date = _datetime_to_date(arg) if arg is not None else _today()
    return datetime.datetime.combine(target_date, datetime.time.max)


def _shift_month(_base: datetime.datetime, months: int) -> datetime.datetime:
    """Move a datetime by whole months; the day clamps to the target month.

    A plain replace(month=...) raises ValueError for a day that the month
    does not have (Jan 31 + 1 month), so a date that exists in the source
    month and not in the target one must lose only the day, not the call.
    """
    month_index = _base.year * 12 + (_base.month - 1) + months
    year, month_index = divmod(month_index, 12)
    month = month_index + 1
    last = calendar.monthrange(year, month)[1]
    return _base.replace(year=year, month=month, day=min(_base.day, last))


def _normalize_base_datetime(
    base: Optional[DateLike],
    keep_time: bool = False,
) -> datetime.datetime:
    _base = _now() if base is None else parse(base)
    if isinstance(_base, datetime.datetime):
        # Backwards compatibility: historically before()/after() reset datetime
        # inputs to 00:00:00 via midnight(). Pass keep_time=True (or use shift())
        # to preserve the original time-of-day.
        return _base if keep_time else midnight(_base)
    if isinstance(_base, datetime.date):
        return midnight(_base)
    return _base


def _apply_offset(
    _base: datetime.datetime,
    diff: Optional[str],
    sign: int,
    keep_time: bool = False,
) -> datetime.datetime:
    if not diff:
        return _base
    result_dict = dp(diff)
    # Combine years and months into a single month shift so leap days
    # (e.g. Feb 29 + 1 year or + 13 months) clamp cleanly without ValueError.
    total_months = result_dict['years'] * 12 + result_dict['months']
    if total_months:
        _base = _shift_month(_base, sign * total_months)
    # weeks are already converted to days in diff_parse (dp)
    delta_kwargs = {
        unit: result_dict[unit]
        for unit in ('days', 'hours', 'minutes', 'seconds')
        if result_dict[unit]
    }
    if delta_kwargs:
        delta = datetime.timedelta(**delta_kwargs)
        _base = _base + delta if sign > 0 else _base - delta
    return _base


def before(
    base: Optional[DateLike] = None,
    diff: Optional[str] = None,
    keep_time: bool = False,
) -> datetime.datetime:
    """
    Count datetime before ``base`` time.

    .. note::
        For backwards compatibility, ``keep_time`` defaults to ``False``, which
        resets ``datetime`` inputs to ``00:00:00`` before applying ``diff``.
        Pass ``keep_time=True`` or use :func:`shift` (e.g. ``shift(base, '-1 hour')``)
        to preserve the original time-of-day.

    :param base: minuend -> str/datetime/date/timestamp (defaults to now)
    :param diff: offset string, e.g. ``'1 month 2 days'``
    :param keep_time: preserve time-of-day when ``base`` is a datetime (default: False)
    :return: datetime
    """
    _base = _normalize_base_datetime(base, keep_time=keep_time)
    return _apply_offset(_base, diff, sign=-1, keep_time=keep_time)


def after(
    base: Optional[DateLike] = None,
    diff: Optional[str] = None,
    keep_time: bool = False,
) -> datetime.datetime:
    """
    Count datetime after ``base`` time.

    .. note::
        For backwards compatibility, ``keep_time`` defaults to ``False``, which
        resets ``datetime`` inputs to ``00:00:00`` before applying ``diff``.
        Pass ``keep_time=True`` or use :func:`shift` (e.g. ``shift(base, '+1 hour')``)
        to preserve the original time-of-day.

    :param base: str/datetime/date/timestamp (defaults to now)
    :param diff: offset string, e.g. ``'1 month 2 days'``
    :param keep_time: preserve time-of-day when ``base`` is a datetime (default: False)
    :return: datetime
    """
    _base = _normalize_base_datetime(base, keep_time=keep_time)
    return _apply_offset(_base, diff, sign=1, keep_time=keep_time)


def shift(
    base: Optional[DateLike] = None,
    diff: Optional[str] = None,
) -> datetime.datetime:
    """
    Shift ``base`` forward or backward by ``diff``, preserving time-of-day.

    Unlike :func:`before` and :func:`after` (which truncate ``datetime`` inputs
    to midnight by default for backwards compatibility), ``shift()`` keeps the
    original ``hour``, ``minute``, ``second``, ``microsecond``, and ``tzinfo``.

    Examples::

        shift('2026-01-31 14:30:00', '+1 month')  # 2026-02-28 14:30:00
        shift('2026-01-31 14:30:00', '-2 hours')  # 2026-01-31 12:30:00

    :param base: str/datetime/date/timestamp (defaults to now)
    :param diff: offset string with optional leading ``'+'`` or ``'-'`` (defaults to ``'+'``)
    :return: datetime
    """
    _base = _normalize_base_datetime(base, keep_time=True)
    if not diff:
        return _base
    cleaned = diff.strip()
    sign = 1
    if cleaned.startswith('-'):
        sign = -1
        cleaned = cleaned[1:].strip()
    elif cleaned.startswith('+'):
        cleaned = cleaned[1:].strip()
    return _apply_offset(_base, cleaned, sign=sign, keep_time=True)


def _datetime_to_date(arg: Optional[DateLike]) -> datetime.date:
    """
    Convert datetime/str/timestamp to date (defaults to today if None).
    """
    if arg is None:
        return _today()
    _arg = parse(arg)
    if isinstance(_arg, datetime.datetime):
        _arg = _arg.date()
    return _arg


# Monday to Monday -> 00:00:00 to 00:00:00   month 1st -  next month 1st
def this_week(
    arg: Optional[DateLike] = None,
    clean: bool = False,
) -> Tuple[datetime.date, datetime.date]:
    _arg = _datetime_to_date(arg)
    return _arg - datetime.timedelta(days=_arg.weekday()), _arg + datetime.timedelta(
        days=6 - _arg.weekday()) if clean else _arg + datetime.timedelta(days=6 - _arg.weekday()) + _ONE_DAY


def last_week(
    arg: Optional[DateLike] = None,
    clean: bool = False,
) -> Tuple[datetime.date, datetime.date]:
    start, end = this_week(arg, clean=clean)
    return start - _SEVEN_DAYS, end - _SEVEN_DAYS


def next_week(
    arg: Optional[DateLike] = None,
    clean: bool = False,
) -> Tuple[datetime.date, datetime.date]:
    start, end = this_week(arg, clean=clean)
    return start + _SEVEN_DAYS, end + _SEVEN_DAYS


def this_month(
    arg: Optional[DateLike] = None,
    clean: bool = False,
) -> Tuple[datetime.date, datetime.date]:
    _arg = _datetime_to_date(arg)
    return datetime.date(_arg.year, _arg.month, 1), last_day(_arg.year, _arg.month) if clean \
        else last_day(_arg.year, _arg.month) + _ONE_DAY


def last_month(
    arg: Optional[DateLike] = None,
    clean: bool = False,
) -> Tuple[datetime.date, datetime.date]:
    _arg = _datetime_to_date(arg)
    this_month_first_day = datetime.date(_arg.year, _arg.month, 1)
    last_month_last_day = this_month_first_day - _ONE_DAY
    last_month_first_day = datetime.date(last_month_last_day.year, last_month_last_day.month, 1)
    return last_month_first_day, last_month_last_day if clean else this_month_first_day


def next_month(
    arg: Optional[DateLike] = None,
    clean: bool = False,
) -> Tuple[datetime.date, datetime.date]:
    _arg = _datetime_to_date(arg)
    this_month_last_day = last_day(_arg.year, _arg.month)
    next_month_first_day = this_month_last_day + _ONE_DAY
    next_month_last_day = last_day(next_month_first_day.year, next_month_first_day.month)
    return next_month_first_day, next_month_last_day if clean else next_month_last_day + _ONE_DAY


def this_quarter(
    arg: Optional[DateLike] = None,
    clean: bool = False,
) -> Tuple[datetime.date, datetime.date]:
    """Return the quarter interval containing ``arg`` (half-open by default, inclusive if ``clean=True``)."""
    _arg = _datetime_to_date(arg)
    start_month = ((_arg.month - 1) // 3) * 3 + 1
    end_month = start_month + 2
    start = datetime.date(_arg.year, start_month, 1)
    end_inclusive = last_day(_arg.year, end_month)
    return start, end_inclusive if clean else end_inclusive + _ONE_DAY


def last_quarter(
    arg: Optional[DateLike] = None,
    clean: bool = False,
) -> Tuple[datetime.date, datetime.date]:
    """Return the previous quarter interval relative to ``arg``."""
    this_start, _ = this_quarter(arg, clean=True)
    return this_quarter(this_start - _ONE_DAY, clean=clean)


def next_quarter(
    arg: Optional[DateLike] = None,
    clean: bool = False,
) -> Tuple[datetime.date, datetime.date]:
    """Return the next quarter interval relative to ``arg``."""
    _, this_end_exclusive = this_quarter(arg, clean=False)
    return this_quarter(this_end_exclusive, clean=clean)


def this_year(
    arg: Optional[DateLike] = None,
    clean: bool = False,
) -> Tuple[datetime.date, datetime.date]:
    """Return the calendar year interval containing ``arg`` (half-open by default, inclusive if ``clean=True``)."""
    _arg = _datetime_to_date(arg)
    start = datetime.date(_arg.year, 1, 1)
    end = datetime.date(_arg.year, 12, 31) if clean else datetime.date(_arg.year + 1, 1, 1)
    return start, end


def last_year(
    arg: Optional[DateLike] = None,
    clean: bool = False,
) -> Tuple[datetime.date, datetime.date]:
    """Return the previous calendar year interval relative to ``arg``."""
    _arg = _datetime_to_date(arg)
    return this_year(datetime.date(_arg.year - 1, 1, 1), clean=clean)


def next_year(
    arg: Optional[DateLike] = None,
    clean: bool = False,
) -> Tuple[datetime.date, datetime.date]:
    """Return the next calendar year interval relative to ``arg``."""
    _arg = _datetime_to_date(arg)
    return this_year(datetime.date(_arg.year + 1, 1, 1), clean=clean)


def _resolve_tz(tz: TzLike) -> datetime.tzinfo:
    if isinstance(tz, datetime.tzinfo):
        return tz
    if tz.upper() == 'UTC':
        return datetime.timezone.utc
    if ZoneInfo is None:  # pragma: no cover - Python < 3.9
        raise RuntimeError('IANA timezone names require Python 3.9+ (zoneinfo)')
    return ZoneInfo(tz)


def to_timezone(
    arg: DateLike,
    tz: TzLike,
    assume_tz: Optional[TzLike] = None,
) -> datetime.datetime:
    """
    Convert a date/datetime/string/timestamp to the target timezone.

    :param arg: input date, datetime, ISO string, or timestamp
    :param tz: target IANA timezone name (e.g. ``'Asia/Shanghai'``, ``'UTC'``) or ``tzinfo``
    :param assume_tz: timezone to attach when ``arg`` is naive; defaults to local system timezone
    :return: timezone-aware datetime
    """
    dt = _normalize_base_datetime(arg, keep_time=True)
    target_tz = _resolve_tz(tz)
    if dt.tzinfo is None:
        if assume_tz is not None:
            dt = dt.replace(tzinfo=_resolve_tz(assume_tz))
        else:
            dt = dt.astimezone()
    return dt.astimezone(target_tz)


def to_tz(
    arg: DateLike,
    tz: TzLike,
    assume_tz: Optional[TzLike] = None,
) -> datetime.datetime:
    """Short alias for :func:`to_timezone`."""
    return to_timezone(arg, tz, assume_tz=assume_tz)


def humanize(
    target: Union[DateLike, datetime.timedelta],
    base: Optional[DateLike] = None,
) -> str:
    """
    Format a ``datetime.timedelta`` or the relative difference between ``target``
    and ``base`` (defaults to now) into a human-readable phrase such as
    ``'3 minutes ago'`` or ``'in 2 days'``.

    :param target: timedelta, or target date/datetime/string/timestamp
    :param base: reference point when ``target`` is not a timedelta (defaults to now)
    :return: human-readable relative time string
    """
    if isinstance(target, datetime.timedelta):
        delta_seconds = int(target.total_seconds())
    else:
        target_dt = _normalize_base_datetime(target, keep_time=True)
        if base is None:
            base_dt = datetime.datetime.now(target_dt.tzinfo) if target_dt.tzinfo else _now()
        else:
            base_dt = _normalize_base_datetime(base, keep_time=True)
            if target_dt.tzinfo and base_dt.tzinfo is None:
                base_dt = base_dt.replace(tzinfo=target_dt.tzinfo)
            elif base_dt.tzinfo and target_dt.tzinfo is None:
                target_dt = target_dt.replace(tzinfo=base_dt.tzinfo)
        delta_seconds = int((target_dt - base_dt).total_seconds())

    abs_seconds = abs(delta_seconds)
    is_future = delta_seconds > 0

    if abs_seconds < 45:
        return 'just now'

    def _fmt(value: int, unit: str) -> str:
        plural = '' if value == 1 else 's'
        if is_future:
            return 'in {0} {1}{2}'.format(value, unit, plural)
        return '{0} {1}{2} ago'.format(value, unit, plural)

    if abs_seconds < 3600:
        return _fmt(max(1, abs_seconds // 60), 'minute')
    if abs_seconds < 86400:
        return _fmt(abs_seconds // 3600, 'hour')

    days = abs_seconds // 86400
    if days == 1:
        return 'tomorrow' if is_future else 'yesterday'
    if days < 30:
        return _fmt(days, 'day')
    if days < 365:
        return _fmt(max(1, days // 30), 'month')
    return _fmt(max(1, days // 365), 'year')


######################
# festival
######################


def new_year(year: Optional[Union[int, str]] = None) -> datetime.date:
    return datetime.date(int(year), 1, 1) if year else datetime.date(_today().year, 1, 1)


def valentine(year: Optional[Union[int, str]] = None) -> datetime.date:
    return datetime.date(int(year), 2, 14) if year else datetime.date(_today().year, 2, 14)


def fool(year: Optional[Union[int, str]] = None) -> datetime.date:
    return datetime.date(int(year), 4, 1) if year else datetime.date(_today().year, 4, 1)


def christmas(year: Optional[Union[int, str]] = None) -> datetime.date:
    return datetime.date(int(year), 12, 25) if year else datetime.date(_today().year, 12, 25)


def christ_eve(year: Optional[Union[int, str]] = None) -> datetime.date:
    return yesterday(christmas(year))


def mother(year: Optional[Union[int, str]] = None) -> datetime.date:
    """
    the 2nd Sunday in May
    :param year: int
    :return: Mother's day
    """
    may_first = datetime.date(_today().year, 5, 1) if not year else datetime.date(int(year), 5, 1)
    weekday_seq = may_first.weekday()
    return datetime.date(may_first.year, 5, (14 - weekday_seq))


def father(year: Optional[Union[int, str]] = None) -> datetime.date:
    """
    the 3rd Sunday in June
    :param year: int
    :return: Father's day
    """
    june_first = datetime.date(_today().year, 6, 1) if not year else datetime.date(int(year), 6, 1)
    weekday_seq = june_first.weekday()
    return datetime.date(june_first.year, 6, (21 - weekday_seq))


def halloween(year: Optional[Union[int, str]] = None) -> datetime.date:
    return last_day(month=10) if not year else last_day(int(year), 10)


def easter(year: Optional[Union[int, str]] = None) -> datetime.date:
    """
    1900 - 2099 limit
    :param year: int
    :return: Easter day
    """
    y = int(year) if year else _today().year
    n = y - 1900
    a = n % 19
    q = n // 4
    b = (7 * a + 1) // 19
    m = (11 * a + 4 - b) % 29
    w = (n + q + 31 - m) % 7
    d = 25 - m - w
    if d > 0:
        return datetime.date(y, 4, d)
    else:
        return datetime.date(y, 3, (31 + d))


def thanks(year: Optional[Union[int, str]] = None) -> datetime.date:
    """
    4th Thursday in Nov
    :param year: int
    :return: Thanksgiving Day
    """
    nov_first = datetime.date(_today().year, 11, 1) if not year else datetime.date(int(year), 11, 1)
    weekday_seq = nov_first.weekday()
    if weekday_seq > 3:
        current_day = 32 - weekday_seq
    else:
        current_day = 25 - weekday_seq
    return datetime.date(nov_first.year, 11, current_day)


def vatertag(year: Optional[Union[int, str]] = None) -> datetime.date:
    """
    father's day in Germany
    """
    return after(easter(year), '39days').date()


if __name__ == '__main__':
    print(bp('2015-01-03'))
