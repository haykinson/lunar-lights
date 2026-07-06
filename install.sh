#!/bin/bash
# Installation script for Lunar Lights on Raspberry Pi

set -e  # Exit on error

echo "=================================="
echo "Lunar Lights Installation Script"
echo "=================================="
echo ""

# Check if running on Raspberry Pi
if [ ! -f /proc/device-tree/model ] || ! grep -q "Raspberry Pi" /proc/device-tree/model; then
    echo "Warning: This doesn't appear to be a Raspberry Pi"
    read -p "Continue anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Check if Python 3 is installed
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is not installed"
    echo "Please install it with: sudo apt-get install python3 python3-pip"
    exit 1
fi

echo "Step 1: Installing system dependencies..."
sudo apt-get update
sudo apt-get install -y python3-pip python3-venv

echo ""
echo "Step 2: Creating installation directory..."
INSTALL_DIR="$HOME/lunar-lights"

if [ -d "$INSTALL_DIR" ]; then
    echo "Directory $INSTALL_DIR already exists"
    read -p "Remove and reinstall? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        rm -rf "$INSTALL_DIR"
    else
        echo "Installation cancelled"
        exit 1
    fi
fi

mkdir -p "$INSTALL_DIR"
cp -r . "$INSTALL_DIR/"

cd "$INSTALL_DIR"

echo ""
echo "Step 3: Creating Python virtual environment..."
python3 -m venv venv

echo ""
echo "Step 4: Installing Python dependencies..."
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

echo ""
echo "Step 5: Creating log directory..."
sudo mkdir -p /var/log
sudo touch /var/log/lunar-lights.log
sudo chown $USER:$USER /var/log/lunar-lights.log

echo ""
echo "Step 6: Configuring..."
if [ ! -f "$INSTALL_DIR/config.yaml" ]; then
    echo "Error: config.yaml not found!"
    echo "Please copy config.yaml to $INSTALL_DIR and edit it with your settings"
    exit 1
fi

echo "Please edit $INSTALL_DIR/config.yaml with your:"
echo "  - Wyze account credentials"
echo "  - Location (latitude/longitude)"
echo "  - Bulb names"
echo ""
read -p "Press Enter after you've edited config.yaml..."

echo ""
echo "Step 7: Testing connection to Wyze..."
python3 << EOF
import sys
sys.path.insert(0, '$INSTALL_DIR')
import yaml
from wyze_control import WyzeBulbController

with open('$INSTALL_DIR/config.yaml', 'r') as f:
    config = yaml.safe_load(f)

wyze = config['wyze']
controller = WyzeBulbController(wyze['email'], wyze['password'], wyze.get('bulb_names'))

if controller.connect():
    print(f"✓ Successfully connected to {controller.get_bulb_count()} bulb(s)")
    sys.exit(0)
else:
    print("✗ Failed to connect to Wyze API")
    print("Please check your credentials in config.yaml")
    sys.exit(1)
EOF

if [ $? -ne 0 ]; then
    echo ""
    echo "Error: Could not connect to Wyze API"
    echo "Please check your credentials in $INSTALL_DIR/config.yaml"
    exit 1
fi

echo ""
echo "Step 8: Installing systemd service..."
# Update service file with correct paths
sed -i "s|/home/pi/lunar-lights|$INSTALL_DIR|g" "$INSTALL_DIR/lunar-lights.service"
sed -i "s|User=pi|User=$USER|g" "$INSTALL_DIR/lunar-lights.service"
sed -i "s|/usr/bin/python3|$INSTALL_DIR/venv/bin/python3|g" "$INSTALL_DIR/lunar-lights.service"

sudo cp "$INSTALL_DIR/lunar-lights.service" /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable lunar-lights.service

echo ""
echo "=================================="
echo "Installation Complete!"
echo "=================================="
echo ""
echo "The Lunar Lights system has been installed to: $INSTALL_DIR"
echo ""
echo "Useful commands:"
echo "  Start the service:   sudo systemctl start lunar-lights"
echo "  Stop the service:    sudo systemctl stop lunar-lights"
echo "  Check status:        sudo systemctl status lunar-lights"
echo "  View logs:           sudo journalctl -u lunar-lights -f"
echo "  Edit config:         nano $INSTALL_DIR/config.yaml"
echo ""
read -p "Start the service now? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    sudo systemctl start lunar-lights
    echo ""
    echo "Service started! Check status with: sudo systemctl status lunar-lights"
fi

echo ""
echo "Done! Your lights will now automatically adjust based on the moon phase."
