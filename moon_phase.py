"""
Moon phase calculation and color mapping module.
Calculates current moon phase and maps it to appropriate colors
based on human perception of brightness.
"""

import math
from datetime import datetime, timezone
from typing import Tuple


def get_moon_phase(dt: datetime = None) -> float:
    """
    Calculate the moon phase for a given datetime.

    Args:
        dt: datetime object (UTC). If None, uses current UTC time.

    Returns:
        float: Moon phase from 0.0 (new moon) to 1.0 (full moon) and back to 0.0
               0.0 = New Moon
               0.25 = First Quarter
               0.5 = Full Moon
               0.75 = Last Quarter
               1.0 = New Moon (cycle complete)
    """
    if dt is None:
        dt = datetime.now(timezone.utc)

    # Known new moon reference: January 6, 2000, 18:14 UTC
    reference_new_moon = datetime(2000, 1, 6, 18, 14, tzinfo=timezone.utc)

    # Synodic month (new moon to new moon) is approximately 29.53059 days
    synodic_month = 29.53059

    # Calculate days since reference new moon
    days_since_reference = (dt - reference_new_moon).total_seconds() / 86400.0

    # Calculate current phase (0.0 to 1.0)
    phase = (days_since_reference % synodic_month) / synodic_month

    return phase


def get_moon_illumination(phase: float) -> float:
    """
    Calculate the illuminated fraction of the moon.

    Args:
        phase: Moon phase from 0.0 to 1.0

    Returns:
        float: Illumination from 0.0 (new moon) to 1.0 (full moon)
    """
    # Convert phase to illumination
    # Phase 0.0-0.5: waxing (illumination increases)
    # Phase 0.5-1.0: waning (illumination decreases)
    if phase <= 0.5:
        illumination = phase * 2.0  # 0.0 -> 1.0
    else:
        illumination = 2.0 - (phase * 2.0)  # 1.0 -> 0.0

    return illumination


def get_moon_phase_name(phase: float) -> str:
    """
    Get the traditional name for the moon phase.

    Args:
        phase: Moon phase from 0.0 to 1.0

    Returns:
        str: Name of the moon phase
    """
    if phase < 0.033 or phase > 0.967:
        return "New Moon"
    elif 0.033 <= phase < 0.217:
        return "Waxing Crescent"
    elif 0.217 <= phase < 0.283:
        return "First Quarter"
    elif 0.283 <= phase < 0.467:
        return "Waxing Gibbous"
    elif 0.467 <= phase < 0.533:
        return "Full Moon"
    elif 0.533 <= phase < 0.717:
        return "Waning Gibbous"
    elif 0.717 <= phase < 0.783:
        return "Last Quarter"
    else:  # 0.783 <= phase <= 0.967
        return "Waning Crescent"


def interpolate_color(color1: Tuple[int, int, int],
                     color2: Tuple[int, int, int],
                     factor: float) -> Tuple[int, int, int]:
    """
    Linearly interpolate between two RGB colors.

    Args:
        color1: RGB tuple (0-255) for first color
        color2: RGB tuple (0-255) for second color
        factor: Interpolation factor from 0.0 (color1) to 1.0 (color2)

    Returns:
        Tuple of interpolated RGB values (0-255)
    """
    r = int(color1[0] + (color2[0] - color1[0]) * factor)
    g = int(color1[1] + (color2[1] - color1[1]) * factor)
    b = int(color1[2] + (color2[2] - color1[2]) * factor)

    return (r, g, b)


def get_moon_color(phase: float, cloud_cover: float = 0.0,
                   config: dict = None) -> Tuple[int, int, int]:
    """
    Get the RGB color for the current moon phase, adjusted for cloud cover.

    The color mapping is designed based on human perception:
    - Full moon: Cool blue-white (bright, like moonlight)
    - New moon: Warm amber/yellow (dim perception)

    Args:
        phase: Moon phase from 0.0 to 1.0
        cloud_cover: Cloud cover percentage (0-100)
        config: Configuration dict with moon_colors and weather settings

    Returns:
        Tuple of RGB values (0-255)
    """
    if config is None:
        # Default colors if no config provided
        colors = {
            'full_moon': [200, 220, 255],
            'gibbous': [220, 230, 255],
            'quarter': [255, 240, 230],
            'crescent': [255, 220, 180],
            'new_moon': [255, 180, 100]
        }
        cloud_threshold = 50
        cloud_effect = 0.7
    else:
        colors = {
            'full_moon': config['moon_colors']['full_moon']['rgb'],
            'gibbous': config['moon_colors']['gibbous']['rgb'],
            'quarter': config['moon_colors']['quarter']['rgb'],
            'crescent': config['moon_colors']['crescent']['rgb'],
            'new_moon': config['moon_colors']['new_moon']['rgb']
        }
        cloud_threshold = config['weather']['cloud_threshold']
        cloud_effect = config['weather']['cloud_effect_multiplier']

    # Get illumination (0.0 = new, 1.0 = full)
    illumination = get_moon_illumination(phase)

    # Map illumination to color zones
    # We use 5 color zones for smooth transitions
    if illumination >= 0.875:  # 87.5-100%: Full moon
        # Interpolate between gibbous and full_moon
        factor = (illumination - 0.875) / 0.125
        base_color = interpolate_color(
            tuple(colors['gibbous']),
            tuple(colors['full_moon']),
            factor
        )
    elif illumination >= 0.625:  # 62.5-87.5%: Gibbous
        factor = (illumination - 0.625) / 0.25
        base_color = interpolate_color(
            tuple(colors['quarter']),
            tuple(colors['gibbous']),
            factor
        )
    elif illumination >= 0.375:  # 37.5-62.5%: Quarter
        factor = (illumination - 0.375) / 0.25
        base_color = interpolate_color(
            tuple(colors['crescent']),
            tuple(colors['quarter']),
            factor
        )
    elif illumination >= 0.125:  # 12.5-37.5%: Crescent
        factor = (illumination - 0.125) / 0.25
        base_color = interpolate_color(
            tuple(colors['new_moon']),
            tuple(colors['crescent']),
            factor
        )
    else:  # 0-12.5%: New moon
        factor = illumination / 0.125
        base_color = interpolate_color(
            tuple(colors['new_moon']),
            tuple(colors['new_moon']),
            0  # Stay at new moon color
        )

    # Apply cloud cover adjustment
    # If clouds are thick, shift toward warmer (yellow) tones
    # because the moon is less visible
    if cloud_cover > cloud_threshold:
        cloud_factor = ((cloud_cover - cloud_threshold) /
                       (100 - cloud_threshold)) * cloud_effect

        # Shift toward new_moon color (warm/yellow)
        adjusted_color = interpolate_color(
            base_color,
            tuple(colors['new_moon']),
            cloud_factor
        )
        return adjusted_color

    return base_color


if __name__ == "__main__":
    # Test the moon phase calculations
    now = datetime.now(timezone.utc)
    phase = get_moon_phase(now)
    illumination = get_moon_illumination(phase)
    phase_name = get_moon_phase_name(phase)
    color = get_moon_color(phase)

    print(f"Current Moon Phase: {phase:.3f}")
    print(f"Illumination: {illumination * 100:.1f}%")
    print(f"Phase Name: {phase_name}")
    print(f"Color (RGB): {color}")
    print(f"Color (Hex): #{color[0]:02x}{color[1]:02x}{color[2]:02x}")
