#!/usr/bin/env python
# encoding: utf-8

import calendar
import datetime
import re
import sys
from itertools import chain
from typing import Any, Callable, Dict, Optional, Tuple, Union

from .exception import CanNotFormatError, UnexpectedTypeError

py = sys.version_info
py3k = py >= (3, 0, 0)
py2k = (2, 6, 0) < py < (3, 0, 0)
py25 = py < (2, 6, 0)

str_tuple = (str,) if py3k else (str, unicode)

# Deprecated import-time snapshot kept only for backwards compatibility.
_current = str(datetime.datetime.today().date())

_ISO_DATETIME_RE = re.compile(
    r'^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?$'
)

_NUMBER_WORDS = {
    'a': 1, 'an': 1, 'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
    'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10, 'eleven': 11,
    'twelve': 12, 'thirteen': 13, 'fourteen': 14, 'fifteen': 15,
    'sixteen': 16, 'seventeen': 17, 'eighteen': 18, 'nineteen': 19,
    'twenty': 20, 'thirty': 30, 'forty': 40, 'fifty': 50, 'sixty': 60,
}

_WEEKDAYS = {
    'monday': 0, 'mon': 0,
    'tuesday': 1, 'tue': 1, 'tues': 1,
    'wednesday': 2, 'wed': 2,
    'thursday': 3, 'thu': 3, 'thur': 3, 'thurs': 3,
    'friday': 4, 'fri': 4,
    'saturday': 5, 'sat': 5,
    'sunday': 6, 'sun': 6,
}

_NATURAL_UNITS = {
    'year': 'years', 'years': 'years', 'yr': 'years', 'yrs': 'years',
    'month': 'months', 'months': 'months', 'mo': 'months', 'mos': 'months',
    'week': 'weeks', 'weeks': 'weeks', 'wk': 'weeks', 'wks': 'weeks',
    'day': 'days', 'days': 'days',
    'hour': 'hours', 'hours': 'hours', 'hr': 'hours', 'hrs': 'hours',
    'minute': 'minutes', 'minutes': 'minutes', 'min': 'minutes', 'mins': 'minutes',
    'second': 'seconds', 'seconds': 'seconds', 'sec': 'seconds', 'secs': 'seconds',
}

_AT_TIME_RE = re.compile(
    r'^(?P<head>.+?)\s+at\s+(?P<time>\d{1,2}(?::\d{2}(?::\d{2})?)?\s*(?:am|pm)?)$',
    re.IGNORECASE,
)

_OFFSET_TOKEN_RE = re.compile(r'([a-z]+|\d+)', re.IGNORECASE)


def _shift_months_date_or_dt(
    value: Union[datetime.date, datetime.datetime],
    months: int,
) -> Union[datetime.date, datetime.datetime]:
    month_index = value.year * 12 + (value.month - 1) + months
    year, month_index = divmod(month_index, 12)
    month = month_index + 1
    last = calendar.monthrange(year, month)[1]
    return value.replace(year=year, month=month, day=min(value.day, last))


def _parse_clock_time(time_str: str) -> datetime.time:
    cleaned = time_str.strip().lower()
    meridiem = None
    if cleaned.endswith('am') or cleaned.endswith('pm'):
        meridiem = cleaned[-2:]
        cleaned = cleaned[:-2].strip()
    parts = cleaned.split(':')
    if not (1 <= len(parts) <= 3):
        raise CanNotFormatError('Invalid time: {0}'.format(time_str))
    try:
        hour = int(parts[0])
        minute = int(parts[1]) if len(parts) >= 2 else 0
        second = int(parts[2]) if len(parts) == 3 else 0
    except ValueError:
        raise CanNotFormatError('Invalid time: {0}'.format(time_str))

    if meridiem:
        if not (1 <= hour <= 12):
            raise CanNotFormatError('Invalid 12-hour time: {0}'.format(time_str))
        if meridiem == 'am':
            hour = 0 if hour == 12 else hour
        else:
            hour = 12 if hour == 12 else hour + 12

    try:
        return datetime.time(hour, minute, second)
    except ValueError as exc:
        raise CanNotFormatError(str(exc))


def _parse_natural_offset(expr: str) -> Dict[str, int]:
    """Parse an English offset phrase such as '2 days', 'an hour and 30 minutes'."""
    cleaned = re.sub(r'[,\s]+', ' ', expr.strip().lower())
    if not cleaned:
        raise CanNotFormatError('Empty offset expression')
    tokens = _OFFSET_TOKEN_RE.findall(cleaned)
    # Reject strings containing stray punctuation/characters outside tokens & separators
    if re.sub(r'[\s,]+', '', re.sub(_OFFSET_TOKEN_RE, '', cleaned)):
        raise CanNotFormatError('Invalid characters in offset: {0}'.format(expr))

    result = {
        'years': 0, 'months': 0, 'weeks': 0, 'days': 0,
        'hours': 0, 'minutes': 0, 'seconds': 0,
    }
    i = 0
    matched_any = False
    while i < len(tokens):
        tok = tokens[i]
        if tok == 'and':
            i += 1
            continue
        if tok.isdigit():
            val = int(tok)
        elif tok in _NUMBER_WORDS:
            val = _NUMBER_WORDS[tok]
        else:
            raise CanNotFormatError('Unexpected token in offset: {0}'.format(tok))
        if i + 1 >= len(tokens):
            raise CanNotFormatError('Missing unit after {0}'.format(tok))
        unit_tok = tokens[i + 1]
        if unit_tok not in _NATURAL_UNITS:
            raise CanNotFormatError('Unknown unit in offset: {0}'.format(unit_tok))
        result[_NATURAL_UNITS[unit_tok]] += val
        matched_any = True
        i += 2

    if not matched_any:
        raise CanNotFormatError('No valid offset found: {0}'.format(expr))
    return result


def _exchange_y_d(string, y_l):
    d_l = 2 if len(string.split('-')[2]) > 1 else 1
    _st_l = list(string)
    _st_l[:d_l], _st_l[-y_l:] = _st_l[-y_l:], _st_l[:d_l]
    return ''.join(_st_l)


# with letter `M` for minutes, `m` for month
UNIT_DICT = {'years': ['years', 'year', 'yea', 'ye', 'yr', 'y', 'Y'],
             'months': ['months', 'month', 'mont', 'mon', 'mo', 'm'],
             'weeks': ['weeks', 'week', 'wee', 'we', 'wk', 'w', 'W'],
             'days': ['days', 'day', 'dy', 'da', 'd', 'D'],
             'hours': ['hours', 'hour', 'hou', 'hr', 'ho', 'h', 'H'],
             'minutes': ['minutes', 'minute', 'minut', 'minu', 'min', 'mi', 'M'],
             'seconds': ['seconds', 'second', 'sec', 'se', 's', 'S']}

NAMED_MONTHS = {'Jan': 1, 'Feb': 2, 'Mar': 3, 'Apr': 4,
                'May': 5, 'Jun': 6, 'Jul': 7, 'Aug': 8,
                'Sep': 9, 'Oct': 10, 'Nov': 11, 'Dec': 12}


def filter_unit(arg):
    if len(arg) > 1:
        arg = arg.lower()
    result = [key for key in UNIT_DICT if arg in UNIT_DICT[key]]
    if result:
        return result[0]
    else:
        raise CanNotFormatError


class BaseParser():
    """Parse string to regular datetime/date type

    1990-10-28 23:23:23  - 19
    90-10-28 23:23:23    - 17

    1990-10-28           - 10
    28-10-1990           - 10
    1990/10/28           - 10
    28/10/1990           - 10
    1990.10.28           - 10
    28.10.1990           - 10

    10-28-90  USA        - 8
    28-10-90  on hold    - 8
    10/28/90  USA        - 8
    28/10/90  on hold    - 8

    19901028             - 8
    90-10-28             - 8
    90/10/28             - 8

    23:23:23             - 8

    23:23                - 5
    23:2                 - 4
    5:14                 - 4
    5:2                  - 3
    """

    def __init__(self, *args, **kwargs):
        pass

    @staticmethod
    def _str_parser(string: str) -> Callable[[str], Any]:
        """
        return method by the length of string
        :param string: string
        :return: method
        """
        stripped = string.strip()
        if _ISO_DATETIME_RE.match(stripped) and (
            'T' in stripped or 'Z' in stripped or '+' in stripped or len(stripped) != 19
        ):
            return BaseParser.parse_iso
        if not any(c.isalpha() for c in string):
            _string = string[:19]
            _length = len(_string)
            if _length > 10:
                return BaseParser.parse_datetime
            elif 6 <= _length <= 10:
                if ':' in _string:
                    return BaseParser.parse_time
                else:
                    return BaseParser.parse_date
            elif _length < 6:
                return BaseParser.parse_time
            else:
                return BaseParser.parse_special
        else:
            return BaseParser.__parse_not_only_str

    @staticmethod
    def __parse_not_only_str(string: str) -> Any:
        baseParser_functions_to_try = [
            BaseParser.parse_iso,
            BaseParser.from_str,
            BaseParser.parse_natural,
            BaseParser.parse_diff,
        ]
        raised_exception = None
        for baseParser_function in baseParser_functions_to_try:
            try:
                return baseParser_function(string)
            except Exception as e:
                raised_exception = e

        if raised_exception:
            raise raised_exception

    @staticmethod
    def _datetime_parser(value):
        return value

    @staticmethod
    def _timestamp_parser(value):
        return datetime.datetime.fromtimestamp(value)

    @staticmethod
    def _special_parser(value):
        return value

    def _main_parser(func):
        def wrapper(cls, *args, **kwargs):
            value = args[0]
            if isinstance(value, str_tuple):
                method = BaseParser._str_parser(value)
            elif isinstance(value, (datetime.date, datetime.time, datetime.datetime)):
                method = BaseParser._datetime_parser
            elif isinstance(value, (int, float)):
                method = BaseParser._timestamp_parser
            else:
                method = BaseParser._special_parser

            if hasattr(method, '__call__'):
                return method(value)
            else:
                raise UnexpectedTypeError(
                    'can not generate method for {value} type:{type}'.format(value=value, type=type(value)))

        return wrapper

    @classmethod
    @_main_parser
    def main(cls, value):
        """parse all type value"""

    @staticmethod
    def parse_datetime(string, formation=None):
        if formation:
            _stamp = datetime.datetime.strptime(string, formation)
        elif len(string) >= 18:
            _stamp = datetime.datetime.strptime(string, '%Y-%m-%d %H:%M:%S')
        elif len(string) < 18:
            if '-' in string:
                _stamp = datetime.datetime.strptime(string, '%y-%m-%d %H:%M:%S')
            else:
                try:
                    _stamp = datetime.datetime.strptime(string, '%Y%m%d %H:%M:%S')
                except ValueError:
                    _stamp = datetime.datetime.strptime(string, '%y%m%d %H:%M:%S')
        else:
            raise CanNotFormatError('Need %Y-%m-%d %H:%M:%S or %y-%m-%d %H:%M:%S')
        return _stamp

    @staticmethod
    def parse_date(string, formation=None):
        """
        string to date stamp
        :param string: date string
        :param formation: format string
        :return: datetime.date
        """
        if formation:
            _stamp = datetime.datetime.strptime(string, formation).date()
            return _stamp

        _string = string.replace('.', '-').replace('/', '-')
        if '-' in _string:
            if len(_string.split('-')[0]) > 3 or len(_string.split('-')[2]) > 3:
                try:
                    _stamp = datetime.datetime.strptime(_string, '%Y-%m-%d').date()
                except ValueError:
                    try:
                        _stamp = datetime.datetime.strptime(_string, '%m-%d-%Y').date()
                    except ValueError:
                        _stamp = datetime.datetime.strptime(_string, '%d-%m-%Y').date()
            else:
                try:
                    _stamp = datetime.datetime.strptime(_string, '%y-%m-%d').date()
                except ValueError:
                    try:
                        _stamp = datetime.datetime.strptime(_string, '%m-%d-%y').date()
                    except ValueError:
                        _stamp = datetime.datetime.strptime(_string, '%d-%m-%y').date()
        else:
            if len(_string) > 6:
                try:
                    _stamp = datetime.datetime.strptime(_string, '%Y%m%d').date()
                except ValueError:
                    _stamp = datetime.datetime.strptime(_string, '%m%d%Y').date()
            elif len(_string) <= 6:
                try:
                    _stamp = datetime.datetime.strptime(_string, '%y%m%d').date()
                except ValueError:
                    _stamp = datetime.datetime.strptime(_string, '%m%d%y').date()
            else:
                raise CanNotFormatError
        return _stamp

    @staticmethod
    def parse_iso(string: str) -> datetime.datetime:
        """
        Parse an ISO 8601 datetime string (e.g. '2026-12-14T18:30:00Z' or
        '2026-12-14T18:30:00+08:00') into a datetime object.
        """
        cleaned = string.strip()
        if not _ISO_DATETIME_RE.match(cleaned):
            raise CanNotFormatError('Not a valid ISO 8601 datetime string: {0}'.format(string))
        if cleaned.endswith('Z'):
            cleaned = cleaned[:-1] + '+00:00'
        # Normalize timezone offset without colon (e.g. +0800 -> +08:00) for Python < 3.11
        tz_match = re.search(r'([+-]\d{2})(\d{2})$', cleaned)
        if tz_match:
            cleaned = cleaned[:tz_match.start()] + tz_match.group(1) + ':' + tz_match.group(2)
        try:
            return datetime.datetime.fromisoformat(cleaned)
        except ValueError as exc:
            raise CanNotFormatError(str(exc))

    @staticmethod
    def parse_time(string: str) -> datetime.time:
        """
        Parse a time string (e.g. '23:23:23', '23:23', '5:14', '5:2') into datetime.time.
        """
        cleaned = string.strip()
        for fmt in ('%H:%M:%S.%f', '%H:%M:%S', '%H:%M'):
            try:
                return datetime.datetime.strptime(cleaned, fmt).time()
            except ValueError:
                continue
        raise CanNotFormatError('Cannot parse time string: {0}'.format(string))

    @staticmethod
    def parse_natural(
        string: str,
        base: Optional[Union[datetime.date, datetime.datetime]] = None,
    ) -> Union[datetime.date, datetime.datetime]:
        """
        Parse common English natural-language relative date/time phrases into a
        ``datetime.date`` or ``datetime.datetime``.

        Supported forms include:
        - ``now``, ``today``, ``yesterday``, ``tomorrow``,
          ``the day before yesterday``, ``the day after tomorrow``
        - ``<offset> ago``, ``in <offset>``, ``<offset> from now``,
          ``<offset> later``, ``<offset> hence`` (supports digits & number words,
          e.g. ``'2 days ago'``, ``'an hour ago'``, ``'in 1 year and 2 months'``)
        - ``next/last/previous/this <weekday>`` (e.g. ``'next monday'``, ``'last fri'``)
        - ``next/last week|month|year``
        - ``start/end of this/last/next week|month|year``
        - Optional ``at <time>`` suffix (e.g. ``'yesterday at 14:30'``, ``'next monday at 9am'``)
        """
        if not isinstance(string, str_tuple):
            raise CanNotFormatError('Expected string for natural-language parsing')

        text = re.sub(r'\s+', ' ', string.strip())
        if not text:
            raise CanNotFormatError('Empty string')

        clock_time: Optional[datetime.time] = None
        at_match = _AT_TIME_RE.match(text)
        if at_match:
            clock_time = _parse_clock_time(at_match.group('time'))
            text = at_match.group('head').strip()

        lower = text.lower()

        if base is None:
            now_dt = datetime.datetime.now()
            today_d = now_dt.date()
        elif isinstance(base, datetime.datetime):
            now_dt = base
            today_d = base.date()
        else:
            today_d = base
            now_dt = datetime.datetime.combine(base, datetime.datetime.min.time())

        resolved: Optional[Union[datetime.date, datetime.datetime]] = None

        # 1. Fixed day/time keywords
        if lower == 'now':
            resolved = now_dt
        elif lower == 'today':
            resolved = today_d
        elif lower == 'yesterday':
            resolved = today_d - datetime.timedelta(days=1)
        elif lower == 'tomorrow':
            resolved = today_d + datetime.timedelta(days=1)
        elif lower == 'the day before yesterday':
            resolved = today_d - datetime.timedelta(days=2)
        elif lower == 'the day after tomorrow':
            resolved = today_d + datetime.timedelta(days=2)

        # 2. Relative offset phrases: '<offset> ago', 'in <offset>', '<offset> from now|later|hence'
        if resolved is None:
            sign: Optional[int] = None
            offset_expr: Optional[str] = None
            if lower.endswith(' ago'):
                sign = -1
                offset_expr = lower[:-4].strip()
            elif lower.startswith('in '):
                sign = 1
                offset_expr = lower[3:].strip()
            elif lower.endswith(' from now'):
                sign = 1
                offset_expr = lower[:-9].strip()
            elif lower.endswith(' later'):
                sign = 1
                offset_expr = lower[:-6].strip()
            elif lower.endswith(' hence'):
                sign = 1
                offset_expr = lower[:-6].strip()

            if sign is not None and offset_expr:
                offsets = _parse_natural_offset(offset_expr)
                has_time_unit = any(offsets[u] for u in ('hours', 'minutes', 'seconds'))
                anchor: Union[datetime.date, datetime.datetime] = now_dt if has_time_unit else today_d
                total_months = offsets['years'] * 12 + offsets['months']
                if total_months:
                    anchor = _shift_months_date_or_dt(anchor, sign * total_months)
                delta = datetime.timedelta(
                    days=offsets['days'] + offsets['weeks'] * 7,
                    hours=offsets['hours'],
                    minutes=offsets['minutes'],
                    seconds=offsets['seconds'],
                )
                resolved = anchor + delta if sign > 0 else anchor - delta

        # 3. Weekday & period shortcuts: 'next monday', 'last friday', 'this wednesday', 'next month', ...
        if resolved is None:
            m = re.match(r'^(next|last|previous|this)\s+([a-z]+)$', lower)
            if m:
                qualifier, target = m.group(1), m.group(2)
                if target in _WEEKDAYS:
                    target_wd = _WEEKDAYS[target]
                    cur_wd = today_d.weekday()
                    if qualifier == 'next':
                        diff_days = (target_wd - cur_wd) % 7 or 7
                        resolved = today_d + datetime.timedelta(days=diff_days)
                    elif qualifier in ('last', 'previous'):
                        diff_days = (cur_wd - target_wd) % 7 or 7
                        resolved = today_d - datetime.timedelta(days=diff_days)
                    else:  # 'this'
                        resolved = today_d + datetime.timedelta(days=target_wd - cur_wd)
                elif target == 'week' and qualifier in ('next', 'last', 'previous'):
                    step = 7 if qualifier == 'next' else -7
                    resolved = today_d + datetime.timedelta(days=step)
                elif target == 'month' and qualifier in ('next', 'last', 'previous'):
                    step = 1 if qualifier == 'next' else -1
                    resolved = _shift_months_date_or_dt(today_d, step)
                elif target == 'year' and qualifier in ('next', 'last', 'previous'):
                    step = 12 if qualifier == 'next' else -12
                    resolved = _shift_months_date_or_dt(today_d, step)

        # 4. Boundary phrases: 'start/beginning/end of (this|last|next) (week|month|year)'
        if resolved is None:
            m = re.match(
                r'^(start|beginning|end)\s+of\s+(this|last|previous|next)\s+(week|month|year)$',
                lower,
            )
            if m:
                edge, qualifier, period = m.group(1), m.group(2), m.group(3)
                step = 0 if qualifier == 'this' else (1 if qualifier == 'next' else -1)
                if period == 'week':
                    monday = today_d - datetime.timedelta(days=today_d.weekday()) + datetime.timedelta(days=7 * step)
                    resolved = monday if edge != 'end' else monday + datetime.timedelta(days=6)
                elif period == 'month':
                    shifted = _shift_months_date_or_dt(datetime.date(today_d.year, today_d.month, 1), step)
                    last = calendar.monthrange(shifted.year, shifted.month)[1]
                    resolved = shifted if edge != 'end' else datetime.date(shifted.year, shifted.month, last)
                elif period == 'year':
                    y = today_d.year + step
                    resolved = datetime.date(y, 1, 1) if edge != 'end' else datetime.date(y, 12, 31)

        if resolved is None:
            raise CanNotFormatError('Cannot parse natural-language expression: {0}'.format(string))

        if clock_time is not None:
            d = resolved.date() if isinstance(resolved, datetime.datetime) else resolved
            return datetime.datetime.combine(d, clock_time)
        return resolved

    @staticmethod
    def parse_special(string: str) -> Any:
        raise CanNotFormatError('Cannot parse special string: {0}'.format(string))

    @staticmethod
    def parse_diff(base_str):
        """
        parse string to regular timedelta
        :param base_str: str
        :return: dict
        """
        temp_dict = {'years': 0,
                     'months': 0,
                     'weeks': 0,
                     'days': 0,
                     'hours': 0,
                     'minutes': 0,
                     'seconds': 0}

        _pure_str = re.findall("[a-zA-Z]+", base_str)
        pure_num = [int(_) for _ in re.findall(r'\d+', base_str)]
        pure_str = [filter_unit(_) for _ in _pure_str]
        result_dict = dict(chain(temp_dict.items(), dict(zip(pure_str, pure_num)).items()))
        if result_dict['months'] >= 12:
            advance = result_dict['months'] // 12
            remain = result_dict['months'] % 12
            result_dict['years'] += advance
            result_dict['months'] = remain
        if result_dict['weeks']:
            result_dict['days'] += result_dict['weeks'] * 7
        return result_dict

    @staticmethod
    def from_str(date):
        """
            Given a date in the format: Jan,21st.2015
            will return a datetime of it.
        """
        month = date[:3][0] + date[:3][-2:].lower()
        if month not in NAMED_MONTHS:
            raise CanNotFormatError('Month not recognized')

        date = date.replace(',', '').replace(' ', '').replace('.', '')
        # Drop the month name: the 'st' in 'August' is not a day suffix
        date = re.sub(r'^\D+', '', date)
        try:
            day_unit = [x for x in ['st', 'rd', 'nd', 'th'] if x in date][0]
            day = int(re.search(r'\d+', date.split(day_unit)[0]).group())
            year = int(re.search(r'\d+', date.split(day_unit)[1]).group())
            numeric_month = NAMED_MONTHS[month]
            return datetime.date(int(year), numeric_month, day)
        except:
            raise CanNotFormatError('Not well formatted. Expecting something like May,21st.2015')


if __name__ == "__main__":
    BaseParser.main(_current)
