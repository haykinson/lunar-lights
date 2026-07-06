# 🚀 Quick Start Guide

Get your Lunar Lights system running in 5 minutes!

## Prerequisites

- Raspberry Pi with Raspberry Pi OS installed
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

### 3. Run Installation

```bash
chmod +x install.sh
./install.sh
```

The script will:
- Install dependencies
- Test connection to your bulbs
- Set up auto-start on boot
- Offer to start the service

Choose `Y` when asked to start the service.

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
```

## Troubleshooting

**"Failed to connect to Wyze API"**
- Check your email/password in `config.yaml`
- Make sure you can log into the Wyze app

**"None of the specified bulbs found"**
- Check bulb names match exactly (case-sensitive!)
- Open Wyze app and verify bulb names

**Lights don't change**
- Check logs: `sudo journalctl -u lunar-lights -n 50`
- Make sure bulbs are online in Wyze app

For more help, see the full README.md!
