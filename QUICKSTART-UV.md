# 🚀 Quick Start Guide (UV / Python 3.7)

Get your Lunar Lights system running in 5 minutes on Raspberry Pi with Python 3.7!

## What is UV?

UV is a fast Python tool that lets you run Python 3.9 code even if your system only has Python 3.7. No manual Python installation needed!

## Prerequisites

- Raspberry Pi with Python 3.7 (default on older Raspberry Pi OS)
- Two Wyze color bulbs connected to your WiFi
- Wyze account credentials
- SSH access to your Raspberry Pi

## Installation Steps

### 1. Transfer Files to Raspberry Pi

```bash
# On your computer, copy the lunar-lights folder to your Pi
scp -r lunar-lights/ pi@raspberrypi.local:~/

# Or if you have the files on the Pi already
cd ~/lunar-lights
```

### 2. Edit Configuration

```bash
nano config.yaml
```

**Required changes:**

```yaml
wyze:
  email: "your_email@wyze.com"        # ← Your Wyze account email
  password: "your_password"            # ← Your Wyze account password
  bulb_names:
    - "Front Door Left"                # ← Exact name from Wyze app
    - "Front Door Right"               # ← Exact name from Wyze app
```

**Optional changes:**

```yaml
location:
  latitude: 34.0195                    # ← Your latitude
  longitude: -118.4912                 # ← Your longitude
  timezone: "America/Los_Angeles"      # ← Your timezone
```

Save and exit: `Ctrl+X`, then `Y`, then `Enter`

### 3. Run UV Installation

```bash
chmod +x install-uv.sh
./install-uv.sh
```

The script will:
- Install UV automatically (downloads Python tools)
- Install Python 3.9 in UV's environment (automatic!)
- Install all dependencies
- Test connection to your bulbs
- Set up auto-start on boot
- Offer to start the service

Choose `Y` when asked to start the service.

**Note**: First run might take 1-2 minutes while UV downloads Python 3.9.

### 4. Verify It's Working

```bash
# Check service status
sudo systemctl status lunar-lights

# Watch the logs
sudo journalctl -u lunar-lights -f
```

You should see:
- ✓ Connection to Wyze bulbs
- ✓ Moon phase detection
- ✓ Brightness schedule calculation
- ✓ Color updates

Press `Ctrl+C` to stop watching logs.

## Testing Before Installing

Want to test first?

```bash
cd ~/lunar-lights

# Install UV
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.cargo/bin:$PATH"

# Install dependencies
uv pip install -r requirements.txt --system

# Run manually
./run-uv.sh
```

Press `Ctrl+C` to stop, then run `./install-uv.sh` to install properly.

## That's It! 🎉

Your lights will now:
- Change color with the moon phase
- Automatically adjust brightness based on time of day
- Account for cloud cover
- Display special colors on holidays

## Common Commands

```bash
# Restart the service
sudo systemctl restart lunar-lights

# Stop the service
sudo systemctl stop lunar-lights

# View logs
sudo journalctl -u lunar-lights -f

# Edit config
nano ~/lunar-lights/config.yaml
# Then restart: sudo systemctl restart lunar-lights

# Test manually with UV
cd ~/lunar-lights
./run-uv.sh
```

## Troubleshooting

**"UV not found" after installation**
```bash
export PATH="$HOME/.cargo/bin:$PATH"
echo 'export PATH="$HOME/.cargo/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc
```

**"Failed to connect to Wyze API"**
- Check your email/password in `config.yaml`
- Make sure you can log into the Wyze app

**"None of the specified bulbs found"**
- Check bulb names match exactly (case-sensitive!)
- Open Wyze app and verify bulb names

**Python 3.9 downloading on first run**
- This is normal! UV downloads Python 3.9 automatically
- Takes 1-2 minutes on first run only

## What's Different from Regular Install?

**UV install**:
- Uses `install-uv.sh` instead of `install.sh`
- Automatically gets Python 3.9 (no manual install)
- Runs with: `uv run --python 3.9 python3 main.py`
- Faster dependency installation

**Regular install**:
- Uses `install.sh`
- Requires Python 3.9+ already installed
- Creates a Python venv
- Runs with: `python3 main.py`

Both work exactly the same once installed!

For more details, see **README-UV.md**!
