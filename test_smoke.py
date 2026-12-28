#
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Copyright (C) 2026 Phosh.mobi e.V.
#
# Check that the image boots up to the greeter

import pytest
from testinfra.host import Host


def wait_for_service(host: Host, name: str) -> None:
    host.run(
        "timeout 300 sh -c "
        f"'until systemctl is-active --quiet {name}.service; do sleep 1; done'"
    )


def test_os_release(host: Host) -> None:
    os_release = host.file("/etc/os-release").content_string.splitlines()

    assert 'NAME="Phosh BengalOS"' in os_release
    assert "ID=bengalos" in os_release


@pytest.mark.parametrize(
    "name", ["apparmor", "greetd", "ModemManager", "NetworkManager"]
)
def test_service(host: Host, name: str) -> None:
    wait_for_service(host, name)

    assert host.service(name).is_running


def test_apparmor_enabled(host: Host) -> None:
    assert host.run("aa-enabled").rc == 0
