"""
Solar calculations module for sunrise, sunset, and civil twilight times.
Handles brightness scheduling based on sun position.
"""

import math
from datetime import datetime, timedelta, timezone
from typing import Tuple, Optional
import pytz


class SunCalculator:
    """Calculate sunrise, sunset, and twilight times for a given location."""

    def __init__(self, latitude: float, longitude: float, tz_name: str):
        """
        Initialize the sun calculator.

        Args:
            latitude: Latitude in decimal degrees (-90 to 90)
            longitude: Longitude in decimal degrees (-180 to 180)
            tz_name: Timezone name (e.g., 'America/Los_Angeles')
        """
        self.latitude = latitude
        self.longitude = longitude
        self.timezone = pytz.timezone(tz_name)

    def _julian_day(self, dt: datetime) -> float:
        """Calculate Julian day number for a datetime."""
        a = (14 - dt.month) // 12
        y = dt.year + 4800 - a
        m = dt.month + 12 * a - 3

        jdn = (dt.day + (153 * m + 2) // 5 + 365 * y +
               y // 4 - y // 100 + y // 400 - 32045)

        # Add time of day
        jd = jdn + (dt.hour - 12) / 24.0 + dt.minute / 1440.0 + dt.second / 86400.0

        return jd

    def _calculate_sun_position(self, jd: float) -> Tuple[float, float]:
        """
        Calculate solar position (azimuth and altitude).

        Args:
            jd: Julian day

        Returns:
            Tuple of (altitude, azimuth) in degrees
        """
        # Calculate time in Julian centuries from J2000.0
        t = (jd - 2451545.0) / 36525.0

        # Mean longitude of the Sun
        l0 = (280.46646 + 36000.76983 * t + 0.0003032 * t * t) % 360

        # Mean anomaly of the Sun
        m = (357.52911 + 35999.05029 * t - 0.0001537 * t * t) % 360
        m_rad = math.radians(m)

        # Equation of center
        c = ((1.914602 - 0.004817 * t - 0.000014 * t * t) * math.sin(m_rad) +
             (0.019993 - 0.000101 * t) * math.sin(2 * m_rad) +
             0.000289 * math.sin(3 * m_rad))

        # True longitude
        true_long = (l0 + c) % 360

        # Apparent longitude
        omega = 125.04 - 1934.136 * t
        lambda_sun = true_long - 0.00569 - 0.00478 * math.sin(math.radians(omega))

        # Obliquity of the ecliptic
        epsilon = (23.439291 - 0.0130042 * t - 0.00000016 * t * t +
                  0.000000504 * t * t * t)
        epsilon_rad = math.radians(epsilon)
        lambda_rad = math.radians(lambda_sun)

        # Declination
        sin_dec = math.sin(epsilon_rad) * math.sin(lambda_rad)
        declination = math.degrees(math.asin(sin_dec))

        # Greenwich mean sidereal time
        gmst = (280.46061837 + 360.98564736629 * (jd - 2451545.0) +
                0.000387933 * t * t - t * t * t / 38710000.0) % 360

        # Local sidereal time
        lst = (gmst + self.longitude) % 360

        # Hour angle
        alpha = math.degrees(math.atan2(
            math.sin(lambda_rad) * math.cos(epsilon_rad),
            math.cos(lambda_rad)
        ))
        hour_angle = (lst - alpha) % 360
        if hour_angle > 180:
            hour_angle -= 360

        # Convert to radians for final calculation
        lat_rad = math.radians(self.latitude)
        dec_rad = math.radians(declination)
        ha_rad = math.radians(hour_angle)

        # Calculate altitude
        sin_alt = (math.sin(lat_rad) * math.sin(dec_rad) +
                   math.cos(lat_rad) * math.cos(dec_rad) * math.cos(ha_rad))
        altitude = math.degrees(math.asin(sin_alt))

        return altitude

    def _find_sun_event(self, date: datetime, altitude_target: float,
                       is_rising: bool) -> Optional[datetime]:
        """
        Find the time when sun reaches a specific altitude.

        Args:
            date: Date to search (time will be adjusted)
            altitude_target: Target altitude in degrees
            is_rising: True for rising events (sunrise), False for setting

        Returns:
            datetime when sun reaches target altitude, or None if not found
        """
        # Start search at noon local time
        noon_local = self.timezone.localize(
            datetime(date.year, date.month, date.day, 12, 0, 0)
        )
        noon_utc = noon_local.astimezone(timezone.utc)

        # Search window: 12 hours before/after noon
        start_time = noon_utc - timedelta(hours=12)
        end_time = noon_utc + timedelta(hours=12)

        # Binary search for the event time
        while (end_time - start_time).total_seconds() > 60:  # 1 minute precision
            mid_time = start_time + (end_time - start_time) / 2
            jd = self._julian_day(mid_time)
            altitude = self._calculate_sun_position(jd)

            if is_rising:
                if altitude < altitude_target:
                    start_time = mid_time
                else:
                    end_time = mid_time
            else:
                if altitude > altitude_target:
                    start_time = mid_time
                else:
                    end_time = mid_time

        result = start_time + (end_time - start_time) / 2
        return result.astimezone(self.timezone)

    def get_sun_times(self, date: datetime = None) -> dict:
        """
        Get sunrise, sunset, and civil twilight times for a given date.

        Civil twilight: Sun is 6 degrees below horizon
        Sunrise/Sunset: Sun is -0.833 degrees (accounting for refraction and diameter)

        Args:
            date: Date to calculate for (uses current date if None)

        Returns:
            Dictionary with times:
            - morning_civil_twilight_start: Dawn begins
            - sunrise: Sun appears above horizon
            - sunset: Sun disappears below horizon
            - evening_civil_twilight_end: Dusk ends
        """
        if date is None:
            date = datetime.now(self.timezone)
        else:
            date = self.timezone.localize(date) if date.tzinfo is None else date

        # Define altitude targets
        CIVIL_TWILIGHT_ANGLE = -6.0  # 6 degrees below horizon
        SUNRISE_SUNSET_ANGLE = -0.833  # Accounts for refraction and sun's diameter

        times = {}

        # Morning civil twilight start (sun rising to -6°)
        times['morning_civil_twilight_start'] = self._find_sun_event(
            date, CIVIL_TWILIGHT_ANGLE, is_rising=True
        )

        # Sunrise (sun rising to -0.833°)
        times['sunrise'] = self._find_sun_event(
            date, SUNRISE_SUNSET_ANGLE, is_rising=True
        )

        # Sunset (sun setting to -0.833°)
        times['sunset'] = self._find_sun_event(
            date, SUNRISE_SUNSET_ANGLE, is_rising=False
        )

        # Evening civil twilight end (sun setting to -6°)
        times['evening_civil_twilight_end'] = self._find_sun_event(
            date, CIVIL_TWILIGHT_ANGLE, is_rising=False
        )

        return times

    def get_brightness_schedule(self, current_time: datetime = None) -> float:
        """
        Calculate the target brightness (0.0 to 1.0) based on sun position.

        Schedule:
        - Full brightness: After evening civil twilight ends
        - Gradual dim: Sunset → Morning civil twilight end
        - Off: During day (after morning civil twilight ends, before sunset)
        - Gradual brighten: Sunset → Evening civil twilight ends

        Args:
            current_time: Current time (uses now if None)

        Returns:
            float: Target brightness from 0.0 (off) to 1.0 (full brightness)
        """
        if current_time is None:
            current_time = datetime.now(self.timezone)
        else:
            if current_time.tzinfo is None:
                current_time = self.timezone.localize(current_time)
            else:
                current_time = current_time.astimezone(self.timezone)

        # Get today's sun times
        sun_times = self.get_sun_times(current_time)

        morning_twilight_end = sun_times['morning_civil_twilight_start']
        sunset = sun_times['sunset']
        evening_twilight_end = sun_times['evening_civil_twilight_end']

        # Check if we need yesterday's evening times
        if current_time < morning_twilight_end:
            # Early morning - might still be in yesterday's evening period
            yesterday = current_time - timedelta(days=1)
            yesterday_times = self.get_sun_times(yesterday)
            yesterday_evening_end = yesterday_times['evening_civil_twilight_end']

            if current_time > yesterday_evening_end:
                # We're past yesterday's evening twilight - full brightness
                return 1.0
            else:
                # Still in yesterday's evening transition
                sunset_yesterday = yesterday_times['sunset']
                duration = (yesterday_evening_end - sunset_yesterday).total_seconds()
                if duration > 0:
                    elapsed = (current_time - sunset_yesterday).total_seconds()
                    brightness = min(1.0, elapsed / duration)
                    return max(0.0, brightness)
                return 0.0

        # Morning dimming phase: morning twilight start → morning twilight end
        if current_time < morning_twilight_end:
            morning_twilight_start = sun_times['morning_civil_twilight_start']
            duration = (morning_twilight_end - morning_twilight_start).total_seconds()
            if duration > 0:
                elapsed = (current_time - morning_twilight_start).total_seconds()
                brightness = 1.0 - (elapsed / duration)  # Dim from 1.0 to 0.0
                return max(0.0, brightness)
            return 0.0

        # Daytime: Off
        if current_time < sunset:
            return 0.0

        # Evening brightening phase: sunset → evening twilight end
        if current_time < evening_twilight_end:
            duration = (evening_twilight_end - sunset).total_seconds()
            if duration > 0:
                elapsed = (current_time - sunset).total_seconds()
                brightness = elapsed / duration  # Brighten from 0.0 to 1.0
                return min(1.0, brightness)
            return 1.0

        # Night time: Full brightness
        return 1.0


if __name__ == "__main__":
    # Test the sun calculations
    # Santa Monica, CA
    calc = SunCalculator(34.0195, -118.4912, "America/Los_Angeles")

    now = datetime.now()
    times = calc.get_sun_times(now)

    print(f"Sun times for {now.strftime('%Y-%m-%d')}:")
    print(f"  Morning Civil Twilight Start: {times['morning_civil_twilight_start'].strftime('%H:%M:%S')}")
    print(f"  Sunrise: {times['sunrise'].strftime('%H:%M:%S')}")
    print(f"  Sunset: {times['sunset'].strftime('%H:%M:%S')}")
    print(f"  Evening Civil Twilight End: {times['evening_civil_twilight_end'].strftime('%H:%M:%S')}")

    brightness = calc.get_brightness_schedule(now)
    print(f"\nCurrent brightness level: {brightness * 100:.1f}%")
