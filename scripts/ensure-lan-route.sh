#!/bin/bash
# NetworkManager dispatcher script to guarantee the local LAN subnet route
# stays present on wlan0 (prevents local IoT devices like Broadlink RM3 from
# becoming unreachable when noprefixroute drops the connected subnet route).
#
# Install on Raspberry Pi:
#   sudo cp scripts/ensure-lan-route.sh /etc/NetworkManager/dispatcher.d/99-ensure-lan-route
#   sudo chmod 755 /etc/NetworkManager/dispatcher.d/99-ensure-lan-route

IFACE="$1"
ACTION="$2"
if [ "$IFACE" = "wlan0" ] && { [ "$ACTION" = "up" ] || [ "$ACTION" = "dhcp4-change" ]; }; then
  IP=$(ip -4 -o addr show dev wlan0 | awk '{print $4}' | head -n1)
  if [ -n "$IP" ]; then
    HOST_IP="${IP%/*}"
    NET=$(python3 -c "import ipaddress; print(ipaddress.ip_interface('$IP').network)")
    ip route replace "$NET" dev wlan0 src "$HOST_IP" metric 600
  fi
fi
