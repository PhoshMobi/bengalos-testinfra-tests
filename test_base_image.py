#
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Copyright (C) 2026 Phosh.mobi e.V.
#
# Check the image itself: identity, partitions and how it was booted

from testinfra.host import Host


def test_os_release(host: Host) -> None:
    os_release = host.file("/etc/os-release").content_string.splitlines()

    assert 'NAME="Phosh BengalOS"' in os_release
    assert "ID=bengalos" in os_release
