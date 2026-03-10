# Raspberry Pi headless boot without `eth0`

This repo does not own the Pi's OS networking configuration, so the fix belongs
on the Raspberry Pi host.

## What this addresses

If the Pi only becomes reachable when an Ethernet cable is present at boot, the
usual cause is that boot is waiting for `eth0` to become "online" before it
continues or before your service starts.

There are two common places this happens:

1. Raspberry Pi OS is configured to wait for a network connection during boot.
2. A systemd service is ordered after `network-online.target` instead of the
   less strict `network.target`.

## Check first

You can run the helper in non-destructive mode first:

```bash
sudo ./fix-boot-without-eth0.sh --check
```

It reports:

1. Whether Raspberry Pi OS is waiting for a network connection during boot.
2. Whether `systemd-networkd-wait-online` already ignores `eth0`.
3. Whether `NetworkManager-wait-online.service` may still delay boot.
4. Whether `dhcpcd.service` is using `-w`, which keeps it in the foreground until
   an address is assigned.
5. Whether the selected service still depends on `network-online.target`.

To inspect a different service:

```bash
sudo ./fix-boot-without-eth0.sh --check --service my-app.service
```

## Apply the host fix

Copy this directory to the Pi and run:

```bash
sudo ./fix-boot-without-eth0.sh --apply
sudo reboot
```

The script does two things:

1. Disables Raspberry Pi OS "wait for network at boot" with:
   `raspi-config nonint do_boot_wait 0`
2. If `systemd-networkd-wait-online` is installed, it adds a drop-in so `eth0`
   is ignored and boot can continue when any other interface comes up.
3. If `NetworkManager-wait-online.service` is enabled, it adds a shorter timeout.
4. If `dhcpcd.service` is using `-w`, it adds a drop-in to swap that for `-b`
   so boot is not blocked waiting for an address.

Raspberry Pi's documentation for `raspi-config` describes `do_boot_wait 0` as
"boot without waiting for network connection".

## Check the application service

If the Pi boots but `glow` still does not start until Ethernet is plugged in,
inspect the service unit:

```bash
systemctl cat glow.service
```

If you see `network-online.target`, change the unit to use `network.target`
instead:

```ini
[Unit]
Wants=network.target
After=network.target
```

Avoid these stricter dependencies unless the service truly cannot start before
the network stack has finished negotiating:

```ini
Wants=network-online.target
After=network-online.target
```

For a persistent override:

```bash
sudo systemctl edit glow.service
```

Then add:

```ini
[Unit]
Wants=
After=
Wants=network.target
After=network.target
```

Reload and restart:

```bash
sudo systemctl daemon-reload
sudo systemctl restart glow.service
```

## Verify after reboot

After rebooting without an Ethernet cable attached:

```bash
systemd-analyze blame | grep -E 'wait-online|NetworkManager|networkd'
systemctl --failed
networkctl status || true
ip addr show wlan0
journalctl -b -u systemd-networkd-wait-online --no-pager
journalctl -b -u glow.service --no-pager
```

Expected result:

- the Pi finishes booting without waiting for `eth0`
- `wlan0` gets an address
- `glow.service` starts without needing Ethernet

## Notes

- If your system uses NetworkManager instead of `systemd-networkd`, the
  `raspi-config` change is still relevant, but you should also inspect whether
  anything depends on `NetworkManager-wait-online.service`.
- If you share the output of `systemctl cat glow.service` and
  `systemd-analyze blame | grep wait-online`, the service dependency can be
  tightened further.
