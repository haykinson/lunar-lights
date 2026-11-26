#!/usr/bin/env python3
"""
Lunar Lights - Main control loop
Orchestrates moon phase lighting with weather awareness and holiday modes.
"""

import logging
import logging.handlers
import time
import signal
import sys
from datetime import datetime, timezone
from pathlib import Path
import yaml

# Import our modules
from moon_phase import get_moon_phase, get_moon_color, get_moon_phase_name
from sun_times import SunCalculator
from weather import WeatherFetcher
from holidays import HolidayDetector
from wyze_control import WyzeBulbController


# Global flag for graceful shutdown
running = True


def signal_handler(sig, frame):
    """Handle shutdown signals gracefully."""
    global running
    logger.info("Shutdown signal received, cleaning up...")
    running = False


def setup_logging(config: dict) -> logging.Logger:
    """
    Setup logging with rotation.

    Args:
        config: Configuration dictionary

    Returns:
        Logger instance
    """
    log_config = config.get('logging', {})
    log_level = getattr(logging, log_config.get('level', 'INFO'))
    log_file = log_config.get('file', '/var/log/lunar-lights.log')
    max_size = log_config.get('max_size_mb', 10) * 1024 * 1024
    backup_count = log_config.get('backup_count', 3)

    # Create logger
    logger = logging.getLogger('lunar_lights')
    logger.setLevel(log_level)

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    # File handler with rotation
    try:
        # Make sure log directory exists
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)

        file_handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=max_size,
            backupCount=backup_count
        )
        file_handler.setLevel(log_level)
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)
        # Also capture Wyze controller messages (connect/refresh failures) in the log file
        wyze_logger = logging.getLogger('wyze_control')
        wyze_logger.setLevel(log_level)
        wyze_logger.addHandler(file_handler)
    except PermissionError:
        logger.warning(f"Cannot write to {log_file}, logging to console only")

    return logger


def load_config(config_path: str = 'config.yaml') -> dict:
    """
    Load configuration from YAML file.

    Args:
        config_path: Path to config file

    Returns:
        Configuration dictionary
    """
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        return config
    except FileNotFoundError:
        print(f"Error: Configuration file '{config_path}' not found")
        sys.exit(1)
    except yaml.YAMLError as e:
        print(f"Error parsing configuration file: {e}")
        sys.exit(1)


def main():
    """Main control loop."""
    global running, logger

    # Load configuration
    config = load_config()

    # Setup logging
    logger = setup_logging(config)
    logger.info("=" * 60)
    logger.info("Lunar Lights System Starting")
    logger.info("=" * 60)

    # Register signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # Initialize components
    logger.info("Initializing components...")

    # Location
    location = config['location']
    latitude = location['latitude']
    longitude = location['longitude']
    tz = location['timezone']

    logger.info(f"Location: {latitude}, {longitude} ({tz})")

    # Sun calculator
    sun_calc = SunCalculator(latitude, longitude, tz)

    # Weather fetcher
    weather = WeatherFetcher(latitude, longitude)

    # Holiday detector
    holiday_detector = HolidayDetector(config, tz)

    # Wyze controller
    wyze_config = config['wyze']
    controller = WyzeBulbController(
        email=wyze_config['email'],
        password=wyze_config['password'],
        key_id=wyze_config['key_id'],
        api_key=wyze_config['api_key'],
        bulb_names=wyze_config.get('bulb_names')
    )

    # Connect to Wyze
    logger.info("Connecting to Wyze bulbs...")
    if not controller.connect():
        logger.error("Failed to connect to Wyze bulbs, exiting")
        sys.exit(1)

    logger.info(f"Successfully connected to {controller.get_bulb_count()} bulb(s)")

    # Get settings
    update_interval = config.get('update_interval', 60)
    transition_time = config.get('transitions', {}).get('fade_duration', 2.5)

    logger.info(f"Update interval: {update_interval} seconds")
    logger.info("System ready, entering main loop")

    # Last weather fetch time
    last_weather_fetch = None
    weather_cache_duration = 3600  # 1 hour

    # Main control loop
    while running:
        try:
            now = datetime.now()
            utcnow = datetime.now(timezone.utc)

            # Get brightness schedule
            brightness_factor = sun_calc.get_brightness_schedule(now)
            brightness_percent = int(brightness_factor * 100)

            logger.debug(f"Current brightness factor: {brightness_factor:.2f} ({brightness_percent}%)")

            # If lights should be off, turn them off and skip color calculation
            if brightness_percent == 0:
                logger.debug("Lights should be off (daytime)")
                controller.turn_off_all()
                time.sleep(update_interval)
                continue

            # Check for holiday mode
            holiday_color_bulb0 = holiday_detector.get_holiday_color(now, bulb_index=0)
            holiday_color_bulb1 = holiday_detector.get_holiday_color(now, bulb_index=1)

            if holiday_color_bulb0 is not None:
                # Holiday mode active
                if holiday_color_bulb0 == holiday_color_bulb1:
                    # Synchronized color
                    logger.debug(f"Holiday mode (synchronized): RGB{holiday_color_bulb0}")
                    controller.set_synchronized(
                        holiday_color_bulb0,
                        brightness_percent,
                        transition_time=transition_time
                    )
                else:
                    # Alternating colors
                    logger.debug(f"Holiday mode (alternating): RGB{holiday_color_bulb0} / RGB{holiday_color_bulb1}")
                    controller.set_alternating(
                        [holiday_color_bulb0, holiday_color_bulb1],
                        brightness_percent,
                        transition_time=transition_time
                    )

            else:
                # Normal moon phase mode
                # Fetch weather if needed
                if (last_weather_fetch is None or
                    (now - last_weather_fetch).total_seconds() > weather_cache_duration):
                    logger.info("Fetching weather data...")
                    last_weather_fetch = now

                # Get current cloud cover
                cloud_cover = weather.get_cloud_cover(0)
                if cloud_cover is None:
                    logger.warning("Could not get cloud cover, assuming clear skies")
                    cloud_cover = 0

                # Calculate moon phase and color
                phase = get_moon_phase(utcnow)
                phase_name = get_moon_phase_name(phase)
                moon_color = get_moon_color(phase, cloud_cover, config)

                logger.info(f"Moon: {phase_name} (phase={phase:.3f})")
                logger.info(f"Cloud cover: {cloud_cover:.0f}%")
                logger.info(f"Color: RGB{moon_color}, Brightness: {brightness_percent}%")

                # Set bulbs
                controller.set_synchronized(
                    moon_color,
                    brightness_percent,
                    transition_time=transition_time
                )

            # Sleep until next update
            time.sleep(update_interval)

        except KeyboardInterrupt:
            logger.info("Keyboard interrupt received")
            break
        except Exception as e:
            logger.error(f"Error in main loop: {e}", exc_info=True)
            time.sleep(update_interval)

    # Cleanup
    logger.info("Shutting down...")
    logger.info("Lunar Lights System Stopped")


if __name__ == "__main__":
    main()
