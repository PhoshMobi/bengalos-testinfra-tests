#
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Copyright (C) 2026 Phosh.mobi e.V.
#
# Check that the system came up properly and all services are o.k.

import pytest
from testinfra.host import Host


def wait_for_unit(host: Host, name: str) -> None:
    host.run(
        "timeout 300 sh -c "
        f"'until systemctl is-active --quiet {name}; do sleep 1; done'"
    )


@pytest.mark.parametrize(
    "name",
    [
        "apparmor",
        "greetd",
        "home.mount",
        "systemd-resolved",
        "systemd-localed",
        "ModemManager",
        "NetworkManager",
    ],
)
def test_service(host: Host, name: str) -> None:
    wait_for_unit(host, name)

    assert host.service(name).is_running


def test_apparmor_enabled(host: Host) -> None:
    assert host.run("aa-enabled").rc == 0


def test_boot_complete(host: Host) -> None:
    # Boots are only marked as good once this is reached
    wait_for_unit(host, "boot-complete.target")

    assert host.service("boot-complete.target").is_running


def test_no_failed_units(host: Host) -> None:
    # Wait till fully up. Ignore result as we check for failed units below
    host.run("timeout 300 systemctl is-system-running --wait")

    assert host.check_output("systemctl --failed --plain --no-legend") == ""


@pytest.mark.parametrize(
    "pattern",
    [
        # /usr is r/o so, nothing to do for these tools:
        "apt*",
        "dpkg*",
        # We don't want to update over mobile data
        "systemd-sysupdate-reboot.*",
        "systemd-sysupdate-update.*",
    ],
)
def test_unit_disabled(host: Host, pattern: str) -> None:
    # Units can be active without being enabled
    enabled = host.run("systemctl list-unit-files --state=enabled %s", pattern)
    active = host.run("systemctl list-units --state=active --plain %s", pattern)

    assert "0 unit files listed." in enabled.stdout
    assert "0 loaded units listed." in active.stdout
