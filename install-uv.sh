#!/bin/bash
# Installation script for Lunar Lights on Raspberry Pi using UV
# For systems with Python 3.7 that need Python 3.9

set -e  # Exit on error

echo "=================================="
echo "Lunar Lights Installation Script"
echo "Using UV for Python 3.9"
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

echo "Step 1: Installing UV..."
if ! command -v uv &> /dev/null; then
    echo "UV not found, installing..."
    curl -LsSf https://astral.sh/uv/install.sh | sh

    # Add UV to PATH for this session
    export PATH="$HOME/.local/bin:$PATH"

    # Check if UV is now available
    if ! command -v uv &> /dev/null; then
        echo "Error: UV installation failed"
        echo "Please install UV manually: curl -LsSf https://astral.sh/uv/install.sh | sh"
        exit 1
    fi
else
    echo "UV already installed"
fi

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
echo "Step 3: Installing Python dependencies with UV..."
# UV will automatically use Python 3.9+
uv venv --python 3.9
source .venv/bin/activate
uv pip install -r requirements.txt --python 3.9

echo ""
echo "Step 4: Creating log directory..."
sudo mkdir -p /var/log
sudo touch /var/log/lunar-lights.log
sudo chown $USER:$USER /var/log/lunar-lights.log

echo ""
echo "Step 5: Configuring..."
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
echo "Step 6: Testing connection to Wyze..."
uv run --python 3.9 python3 << EOF
import sys
sys.path.insert(0, '$INSTALL_DIR')
import yaml
import traceback
from wyze_control import WyzeBulbController

with open('$INSTALL_DIR/config.yaml', 'r') as f:
    config = yaml.safe_load(f)

wyze = config['wyze']
controller = WyzeBulbController(wyze['email'], wyze['password'], wyze.get('key_id'), wyze.get('api_key'), wyze.get('bulb_names'))

if controller.connect():
    print(f"✓ Successfully connected to {controller.get_bulb_count()} bulb(s)")
    sys.exit(0)
else:
    print("✗ Failed to connect to Wyze API")
    print("Please check your credentials in config.yaml")
    print(traceback.format_exc())
    sys.exit(1)
EOF

if [ $? -ne 0 ]; then
    echo ""
    echo "Error: Could not connect to Wyze API"
    echo "Please check your credentials in $INSTALL_DIR/config.yaml"
    exit 1
fi

echo ""
echo "Step 7: Installing systemd service..."
# Update service file with correct paths and UV
cat > "$INSTALL_DIR/lunar-lights.service" << EOF
[Unit]
Description=Lunar Lights - Moon Phase Smart Light Controller
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$INSTALL_DIR
ExecStart=$HOME/.local/bin/uv run --python 3.9 python3 $INSTALL_DIR/main.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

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
echo "UV will automatically use Python 3.9+ for execution."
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
