#!/bin/sh
set -eu

interface=${1:-wlan0}
sudo nmcli radio wifi on
sudo nmcli --ask device wifi connect 'Galaxy A56' ifname "$interface"
