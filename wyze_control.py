"""
Wyze smart bulb control module.
Uses the wyze-sdk library to control Wyze bulbs.
"""

import logging
import time
from typing import List, Tuple, Optional
from wyze_sdk import Client
from wyze_sdk.errors import WyzeApiError


logger = logging.getLogger(__name__)

# Reconnect backoff after a failed connection attempt (seconds)
RECONNECT_BACKOFF_INITIAL = 60
RECONNECT_BACKOFF_MAX = 1800
# Proactively rotate the access token this often (Wyze tokens expire after ~48h)
TOKEN_REFRESH_INTERVAL = 12 * 3600


class WyzeBulbController:
    """Control Wyze smart bulbs."""

    def __init__(self, email: str, password: str, key_id: str, api_key: str, bulb_names: List[str] = None):
        """
        Initialize the Wyze bulb controller.

        Args:
            email: Wyze account email
            password: Wyze account password
            bulb_names: List of bulb names to control (None = all bulbs)
        """
        self.email = email
        self.password = password
        self.key_id = key_id
        self.api_key = api_key
        self.target_bulb_names = bulb_names
        self.client = None
        self.bulbs = []
        self._last_state = {}  # Track last known state to avoid redundant updates
        self._last_auth = 0.0  # monotonic time of last successful login/refresh
        self._next_connect_attempt = 0.0
        self._backoff = RECONNECT_BACKOFF_INITIAL

    def connect(self) -> bool:
        """
        Connect to Wyze API and discover bulbs.

        Returns:
            bool: True if connection successful
        """
        try:
            logger.info("Connecting to Wyze API...")
            client = Client(email=self.email, password=self.password, key_id=self.key_id, api_key=self.api_key)

            # Get all bulbs
            logger.info("Discovering bulbs...")
            all_devices = client.devices_list()

            # Filter for bulbs
            bulbs = [
                device for device in all_devices
                if device.type in ['Light', 'MeshLight']
            ]

            if not bulbs:
                logger.error("No Wyze bulbs found on account")
                return False

            # Filter by name if specified
            if self.target_bulb_names:
                bulbs = [
                    bulb for bulb in bulbs
                    if bulb.nickname in self.target_bulb_names
                ]

                if not bulbs:
                    logger.error(f"None of the specified bulbs found: {self.target_bulb_names}")
                    return False

            # Only replace the working state once the new connection is fully usable
            self.client = client
            self.bulbs = bulbs
            self._last_state = {}  # force bulbs to be re-sent their state
            self._last_auth = time.monotonic()
            self._backoff = RECONNECT_BACKOFF_INITIAL
            self._next_connect_attempt = 0.0

            logger.info(f"Found {len(self.bulbs)} bulb(s):")
            for bulb in self.bulbs:
                logger.info(f"  - {bulb.nickname} ({bulb.mac})")

            return True

        except WyzeApiError as e:
            logger.error(f"Failed to connect to Wyze API: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error connecting to Wyze: {e}")
            return False

    def _is_token_expired(self, e: WyzeApiError) -> bool:
        return 'access token' in str(e).lower()

    def _ensure_connected(self) -> bool:
        """
        Make sure we have a usable client, reconnecting (with backoff) if needed.
        Also proactively rotates the access token before it expires.
        """
        if self.client and self.bulbs:
            if time.monotonic() - self._last_auth > TOKEN_REFRESH_INTERVAL:
                return self._refresh_session()
            return True

        now = time.monotonic()
        if now < self._next_connect_attempt:
            logger.debug("Wyze API unavailable, waiting before next reconnect attempt")
            return False

        if self.connect():
            logger.info("Reconnected to Wyze API")
            return True

        self._next_connect_attempt = now + self._backoff
        logger.warning(f"Wyze reconnect failed; next attempt in {self._backoff}s")
        self._backoff = min(self._backoff * 2, RECONNECT_BACKOFF_MAX)
        return False

    def _refresh_session(self) -> bool:
        """Rotate the access token using the refresh token; fall back to a full re-login."""
        try:
            self.client.refresh_token()
            self._last_auth = time.monotonic()
            logger.info("Refreshed Wyze access token")
            return True
        except Exception as e:
            logger.warning(f"Wyze token refresh failed ({e}), logging in again...")
            return self._reconnect()

    def _reconnect(self) -> bool:
        """Drop the current session and log in again immediately (backoff applies on failure)."""
        self.client = None
        self.bulbs = []
        self._last_state = {}
        self._next_connect_attempt = 0.0
        return self._ensure_connected()

    def _update_bulb(self, bulb, rgb: Tuple[int, int, int], brightness: int) -> None:
        """Send API commands for a single bulb (no retry logic here)."""
        state_key = (bulb.mac, rgb, brightness)
        if state_key == self._last_state.get(bulb.mac):
            logger.debug(f"Bulb {bulb.nickname} already in correct state, skipping")
            return

        logger.info(f"Setting {bulb.nickname} to RGB{rgb} at {brightness}%")

        if brightness > 0:
            self.client.bulbs.set_color(
                device_mac=bulb.mac,
                device_model=bulb.product.model,
                color=f"{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"
            )
            self.client.bulbs.set_brightness(
                device_mac=bulb.mac,
                device_model=bulb.product.model,
                brightness=brightness
            )
            self.client.bulbs.turn_on(
                device_mac=bulb.mac,
                device_model=bulb.product.model
            )
        else:
            logger.info(f"Turning off {bulb.nickname}")
            self.client.bulbs.turn_off(
                device_mac=bulb.mac,
                device_model=bulb.product.model
            )

        self._last_state[bulb.mac] = state_key

    def set_color_and_brightness(self, rgb: Tuple[int, int, int],
                                brightness: int,
                                bulb_index: int = None,
                                transition_time: float = 2.5) -> bool:
        """
        Set bulb color and brightness.

        Args:
            rgb: RGB color tuple (0-255, 0-255, 0-255)
            brightness: Brightness level (0-100)
            bulb_index: Specific bulb index (None = all bulbs)
            transition_time: Transition duration in seconds

        Returns:
            bool: True if successful
        """
        if not self._ensure_connected():
            return False

        # Determine which bulbs to update
        if bulb_index is not None and 0 <= bulb_index < len(self.bulbs):
            target_bulbs = [self.bulbs[bulb_index]]
        else:
            target_bulbs = self.bulbs

        success = True

        for bulb in target_bulbs:
            for attempt in range(2):
                try:
                    self._update_bulb(bulb, rgb, brightness)
                    break
                except WyzeApiError as e:
                    if self._is_token_expired(e) and attempt == 0:
                        logger.warning(f"Access token expired while updating {bulb.nickname}, refreshing...")
                        if not self._refresh_session():
                            logger.error("Reconnect failed, giving up on this update")
                            success = False
                            break
                        # find the refreshed bulb object by mac (a re-login repopulates self.bulbs)
                        refreshed = next((b for b in self.bulbs if b.mac == bulb.mac), None)
                        if refreshed:
                            bulb = refreshed
                        # loop continues to attempt == 1
                    else:
                        logger.error(f"Failed to update {bulb.nickname}: {e}")
                        success = False
                        break
                except Exception as e:
                    logger.error(f"Unexpected error updating {bulb.nickname}: {e}")
                    success = False
                    break

        # Small delay to allow transitions
        if transition_time > 0:
            time.sleep(min(transition_time, 1.0))

        return success

    def set_synchronized(self, rgb: Tuple[int, int, int],
                        brightness: int,
                        transition_time: float = 2.5) -> bool:
        """
        Set all bulbs to the same color and brightness.

        Args:
            rgb: RGB color tuple (0-255, 0-255, 0-255)
            brightness: Brightness level (0-100)
            transition_time: Transition duration in seconds

        Returns:
            bool: True if successful
        """
        return self.set_color_and_brightness(
            rgb, brightness, bulb_index=None, transition_time=transition_time
        )

    def set_alternating(self, colors: List[Tuple[int, int, int]],
                       brightness: int,
                       transition_time: float = 2.5) -> bool:
        """
        Set bulbs to alternating colors.

        Args:
            colors: List of RGB tuples for each bulb
            brightness: Brightness level (0-100)
            transition_time: Transition duration in seconds

        Returns:
            bool: True if successful
        """
        if not self._ensure_connected():
            return False

        success = True
        for i, bulb in enumerate(self.bulbs):
            color_index = i % len(colors)
            if not self.set_color_and_brightness(
                colors[color_index], brightness, bulb_index=i,
                transition_time=transition_time
            ):
                success = False

        return success

    def turn_off_all(self) -> bool:
        """
        Turn off all bulbs.

        Returns:
            bool: True if successful
        """
        return self.set_synchronized((0, 0, 0), 0)

    def get_bulb_count(self) -> int:
        """
        Get the number of controlled bulbs.

        Returns:
            int: Number of bulbs
        """
        return len(self.bulbs)


if __name__ == "__main__":
    # Test the Wyze controller
    # NOTE: Replace with your actual credentials for testing
    logging.basicConfig(level=logging.DEBUG)

    import os

    email = os.environ.get('WYZE_EMAIL', 'your_email@example.com')
    password = os.environ.get('WYZE_PASSWORD', 'your_password')

    controller = WyzeBulbController(email, password)

    if controller.connect():
        print(f"Successfully connected! Found {controller.get_bulb_count()} bulb(s)")

        # Test color changes
        print("\nTesting colors...")

        # Blue
        print("Setting to blue...")
        controller.set_synchronized((0, 0, 255), 100)
        time.sleep(3)

        # Yellow
        print("Setting to yellow...")
        controller.set_synchronized((255, 255, 0), 100)
        time.sleep(3)

        # White
        print("Setting to white...")
        controller.set_synchronized((255, 255, 255), 100)
        time.sleep(3)

        # Dim to 50%
        print("Dimming to 50%...")
        controller.set_synchronized((255, 255, 255), 50)
        time.sleep(3)

        # Turn off
        print("Turning off...")
        controller.turn_off_all()

        print("\nTest complete!")
    else:
        print("Failed to connect to Wyze API")
