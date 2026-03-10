# Ansible host prep for Raspberry Pi Glow deployments

Glow's production strip settings use SPI on `/dev/spidev0.0` as configured in
`lib/glow/settings.toml`.

If the target host has not enabled SPI, `rpi_ws281x` fails with errors like:

- `Cannot open /dev/spidev0.0`
- `spi_bcm2835 module not loaded?`
- `ws2811_init failed with code -13`

## What to automate

The playbook in `deploy/ansible/glow_rpi_spi.yml` does the host preparation that
a fresh Raspberry Pi image is missing:

1. Enables `dtparam=spi=on` in the Raspberry Pi boot config.
2. Ensures `spi_bcm2835` and `spidev` load at boot.
3. Adds the Glow runtime user to the `spi` and `gpio` groups.
4. Reboots if needed so `/dev/spidev0.0` becomes available.

## Example usage

```bash
ansible-playbook -i inventory.ini deploy/ansible/glow_rpi_spi.yml -e glow_user=pi
```

## Manual verification on the Pi

```bash
grep -n '^dtparam=spi=' /boot/firmware/config.txt /boot/config.txt 2>/dev/null
ls -l /dev/spidev*
id pi
sudo modprobe spi_bcm2835 spidev
```

Expected result:

- `dtparam=spi=on` is present
- `/dev/spidev0.0` exists
- the Glow user belongs to the `spi` group
