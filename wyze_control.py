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

    def connect(self) -> bool:
        """
        Connect to Wyze API and discover bulbs.

        Returns:
            bool: True if connection successful
        """
        try:
            logger.info("Connecting to Wyze API...")
            self.client = Client(email=self.email, password=self.password, key_id=self.key_id, api_key=self.api_key)

            # Get all bulbs
            logger.info("Discovering bulbs...")
            all_devices = self.client.devices_list()

            # Filter for bulbs
            self.bulbs = [
                device for device in all_devices
                if device.type in ['Light', 'MeshLight']
            ]

            if not self.bulbs:
                logger.error("No Wyze bulbs found on account")
                return False

            # Filter by name if specified
            if self.target_bulb_names:
                self.bulbs = [
                    bulb for bulb in self.bulbs
                    if bulb.nickname in self.target_bulb_names
                ]

                if not self.bulbs:
                    logger.error(f"None of the specified bulbs found: {self.target_bulb_names}")
                    return False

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

    def _reconnect(self) -> bool:
        logger.info("Reconnecting to Wyze API to refresh access token...")
        self.client = None
        self.bulbs = []
        self._last_state = {}
        return self.connect()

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
        if not self.client or not self.bulbs:
            logger.error("Not connected to Wyze API")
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
                        logger.warning(f"Access token expired while updating {bulb.nickname}, reconnecting...")
                        if not self._reconnect():
                            logger.error("Reconnect failed, giving up on this update")
                            success = False
                            break
                        # find the refreshed bulb object by mac (connect() repopulates self.bulbs)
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
        if not self.bulbs:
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
