#!/bin/bash

# IP configuration
INTERFACE="eth1"
EXPECTED_IP="192.168.56.41"

# Check if IP is set correctly
CURRENT_IP=$(ip addr show $INTERFACE 2>/dev/null | grep -oP 'inet \K[\d.]+')

if [ "$CURRENT_IP" != "$EXPECTED_IP" ]; then
    echo "$(date): IP on $INTERFACE is not set correctly. Current: $CURRENT_IP, Expected: $EXPECTED_IP"
    # Set the IP address
    ip addr add $EXPECTED_IP/24 dev $INTERFACE 2>/dev/null
    ip link set $INTERFACE up
    echo "$(date): IP address set to $EXPECTED_IP on $INTERFACE"
else
    # IP is already set correctly, do nothing
    :
fi
