#!/bin/sh
#
# Copyright (c) 2026 Wind River Systems, Inc.
#
# SPDX-License-Identifier: Apache-2.0
#
# Set the number of combined channels (queues) on a network device.
#
# Usage: set_channels.sh <ifname> <channels>
#
# The requested count is capped at the device's 'Pre-set maximums' Combined
# value as reported by 'ethtool -l'. sysinv applies the same cap when it knows
# the maximum, but it does not right after an upgrade, so it is enforced here
# against the live device.
#
# If the device does not report a numeric, non-zero Combined maximum (for
# example 'n/a' on a NIC that only supports separate RX/TX channels), it does
# not support combined channels and is skipped rather than failing the
# manifest.

if [ $# -ne 2 ]; then
    echo "Usage: $0 <ifname> <channels>" >&2
    exit 1
fi

ifname="$1"
channels="$2"

max=$(/usr/sbin/ethtool -l "${ifname}" 2>/dev/null |
    /usr/bin/awk '/Pre-set maximums/ {f=1} f && /Combined:/ {print $2; exit}')

case "${max}" in
    ''|*[!0-9]*|0)
        echo "${ifname}: combined channels not supported (maximum '${max}'), skipping"
        exit 0
        ;;
esac

if [ "${channels}" -gt "${max}" ]; then
    echo "${ifname}: requested ${channels} channels exceeds maximum ${max}"
    channels="${max}"
fi

exec /usr/sbin/ethtool -L "${ifname}" combined "${channels}"
