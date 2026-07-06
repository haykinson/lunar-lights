"""
Weather API integration module.
Fetches cloud cover data from Open-Meteo (free, no API key required).
"""

import logging
from datetime import datetime, timedelta
from typing import Optional
import requests


logger = logging.getLogger(__name__)


class WeatherFetcher:
    """Fetch weather data from Open-Meteo API."""

    def __init__(self, latitude: float, longitude: float):
        """
        Initialize the weather fetcher.

        Args:
            latitude: Latitude in decimal degrees
            longitude: Longitude in decimal degrees
        """
        self.latitude = latitude
        self.longitude = longitude
        self.base_url = "https://api.open-meteo.com/v1/forecast"
        self._cache = {}
        self._cache_timeout = timedelta(hours=1)

    def _get_cache_key(self, hours_ahead: int) -> str:
        """Generate cache key for a forecast request."""
        return f"{self.latitude},{self.longitude},{hours_ahead}"

    def get_cloud_cover(self, hours_ahead: int = 0) -> Optional[float]:
        """
        Get cloud cover percentage for current time or future.

        Args:
            hours_ahead: How many hours in the future (0 = now, 1 = 1 hour from now)

        Returns:
            float: Cloud cover percentage (0-100), or None if fetch fails
        """
        cache_key = self._get_cache_key(hours_ahead)

        # Check cache
        if cache_key in self._cache:
            cached_data, cached_time = self._cache[cache_key]
            if datetime.now() - cached_time < self._cache_timeout:
                logger.debug(f"Using cached cloud cover: {cached_data}%")
                return cached_data

        try:
            # Prepare API request
            params = {
                'latitude': self.latitude,
                'longitude': self.longitude,
                'hourly': 'cloud_cover',
                'forecast_days': 1,
                'timezone': 'auto'
            }

            logger.debug(f"Fetching weather data from Open-Meteo API")
            response = requests.get(self.base_url, params=params, timeout=10)
            response.raise_for_status()

            data = response.json()

            # Parse the response
            if 'hourly' in data and 'cloud_cover' in data['hourly']:
                cloud_cover_data = data['hourly']['cloud_cover']
                time_data = data['hourly']['time']

                # Find the closest time index for our target
                target_time = datetime.now() + timedelta(hours=hours_ahead)

                # Open-Meteo returns hourly data
                # Find the index that matches our target hour
                target_index = min(hours_ahead, len(cloud_cover_data) - 1)

                cloud_cover = cloud_cover_data[target_index]

                # Cache the result
                self._cache[cache_key] = (cloud_cover, datetime.now())

                logger.info(f"Cloud cover ({hours_ahead}h ahead): {cloud_cover}%")
                return float(cloud_cover)
            else:
                logger.error("Unexpected API response format")
                return None

        except requests.RequestException as e:
            logger.error(f"Failed to fetch weather data: {e}")
            return None
        except (KeyError, ValueError, IndexError) as e:
            logger.error(f"Failed to parse weather data: {e}")
            return None

    def get_evening_cloud_cover(self, evening_hour: int = 18) -> Optional[float]:
        """
        Get cloud cover for this evening.

        Args:
            evening_hour: Hour of evening to check (default 18:00 / 6 PM)

        Returns:
            float: Cloud cover percentage (0-100), or None if fetch fails
        """
        now = datetime.now()
        target_hour = datetime(now.year, now.month, now.day, evening_hour)

        # If evening_hour has passed today, get tomorrow's
        if now.hour >= evening_hour:
            target_hour += timedelta(days=1)

        hours_ahead = int((target_hour - now).total_seconds() / 3600)
        return self.get_cloud_cover(hours_ahead)

    def get_night_cloud_cover(self) -> Optional[float]:
        """
        Get average cloud cover for tonight (next 8 hours).

        Returns:
            float: Average cloud cover percentage (0-100), or None if fetch fails
        """
        samples = []

        for hour in range(0, 9, 2):  # Sample every 2 hours for 8 hours
            cloud_cover = self.get_cloud_cover(hour)
            if cloud_cover is not None:
                samples.append(cloud_cover)

        if samples:
            avg_cloud_cover = sum(samples) / len(samples)
            logger.info(f"Average night cloud cover (next 8h): {avg_cloud_cover:.1f}%")
            return avg_cloud_cover
        else:
            logger.warning("Could not get night cloud cover data")
            return None

    def clear_cache(self):
        """Clear the weather data cache."""
        self._cache.clear()
        logger.debug("Weather cache cleared")


if __name__ == "__main__":
    # Test the weather fetcher
    logging.basicConfig(level=logging.DEBUG)

    # Santa Monica, CA
    weather = WeatherFetcher(34.0195, -118.4912)

    print("Testing Weather API...")
    cloud_cover = weather.get_cloud_cover()
    if cloud_cover is not None:
        print(f"Current cloud cover: {cloud_cover}%")

    evening_clouds = weather.get_evening_cloud_cover()
    if evening_clouds is not None:
        print(f"Evening cloud cover: {evening_clouds}%")

    night_clouds = weather.get_night_cloud_cover()
    if night_clouds is not None:
        print(f"Average night cloud cover: {night_clouds}%")
