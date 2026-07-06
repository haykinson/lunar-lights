"""
Holiday detection and color pattern module.
Handles special holiday lighting modes with priority system.
"""

import logging
from datetime import datetime, timedelta
from typing import Optional, Tuple, List
import pytz


logger = logging.getLogger(__name__)


class HolidayDetector:
    """Detect holidays and return appropriate colors."""

    def __init__(self, config: dict, timezone: str = "America/Los_Angeles"):
        """
        Initialize the holiday detector.

        Args:
            config: Configuration dictionary with holiday settings
            timezone: Timezone name
        """
        self.config = config
        self.timezone = pytz.timezone(timezone)
        self.enabled = config.get('holidays', {}).get('enabled', True)

    def _get_hanukkah_dates(self, year: int) -> Tuple[datetime, datetime]:
        """
        Calculate Hanukkah dates for a given Gregorian year.

        Hanukkah starts on 25 Kislev and lasts 8 days.
        This is a simplified calculation - for production, use a proper
        Hebrew calendar library like convertdate.

        Args:
            year: Gregorian year

        Returns:
            Tuple of (start_date, end_date)
        """
        # Hanukkah dates for common years (simplified lookup)
        # In production, you'd want to use a Hebrew calendar library
        hanukkah_lookup = {
            2024: (datetime(2024, 12, 25), datetime(2025, 1, 2)),
            2025: (datetime(2025, 12, 14), datetime(2025, 12, 22)),
            2026: (datetime(2026, 12, 4), datetime(2026, 12, 12)),
            2027: (datetime(2027, 12, 24), datetime(2028, 1, 1)),
            2028: (datetime(2028, 12, 12), datetime(2028, 12, 20)),
            2029: (datetime(2029, 12, 1), datetime(2029, 12, 9)),
            2030: (datetime(2030, 12, 20), datetime(2030, 12, 28)),
        }

        if year in hanukkah_lookup:
            start, end = hanukkah_lookup[year]
            return (
                self.timezone.localize(start),
                self.timezone.localize(end)
            )

        return None, None

    def _parse_date_range(self, start_str: str, end_str: str,
                          current_date: datetime) -> Tuple[datetime, datetime]:
        """
        Parse date range strings (MM-DD format) into datetime objects.

        Handles year boundaries (e.g., Dec 25 - Jan 5).

        Args:
            start_str: Start date in MM-DD format
            end_str: End date in MM-DD format
            current_date: Current date for context

        Returns:
            Tuple of (start_datetime, end_datetime)
        """
        start_month, start_day = map(int, start_str.split('-'))
        end_month, end_day = map(int, end_str.split('-'))

        year = current_date.year

        start_date = self.timezone.localize(
            datetime(year, start_month, start_day)
        )
        end_date = self.timezone.localize(
            datetime(year, end_month, end_day)
        )

        # Handle year boundary (e.g., Christmas: Dec 25 - Jan 5)
        if end_date < start_date:
            # End date is in the next year
            if current_date.month == 12:
                # We're in December, end date is next year
                end_date = self.timezone.localize(
                    datetime(year + 1, end_month, end_day)
                )
            else:
                # We're in January, start date was last year
                start_date = self.timezone.localize(
                    datetime(year - 1, start_month, start_day)
                )

        return start_date, end_date

    def _is_in_date_range(self, current_date: datetime,
                          start: datetime, end: datetime) -> bool:
        """
        Check if current_date is within start and end dates.

        Args:
            current_date: Date to check
            start: Start of range
            end: End of range

        Returns:
            bool: True if current_date is in range
        """
        # Make sure all dates are in the same timezone
        current_date = current_date.astimezone(self.timezone)
        start = start.astimezone(self.timezone)
        end = end.astimezone(self.timezone)

        # Compare dates only (ignore time)
        current = current_date.date()
        start_d = start.date()
        end_d = end.date()

        return start_d <= current <= end_d

    def get_holiday_color(self, current_date: datetime = None,
                          bulb_index: int = 0) -> Optional[Tuple[int, int, int]]:
        """
        Get the color for current holiday, if any.

        Priority order (first match wins):
        1. Hanukkah
        2. Christmas
        3. July 4th
        4. Valentine's Day
        5. New Year's
        6. Halloween Week

        Args:
            current_date: Current date/time (uses now if None)
            bulb_index: Which bulb (0 or 1) for alternating patterns

        Returns:
            RGB tuple if holiday is active, None otherwise
        """
        if not self.enabled:
            return None

        if current_date is None:
            current_date = datetime.now(self.timezone)
        else:
            current_date = current_date.astimezone(self.timezone)

        patterns = self.config['holidays']['patterns']

        # 1. Check Hanukkah (computed)
        if 'hanukkah' in patterns:
            pattern = patterns['hanukkah']
            start, end = self._get_hanukkah_dates(current_date.year)
            if start and end and self._is_in_date_range(current_date, start, end):
                logger.info("Holiday mode: Hanukkah")
                return tuple(pattern['color'])

        # 2. Check Christmas (12 days: Dec 25 - Jan 5)
        if 'christmas' in patterns:
            pattern = patterns['christmas']
            start, end = self._parse_date_range(
                pattern['start'], pattern['end'], current_date
            )
            if self._is_in_date_range(current_date, start, end):
                logger.info("Holiday mode: Christmas")
                # Alternating daily
                days_since_start = (current_date.date() - start.date()).days
                color_index = days_since_start % 2
                # If two bulbs alternating, flip color for second bulb
                if bulb_index == 1:
                    color_index = 1 - color_index
                return tuple(pattern['colors'][color_index])

        # 3. Check July 4th (July 1-4)
        if 'july_fourth' in patterns:
            pattern = patterns['july_fourth']
            start, end = self._parse_date_range(
                pattern['start'], pattern['end'], current_date
            )
            if self._is_in_date_range(current_date, start, end):
                logger.info("Holiday mode: Independence Day")
                # Alternating daily
                days_since_start = (current_date.date() - start.date()).days
                color_index = days_since_start % 2
                # If two bulbs alternating, flip color for second bulb
                if bulb_index == 1:
                    color_index = 1 - color_index
                return tuple(pattern['colors'][color_index])

        # 4. Check Valentine's Day (Feb 14)
        if 'valentines' in patterns:
            pattern = patterns['valentines']
            start, end = self._parse_date_range(
                pattern['start'], pattern['end'], current_date
            )
            if self._is_in_date_range(current_date, start, end):
                logger.info("Holiday mode: Valentine's Day")
                return tuple(pattern['color'])

        # 5. Check New Year's (Jan 1)
        if 'new_years' in patterns:
            pattern = patterns['new_years']
            start, end = self._parse_date_range(
                pattern['start'], pattern['end'], current_date
            )
            if self._is_in_date_range(current_date, start, end):
                logger.info("Holiday mode: New Year's Day")
                return tuple(pattern['color'])

        # 6. Check Halloween Week (Oct 25-31)
        if 'halloween_week' in patterns:
            pattern = patterns['halloween_week']
            start, end = self._parse_date_range(
                pattern['start'], pattern['end'], current_date
            )
            if self._is_in_date_range(current_date, start, end):
                logger.info("Holiday mode: Halloween Week")
                return tuple(pattern['color'])

        # No holiday active
        return None

    def is_holiday_active(self, current_date: datetime = None) -> bool:
        """
        Check if any holiday is currently active.

        Args:
            current_date: Current date/time (uses now if None)

        Returns:
            bool: True if a holiday is active
        """
        return self.get_holiday_color(current_date) is not None


if __name__ == "__main__":
    # Test the holiday detector
    logging.basicConfig(level=logging.DEBUG)

    # Load a sample config
    sample_config = {
        'holidays': {
            'enabled': True,
            'patterns': {
                'christmas': {
                    'start': '12-25',
                    'end': '01-05',
                    'colors': [[255, 0, 0], [0, 255, 0]],
                    'mode': 'alternating_daily'
                },
                'july_fourth': {
                    'start': '07-01',
                    'end': '07-04',
                    'colors': [[255, 0, 0], [0, 0, 255]],
                    'mode': 'alternating_daily'
                },
                'valentines': {
                    'start': '02-14',
                    'end': '02-14',
                    'color': [255, 105, 180],
                    'mode': 'solid'
                },
                'new_years': {
                    'start': '01-01',
                    'end': '01-01',
                    'color': [255, 255, 255],
                    'mode': 'solid'
                },
                'halloween_week': {
                    'start': '10-25',
                    'end': '10-31',
                    'color': [255, 140, 0],
                    'mode': 'solid'
                }
            }
        }
    }

    detector = HolidayDetector(sample_config)

    # Test with current date
    now = datetime.now()
    print(f"Testing for {now.strftime('%Y-%m-%d')}")

    color = detector.get_holiday_color(now, bulb_index=0)
    if color:
        print(f"Holiday color (Bulb 0): RGB{color}")
    else:
        print("No holiday active")

    # Test specific dates
    test_dates = [
        datetime(2026, 1, 1),   # New Year's
        datetime(2026, 2, 14),  # Valentine's
        datetime(2026, 7, 4),   # July 4th
        datetime(2026, 10, 31), # Halloween
        datetime(2026, 12, 25), # Christmas
    ]

    for test_date in test_dates:
        color = detector.get_holiday_color(test_date, bulb_index=0)
        print(f"{test_date.strftime('%Y-%m-%d')}: {color if color else 'No holiday'}")
