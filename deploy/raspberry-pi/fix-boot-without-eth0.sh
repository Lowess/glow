#!/usr/bin/env bash
set -euo pipefail

mode="apply"
service_name="glow.service"
wait_online_bin="$(command -v systemd-networkd-wait-online || true)"
nm_wait_online_bin="$(command -v nm-online || true)"
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
override_dir="/etc/systemd/system/systemd-networkd-wait-online.service.d"
override_file="${override_dir}/override.conf"
nm_override_dir="/etc/systemd/system/NetworkManager-wait-online.service.d"
nm_override_file="${nm_override_dir}/override.conf"
dhcpcd_override_dir="/etc/systemd/system/dhcpcd.service.d"
dhcpcd_override_file="${dhcpcd_override_dir}/override.conf"

usage() {
  cat <<EOF
Usage: $0 [--check] [--apply] [--service NAME]

  --check         Report what would be changed without modifying the host
  --apply         Apply the fixes (default)
  --service NAME  Inspect a service for network-online.target dependencies
EOF
}

require_root() {
  if [[ "${EUID}" -ne 0 ]]; then
    echo "Run this script as root: sudo $0" >&2
    exit 1
  fi
}

service_exists() {
  systemctl cat "$1" >/dev/null 2>&1
}

service_uses_network_online() {
  systemctl cat "$1" 2>/dev/null | grep -Eq '^[[:space:]]*(Wants|After)=.*network-online\.target'
}

desired_override() {
  cat <<EOF
[Service]
ExecStart=
ExecStart=${wait_online_bin} --any --ignore=eth0 --timeout=20
EOF
}

desired_nm_override() {
  cat <<EOF
[Service]
ExecStart=
ExecStart=${nm_wait_online_bin} -s -q --timeout=20
EOF
}

dhcpcd_execstart_line() {
  systemctl cat dhcpcd.service 2>/dev/null | awk '
    /^\[Service\]$/ { in_service=1; next }
    /^\[/ { in_service=0 }
    in_service && /^ExecStart=/ { print; exit }
  '
}

desired_dhcpcd_override() {
  local execstart
  execstart="$(dhcpcd_execstart_line)"

  if [[ -z "${execstart}" ]]; then
    return 1
  fi

  execstart="${execstart#ExecStart=}"
  execstart="${execstart/ -w / -b }"
  execstart="${execstart/ -w/ -b}"

  cat <<EOF
[Service]
ExecStart=
ExecStart=${execstart}
EOF
}

boot_wait_state() {
  if ! command -v raspi-config >/dev/null 2>&1; then
    echo "unsupported"
    return 0
  fi

  if raspi-config nonint get_boot_wait >/dev/null 2>&1; then
    raspi-config nonint get_boot_wait
    return 0
  fi

  echo "unknown"
}

report_boot_wait() {
  local state
  state="$(boot_wait_state)"

  case "${state}" in
    0)
      echo "boot_wait: OK - Raspberry Pi OS is already configured to boot without waiting for network."
      ;;
    1)
      echo "boot_wait: FIX NEEDED - Raspberry Pi OS is configured to wait for network at boot."
      ;;
    unsupported)
      echo "boot_wait: SKIP - raspi-config is not installed on this host."
      ;;
    *)
      echo "boot_wait: UNKNOWN - Could not determine current boot-wait state; applying would run 'raspi-config nonint do_boot_wait 0'."
      ;;
  esac
}

apply_boot_wait_fix() {
  if command -v raspi-config >/dev/null 2>&1; then
    echo "Disabling Raspberry Pi OS boot-time wait for network..."
    raspi-config nonint do_boot_wait 0
  else
    echo "raspi-config not found; skipping Raspberry Pi OS boot-wait toggle." >&2
  fi
}

report_wait_online_override() {
  if [[ -z "${wait_online_bin}" ]] || ! systemctl list-unit-files systemd-networkd-wait-online.service >/dev/null 2>&1; then
    echo "wait_online_override: SKIP - systemd-networkd-wait-online.service is not installed."
    return 0
  fi

  if [[ -f "${override_file}" ]] && diff -u <(desired_override) "${override_file}" >/dev/null 2>&1; then
    echo "wait_online_override: OK - eth0 is already ignored by systemd-networkd-wait-online."
    return 0
  fi

  if [[ -f "${override_file}" ]]; then
    echo "wait_online_override: FIX NEEDED - existing override differs from the desired eth0-ignore configuration."
  else
    echo "wait_online_override: FIX NEEDED - no override exists for systemd-networkd-wait-online."
  fi
}

report_nm_wait_online_override() {
  if [[ -z "${nm_wait_online_bin}" ]] || ! systemctl list-unit-files NetworkManager-wait-online.service >/dev/null 2>&1; then
    echo "nm_wait_online_override: SKIP - NetworkManager-wait-online.service is not installed."
    return 0
  fi

  if [[ -f "${nm_override_file}" ]] && diff -u <(desired_nm_override) "${nm_override_file}" >/dev/null 2>&1; then
    echo "nm_wait_online_override: OK - NetworkManager wait-online timeout is already reduced."
    return 0
  fi

  if systemctl is-enabled NetworkManager-wait-online.service >/dev/null 2>&1; then
    echo "nm_wait_online_override: REVIEW - NetworkManager-wait-online.service is enabled and may still delay boot."
  else
    echo "nm_wait_online_override: OK - NetworkManager-wait-online.service is not enabled."
  fi
}

report_dhcpcd_wait_mode() {
  local execstart

  if ! systemctl list-unit-files dhcpcd.service >/dev/null 2>&1; then
    echo "dhcpcd_wait_mode: SKIP - dhcpcd.service is not installed."
    return 0
  fi

  execstart="$(dhcpcd_execstart_line)"
  if [[ -z "${execstart}" ]]; then
    echo "dhcpcd_wait_mode: UNKNOWN - Could not determine dhcpcd ExecStart."
    return 0
  fi

  if [[ "${execstart}" != *" -w"* ]]; then
    echo "dhcpcd_wait_mode: OK - dhcpcd.service is not using -w."
    return 0
  fi

  if [[ -f "${dhcpcd_override_file}" ]] && diff -u <(desired_dhcpcd_override) "${dhcpcd_override_file}" >/dev/null 2>&1; then
    echo "dhcpcd_wait_mode: OK - dhcpcd.service already uses a backgrounding override."
    return 0
  fi

  echo "dhcpcd_wait_mode: FIX NEEDED - dhcpcd.service is using -w, which can delay boot until an address is assigned."
}

apply_wait_online_override() {
  if [[ -z "${wait_online_bin}" ]] || ! systemctl list-unit-files systemd-networkd-wait-online.service >/dev/null 2>&1; then
    return 0
  fi

  echo "Configuring systemd-networkd-wait-online to ignore eth0 and continue when any other link is up..."
  install -d "${override_dir}"
  desired_override > "${override_file}"
}

apply_nm_wait_online_override() {
  if [[ -z "${nm_wait_online_bin}" ]] || ! systemctl list-unit-files NetworkManager-wait-online.service >/dev/null 2>&1; then
    return 0
  fi

  if ! systemctl is-enabled NetworkManager-wait-online.service >/dev/null 2>&1; then
    return 0
  fi

  echo "Configuring NetworkManager-wait-online to use a short timeout..."
  install -d "${nm_override_dir}"
  desired_nm_override > "${nm_override_file}"
}

apply_dhcpcd_wait_fix() {
  if ! systemctl list-unit-files dhcpcd.service >/dev/null 2>&1; then
    return 0
  fi

  if ! dhcpcd_execstart_line | grep -q ' -w'; then
    return 0
  fi

  echo "Configuring dhcpcd.service to background immediately instead of waiting for an address..."
  install -d "${dhcpcd_override_dir}"
  desired_dhcpcd_override > "${dhcpcd_override_file}"
}

report_service_dependency() {
  if [[ -z "${service_name}" ]]; then
    return 0
  fi

  if ! service_exists "${service_name}"; then
    echo "service_dependency: SKIP - ${service_name} is not installed on this host."
    return 0
  fi

  if service_uses_network_online "${service_name}"; then
    echo "service_dependency: FIX NEEDED - ${service_name} still depends on network-online.target."
  else
    echo "service_dependency: OK - ${service_name} does not depend on network-online.target."
  fi
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --check)
      mode="check"
      shift
      ;;
    --apply)
      mode="apply"
      shift
      ;;
    --service)
      if [[ $# -lt 2 ]]; then
        usage >&2
        exit 1
      fi
      service_name="$2"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
done

require_root

if [[ "${mode}" == "check" ]]; then
  report_boot_wait
  report_wait_online_override
  report_nm_wait_online_override
  report_dhcpcd_wait_mode
  report_service_dependency

  cat <<EOF

Check mode only. No changes were made.

To apply the fixes:
  sudo $0 --apply --service ${service_name}

Runbook:
  ${script_dir}/README.md
EOF
  exit 0
fi

apply_boot_wait_fix
apply_wait_online_override
apply_nm_wait_online_override
apply_dhcpcd_wait_fix

echo "Reloading systemd..."
systemctl daemon-reload

report_boot_wait
report_wait_online_override
report_nm_wait_online_override
report_dhcpcd_wait_mode
report_service_dependency

cat <<EOF

Host boot settings were updated.

If ${service_name} still reports "FIX NEEDED", inspect the unit and replace any
dependency on network-online.target with network.target instead.

Example:
  sudo systemctl edit ${service_name}

Then add:
  [Unit]
  Wants=
  After=
  Wants=network.target
  After=network.target

The deployment runbook is here:
  ${script_dir}/README.md
EOF
