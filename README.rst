PyTime
======

|Publish to PyPI| |PyPI version| |Supported Python versions|

PyTime is an easy-to-use Python library for parsing and calculating
dates and times from strings.

It handles a wide variety of non-standard date formats and provides
convenient helpers for common date offsets, ranges, and holidays.

Installation
------------

.. code:: bash

   pip install pytime

Usage
-----

Date & Time Offsets
~~~~~~~~~~~~~~~~~~~

Calculate a ``datetime`` using human-readable offset strings. Full or
abbreviated units are accepted in any order (note: lowercase ``m``
stands for months, uppercase ``M`` for minutes):

.. code:: python

   >>> from pytime import pytime
   >>>
   >>> pytime.before('2015.5.17', '2years 3mon 23week 3d 2hr')      # 2 years, 3 months, 23 weeks, 3 days, 2 hours before 2015-05-17
   datetime.datetime(2012, 9, 5, 22, 0)
   >>>
   >>> pytime.after(pytime.tomorrow('15.5.17'), '23month3dy29minu') # 23 months, 3 days, 29 minutes after 2015-05-18
   datetime.datetime(2017, 4, 21, 0, 29)

Parsing Flexible Date Formats
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Parse non-standard date strings and Unix timestamps into
``datetime.date`` or ``datetime.datetime`` objects:

.. code:: python

   >>> pytime.parse('April 3rd 2015')
   datetime.date(2015, 4, 3)
   >>> pytime.parse('Oct, 1st. 2015')
   datetime.date(2015, 10, 1)
   >>> pytime.parse('NOV21th2015')
   datetime.date(2015, 11, 21)
   >>>
   >>> pytime.parse('2015517')
   datetime.date(2015, 5, 17)
   >>>
   >>> pytime.parse('5/17/15')
   datetime.date(2015, 5, 17)
   >>>
   >>> pytime.parse('92-11-2')
   datetime.date(1992, 11, 2)
   >>>
   >>> pytime.parse(1432310400)  # Unix timestamps are supported across all functions
   datetime.datetime(2015, 5, 23, 0, 0)

Week & Month Ranges
~~~~~~~~~~~~~~~~~~~

Compute week and month date intervals effortlessly. By default
(``clean=False``), functions return half-open ``[start, end)`` intervals
— Monday to next Monday for weeks, and 1st to next month's 1st for
months — which are convenient for date-range queries. Pass
``clean=True`` for inclusive intervals (Monday to Sunday, or 1st to the
last day of the month):

.. code:: python

   >>> pytime.this_week('2015-5-17')
   (datetime.date(2015, 5, 11), datetime.date(2015, 5, 18))

   >>> pytime.next_week('2015-6-14')                      # half-open range for next week
   (datetime.date(2015, 6, 15), datetime.date(2015, 6, 22))

   >>> pytime.last_week(pytime.mother(2013), clean=True)  # inclusive range for the week before Mother's Day 2013
   (datetime.date(2013, 4, 29), datetime.date(2013, 5, 5))

   >>> pytime.next_month('2015-10-1')
   (datetime.date(2015, 11, 1), datetime.date(2015, 12, 1))

Time Differences
~~~~~~~~~~~~~~~~

Calculate a ``timedelta`` between two date/time strings — even when
mixing ``date`` and ``datetime`` values (plain dates default to midnight
``00:00:00``):

.. code:: python

   >>> pytime.count('2015-5-17 23:23:23', '2015-5-16')
   datetime.timedelta(days=1, seconds=84203)

Holidays
~~~~~~~~

Look up common holidays for the current year or any specified year:

.. code:: python

   >>> pytime.father(2015)    # Father's Day
   datetime.date(2015, 6, 21)
   >>>
   >>> pytime.mother(2016)    # Mother's Day
   datetime.date(2016, 5, 8)
   >>>
   >>> pytime.easter(1999)    # Easter
   datetime.date(1999, 4, 4)
   >>>
   >>> pytime.vatertag(2020)  # Father's Day in Germany
   datetime.date(2020, 5, 21)

Date Ranges
~~~~~~~~~~~

List all dates between two endpoints:

.. code:: python

   >>> pytime.days_range('2015-5-17', '2015-5-23')
   [datetime.date(2015, 5, 23),
    datetime.date(2015, 5, 22),
    datetime.date(2015, 5, 21),
    datetime.date(2015, 5, 20),
    datetime.date(2015, 5, 19),
    datetime.date(2015, 5, 18),
    datetime.date(2015, 5, 17)]

...and other useful helpers.

Contributors
------------

-  Sinux
-  `felipevolpone <https://github.com/felipevolpone>`__
-  `fy <https://github.com/fy0>`__
-  `Joshua Dong <https://github.com/Joshua1986>`__
-  `Dinko Pehar <https://github.com/PinkFrojd>`__

License
-------

MIT

.. |Publish to PyPI| image:: https://github.com/shinux/PyTime/actions/workflows/publish.yml/badge.svg
   :target: https://github.com/shinux/PyTime/actions/workflows/publish.yml
.. |PyPI version| image:: https://img.shields.io/pypi/v/pytime.svg
   :target: https://pypi.org/project/pytime/
.. |Supported Python versions| image:: https://img.shields.io/pypi/pyversions/pytime.svg
   :target: https://pypi.org/project/pytime/
