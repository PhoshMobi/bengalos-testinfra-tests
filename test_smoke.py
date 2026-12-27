#
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Copyright (C) 2026 Phosh.mobi e.V.
#
# Check that the image boots up to the greeter

from testinfra.host import Host


def test_os_release(host: Host) -> None:
    os_release = host.file("/etc/os-release").content_string.splitlines()

    assert 'NAME="Phosh BengalOS"' in os_release
    assert "ID=bengalos" in os_release


def test_greetd(host: Host) -> None:
    host.run(
        "timeout 300 sh -c "
        "'until systemctl is-active --quiet greetd.service; do sleep 1; done'"
    )

    assert host.service("greetd").is_running
