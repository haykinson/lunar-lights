# Lunar Lights - Project Summary

## Overview

Complete Python-based system for controlling Wyze smart bulbs based on moon phases, with automatic brightness scheduling, weather awareness, and holiday modes.

## File Structure

```
lunar-lights/
├── main.py                    # Main control loop and orchestration
├── moon_phase.py              # Moon phase calculations and color mapping
├── sun_times.py               # Sunrise/sunset/twilight calculations
├── weather.py                 # Weather API integration (Open-Meteo)
├── holidays.py                # Holiday detection and patterns
├── wyze_control.py            # Wyze bulb API integration
├── config.yaml                # User configuration file
├── requirements.txt           # Python dependencies
├── install.sh                 # Automated installation script
├── lunar-lights.service       # Systemd service definition
├── README.md                  # Complete documentation
├── QUICKSTART.md              # Quick setup guide
└── PROJECT_SUMMARY.md         # This file
```

## Core Modules

### 1. `moon_phase.py`
- **Purpose**: Calculate current moon phase and map to colors
- **Key Functions**:
  - `get_moon_phase()`: Returns phase (0.0-1.0)
  - `get_moon_illumination()`: Returns illumination percentage
  - `get_moon_color()`: Returns RGB color for current phase
  - `interpolate_color()`: Smooth color transitions
- **Color Scheme**: Based on human perception of brightness
  - Full moon: Cool blue-white (bright)
  - New moon: Warm amber/yellow (dim)

### 2. `sun_times.py`
- **Purpose**: Solar position calculations for brightness scheduling
- **Key Functions**:
  - `get_sun_times()`: Sunrise, sunset, civil twilight times
  - `get_brightness_schedule()`: Current brightness level (0.0-1.0)
- **Schedule**:
  - Off during day
  - Gradual brighten: sunset → evening civil twilight end
  - Full brightness: night
  - Gradual dim: morning civil twilight → end

### 3. `weather.py`
- **Purpose**: Fetch cloud cover data from Open-Meteo API
- **Key Functions**:
  - `get_cloud_cover()`: Current or future cloud percentage
  - `get_night_cloud_cover()`: Average for next 8 hours
- **Features**:
  - Free API, no key required
  - 1-hour caching to minimize requests
  - International support

### 4. `holidays.py`
- **Purpose**: Detect holidays and provide special colors
- **Key Functions**:
  - `get_holiday_color()`: Current holiday color (if any)
  - `is_holiday_active()`: Check if holiday mode is on
- **Supported Holidays** (priority order):
  1. Hanukkah (8 nights, variable dates): Blue
  2. Christmas (Dec 25 - Jan 5): Red/Green alternating
  3. July 4th (Jul 1-4): Red/Blue alternating
  4. Valentine's (Feb 14): Pink
  5. New Year's (Jan 1): White
  6. Halloween Week (Oct 25-31): Orange

### 5. `wyze_control.py`
- **Purpose**: Control Wyze bulbs via wyze-sdk library
- **Key Functions**:
  - `connect()`: Authenticate and discover bulbs
  - `set_color_and_brightness()`: Update bulb state
  - `set_synchronized()`: Same color for all bulbs
  - `set_alternating()`: Different colors per bulb
- **Features**:
  - State tracking to avoid redundant updates
  - Support for multiple bulbs
  - Smooth transitions

### 6. `main.py`
- **Purpose**: Main control loop orchestrating all modules
- **Flow**:
  1. Load configuration
  2. Connect to Wyze bulbs
  3. Every minute:
     - Calculate current brightness schedule
     - Check for holiday mode
     - If no holiday: get moon phase + weather
     - Update bulb colors and brightness
     - Sleep until next update
- **Features**:
  - Graceful shutdown handling
  - Comprehensive logging
  - Error recovery

## Configuration

### Required Settings
- Wyze account credentials
- Bulb names (from Wyze app)
- Location (lat/lon/timezone)

### Optional Settings
- Update interval (default: 60s)
- Transition duration (default: 2.5s)
- Moon phase colors (RGB values)
- Holiday patterns and colors
- Weather sensitivity
- Logging level and location

## Installation Methods

### 1. Automated (Recommended)
```bash
./install.sh
```
Handles everything: dependencies, venv, service setup, testing.

### 2. Manual
For custom setups or troubleshooting:
1. Install Python dependencies
2. Edit config.yaml
3. Test with `python3 main.py`
4. Install systemd service

## System Integration

### Auto-Start on Boot
Uses systemd service (`lunar-lights.service`):
- Starts after network is available
- Restarts automatically on failure
- Logs to journald and file

### Logging
- Location: `/var/log/lunar-lights.log`
- Rotation: 10MB max, 3 backups
- Also logged to systemd journal

## Dependencies

### Python Packages
- `wyze-sdk>=1.5.0`: Wyze API client
- `PyYAML>=6.0`: Configuration parsing
- `requests>=2.31.0`: HTTP for weather API
- `pytz>=2023.3`: Timezone handling

### System Requirements
- Python 3.7+
- Internet connection
- Linux with systemd (Raspberry Pi OS recommended)

## Technical Details

### Update Frequency
- Checks state every 60 seconds (configurable)
- Only sends commands when state changes
- Weather data cached for 1 hour

### Color Calculation
1. Get current moon phase (0.0-1.0)
2. Calculate illumination percentage
3. Map to color zone (5 zones)
4. Interpolate between adjacent zones
5. Adjust for cloud cover if > 50%

### Brightness Calculation
1. Get current time and location
2. Calculate sunrise/sunset/twilight times
3. Determine current period:
   - Day: 0% brightness (off)
   - Evening transition: 0-100%
   - Night: 100%
   - Morning transition: 100-0%

### Holiday Priority
First match wins. Checked in order:
1. Hanukkah (if dates computed and active)
2. Christmas → July 4th → Valentine's → New Year's → Halloween

## Testing

Each module can be tested independently:
```bash
python3 moon_phase.py      # Shows current moon phase and color
python3 sun_times.py       # Shows sun times for today
python3 weather.py         # Fetches current cloud cover
python3 holidays.py        # Tests holiday detection
python3 wyze_control.py    # Tests bulb connection
```

## Performance

- **Memory**: ~50-100MB Python process
- **CPU**: Minimal (1-2% on Raspberry Pi 3)
- **Network**:
  - Weather API: ~1KB/hour
  - Wyze API: ~10KB per update (only when state changes)
- **Startup time**: 5-10 seconds (Wyze authentication)

## Future Enhancement Ideas

Not implemented, but could be added:
- Web UI for real-time control
- MQTT integration for home automation
- More sophisticated weather effects (rain, snow, etc.)
- Lunar eclipse detection with special colors
- Astronomical events (meteor showers, etc.)
- Multiple location support
- Per-bulb independent moon tracking
- Sunrise/sunset color gradients

## Troubleshooting Resources

- **README.md**: Complete documentation
- **QUICKSTART.md**: Fast setup guide
- **Logs**: `sudo journalctl -u lunar-lights -f`
- **Test modules**: Run individual Python files
- **Config validation**: Check YAML syntax

## Notes for Developers

### Code Style
- PEP 8 compliant
- Type hints where helpful
- Comprehensive docstrings
- Modular design for easy testing

### Error Handling
- Try/except around API calls
- Fallback to default values
- Continue operation on non-critical errors
- Log all errors with context

### State Management
- Minimal state (mostly in wyze_control.py)
- Recalculate each cycle (idempotent)
- Cache only for performance (weather)

## License & Credits

- Created for personal use on Raspberry Pi
- Uses open-source libraries (see requirements.txt)
- Weather data from Open-Meteo (free API)
- Astronomical calculations based on standard algorithms

---

**Version**: 1.0
**Last Updated**: 2026-02-23
**Tested On**: Raspberry Pi 3B+, Raspberry Pi 4, Raspberry Pi OS Bullseye
