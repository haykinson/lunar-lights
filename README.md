# 🌙 Lunar Lights

An intelligent lighting system that synchronizes your Wyze smart bulbs with the phases of the moon, automatically adjusting for weather conditions and featuring special holiday modes.

## Features

- **Moon Phase Synchronization**: Colors shift based on moon illumination
  - Full Moon: Cool blue-white (bright moonlight)
  - New Moon: Warm amber/yellow (dimmer perception)
  - Smooth gradients in between based on human color perception

- **Automatic Brightness Scheduling**
  - Full brightness during night
  - Gradual dimming from dawn until morning civil twilight ends
  - Off during daytime
  - Gradual brightening from sunset until evening civil twilight ends

- **Weather-Aware Color Adjustment**
  - Fetches real-time cloud cover data
  - Shifts colors warmer/yellower when clouds obscure the moon
  - Uses Open-Meteo API (free, no API key required)

- **Holiday Modes** (automatically detected with priority system)
  - **Hanukkah** (8 nights): Full blue
  - **Christmas** (Dec 25 - Jan 5): Red and green alternating daily
  - **July 4th** (July 1-4): Red and blue alternating daily
  - **Valentine's Day** (Feb 14): Hot pink
  - **New Year's Day** (Jan 1): Bright white
  - **Halloween Week** (Oct 25-31): Orange

- **Smart Updates**
  - Checks and adjusts every minute
  - Only sends commands when state actually changes
  - Smooth color transitions (configurable)

## Hardware Requirements

- **Raspberry Pi** (any model with network connectivity)
  - Raspberry Pi 3, 4, or Zero W/2W recommended
  - Must have WiFi or Ethernet connection

- **Wyze Color Bulbs** (2 bulbs for the examples, but supports any number)
  - Model BR30, A19, or A21
  - Connected to your Wyze account

## Software Requirements

- **Raspberry Pi OS** (Bullseye or newer)
- **Python 3.9+** (recommended) or Python 3.7 with UV
- Internet connection for weather data and Wyze API

**Note**: If you only have Python 3.7, see the **UV Installation** section below for an easy way to run with Python 3.9.

## Installation

### Quick Install (Python 3.9+)

1. **Download the project to your Raspberry Pi:**

   ```bash
   # If you have this as a zip file, extract it
   unzip lunar-lights.zip
   cd lunar-lights

   # Or clone from git if available
   # git clone <your-repo-url>
   # cd lunar-lights
   ```

2. **Edit the configuration file:**

   ```bash
   nano config.yaml
   ```

   Update the following required fields:
   - `wyze.email`: Your Wyze account email
   - `wyze.password`: Your Wyze account password
   - `wyze.bulb_names`: Names of your bulbs (as they appear in Wyze app)
   - `location.latitude`: Your latitude (default: Santa Monica, CA)
   - `location.longitude`: Your longitude
   - `location.timezone`: Your timezone (e.g., "America/Los_Angeles")

3. **Run the installation script:**

   ```bash
   chmod +x install.sh
   ./install.sh
   ```

   The script will:
   - Install required system packages
   - Create a Python virtual environment
   - Install Python dependencies
   - Test connection to your Wyze bulbs
   - Install and enable the systemd service for auto-start

4. **Start the service:**

   ```bash
   sudo systemctl start lunar-lights
   ```

### UV Installation (for Python 3.7 systems)

If your Raspberry Pi only has Python 3.7, you can use UV to run with Python 3.9:

1. **Use the UV installer:**

   ```bash
   chmod +x install-uv.sh
   ./install-uv.sh
   ```

   This will:
   - Install UV automatically (if needed)
   - Install dependencies using UV with Python 3.9
   - Set up the service to run with UV
   - No need to manually install Python 3.9!

2. **See README-UV.md** for detailed UV documentation

### Manual Installation

If you prefer to install manually:

1. **Install system dependencies:**
   ```bash
   sudo apt-get update
   sudo apt-get install python3 python3-pip python3-venv
   ```

2. **Create virtual environment:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install Python packages:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Edit configuration:**
   ```bash
   nano config.yaml
   ```

5. **Test the system:**
   ```bash
   python3 main.py
   ```

6. **Install systemd service:**
   ```bash
   sudo cp lunar-lights.service /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable lunar-lights
   sudo systemctl start lunar-lights
   ```

## Configuration

### Location Settings

Update these in `config.yaml` to match your location:

```yaml
location:
  latitude: 34.0195      # Your latitude
  longitude: -118.4912   # Your longitude
  timezone: "America/Los_Angeles"
```

To find your coordinates:
- Use Google Maps: Right-click your location → Click the coordinates
- Use a GPS app on your phone
- Search "<your city> coordinates" online

### Wyze Settings

```yaml
wyze:
  email: "your_wyze_email@example.com"
  password: "your_wyze_password"
  bulb_names:
    - "Front Door Left"
    - "Front Door Right"
```

**Note**: The bulb names must exactly match the names in your Wyze app.

If you want to control ALL Wyze bulbs on your account, set `bulb_names: null`.

### Customizing Colors

You can adjust the moon phase colors in `config.yaml`:

```yaml
moon_colors:
  full_moon:      # Cool blue-white
    kelvin: 6500
    rgb: [200, 220, 255]
  new_moon:       # Warm amber
    kelvin: 2700
    rgb: [255, 180, 100]
  # ... etc
```

### Holiday Mode

Enable/disable holiday mode:

```yaml
holidays:
  enabled: true  # Set to false to disable holiday modes
```

### Update Frequency

Control how often the system checks and updates:

```yaml
update_interval: 60  # seconds (60 = check every minute)
```

## Usage

### Managing the Service

```bash
# Start the service
sudo systemctl start lunar-lights

# Stop the service
sudo systemctl stop lunar-lights

# Restart the service
sudo systemctl restart lunar-lights

# Check status
sudo systemctl status lunar-lights

# Enable auto-start on boot (done by install script)
sudo systemctl enable lunar-lights

# Disable auto-start on boot
sudo systemctl disable lunar-lights
```

### Viewing Logs

```bash
# View recent logs
sudo journalctl -u lunar-lights

# Follow logs in real-time
sudo journalctl -u lunar-lights -f

# View logs from today
sudo journalctl -u lunar-lights --since today

# View last 100 lines
sudo journalctl -u lunar-lights -n 100
```

Or check the log file directly:

```bash
tail -f /var/log/lunar-lights.log
```

### Testing Individual Modules

Each module can be tested independently:

```bash
cd ~/lunar-lights
source venv/bin/activate

# Test moon phase calculations
python3 moon_phase.py

# Test sun/twilight times
python3 sun_times.py

# Test weather API
python3 weather.py

# Test holiday detection
python3 holidays.py

# Test Wyze connection (will change your bulb colors!)
python3 wyze_control.py
```

## Troubleshooting

### Cannot connect to Wyze API

**Problem**: Error message "Failed to connect to Wyze API"

**Solutions**:
1. Double-check your email and password in `config.yaml`
2. Make sure you can log into the Wyze app with these credentials
3. Check if Wyze is having service issues: https://status.wyze.com/
4. Make sure your Raspberry Pi has internet access

### Bulbs not found

**Problem**: "None of the specified bulbs found"

**Solutions**:
1. Verify bulb names exactly match what's in the Wyze app (case-sensitive!)
2. Make sure bulbs are online in the Wyze app
3. Try setting `bulb_names: null` to control all bulbs
4. Check if bulbs are shared from another account (may need that account's credentials)

### Service won't start

**Problem**: `systemctl status lunar-lights` shows "failed"

**Solutions**:
1. Check logs: `sudo journalctl -u lunar-lights -n 50`
2. Try running manually: `cd ~/lunar-lights && source venv/bin/activate && python3 main.py`
3. Check file permissions: `ls -la ~/lunar-lights`
4. Verify config file exists: `cat ~/lunar-lights/config.yaml`

### Colors seem wrong

**Problem**: Colors don't match moon phase expectations

**Solutions**:
1. Check if holiday mode is active (check logs)
2. Verify your location coordinates in config.yaml
3. Check current moon phase: https://www.moongiant.com/phase/today/
4. Test moon phase calculation: `python3 moon_phase.py`

### Lights don't turn on at sunset

**Problem**: Lights stay off when they should be on

**Solutions**:
1. Verify location and timezone in config.yaml
2. Check sun times calculation: `python3 sun_times.py`
3. Check if bulbs are manually turned off in Wyze app
4. View logs to see what brightness the system is setting

### Permission denied on log file

**Problem**: "Cannot write to /var/log/lunar-lights.log"

**Solutions**:
```bash
sudo touch /var/log/lunar-lights.log
sudo chown $USER:$USER /var/log/lunar-lights.log
```

Or edit config.yaml to use a different log location:
```yaml
logging:
  file: "/home/pi/lunar-lights/logs/lunar-lights.log"
```

## How It Works

### Moon Phase Color Mapping

The system uses human perception of color brightness to create intuitive lighting:

- **Full Moon** (bright): Cool blue-white (6500K) - mimics bright moonlight
- **Gibbous**: Light blue-white (5500K)
- **Quarter**: Neutral white (4500K)
- **Crescent**: Warm white/soft yellow (3500K)
- **New Moon** (dim): Deep warm amber (2700K) - perceived as dimmest

Colors are interpolated smoothly based on actual moon illumination percentage.

### Brightness Schedule

The system calculates sunrise, sunset, and civil twilight times for your location:

- **Evening**: Gradually brighten from sunset → evening civil twilight end
- **Night**: Full brightness
- **Morning**: Gradually dim from morning civil twilight start → end
- **Day**: Lights off

### Weather Integration

Every hour, the system fetches cloud cover data from Open-Meteo:

- If cloud cover > 50%, colors shift warmer (more yellow/amber)
- Heavier clouds = stronger shift
- Mimics how the moon appears less visible through clouds

### Holiday Priority

When multiple holidays overlap, the first match wins:

1. Hanukkah (if active)
2. Christmas
3. July 4th week
4. Valentine's Day
5. New Year's Day
6. Halloween Week

## Advanced Configuration

### Running on a Different Device

While designed for Raspberry Pi, this will work on any Linux system with Python 3.7+:

1. Follow manual installation steps
2. Adjust paths in `lunar-lights.service`
3. Use systemd or your preferred service manager

### Multiple Light Groups

To run multiple instances with different bulb groups:

1. Create separate directories (e.g., `lunar-lights-front`, `lunar-lights-back`)
2. Copy all files to each directory
3. Edit each `config.yaml` with different bulb names
4. Create separate service files with unique names
5. Install and enable each service

### Custom Holiday Dates

Edit `config.yaml` to add or modify holidays:

```yaml
holidays:
  patterns:
    my_custom_holiday:
      start: "03-17"  # St. Patrick's Day
      end: "03-17"
      color: [0, 255, 0]  # Green
      mode: "solid"
```

### Adjusting Cloud Sensitivity

```yaml
weather:
  cloud_effect_multiplier: 0.7  # 0.0 = no effect, 1.0 = maximum effect
  cloud_threshold: 50           # Cloud % before adjustment starts
```

## Uninstallation

```bash
# Stop and disable the service
sudo systemctl stop lunar-lights
sudo systemctl disable lunar-lights
sudo rm /etc/systemd/system/lunar-lights.service
sudo systemctl daemon-reload

# Remove installation directory
rm -rf ~/lunar-lights

# Remove log file
sudo rm /var/log/lunar-lights.log
```

## Credits

- **Moon phase calculations**: Based on astronomical algorithms
- **Weather data**: [Open-Meteo](https://open-meteo.com/) (free weather API)
- **Wyze integration**: [wyze-sdk](https://github.com/shauntarves/wyze-sdk) Python library
- **Solar calculations**: Based on NOAA algorithms

## License

This project is provided as-is for personal use. Feel free to modify and adapt to your needs.

## Support

For issues or questions:
1. Check the troubleshooting section above
2. Review logs: `sudo journalctl -u lunar-lights -f`
3. Test individual components as described in "Testing Individual Modules"

Enjoy your lunar-synchronized lighting! 🌙✨
