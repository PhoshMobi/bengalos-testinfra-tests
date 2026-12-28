#
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Copyright (C) 2026 Phosh.mobi e.V.
#
# Check that the system came up properly and all services are o.k.

import pytest
from testinfra.host import Host


def wait_for_service(host: Host, name: str) -> None:
    host.run(
        "timeout 300 sh -c "
        f"'until systemctl is-active --quiet {name}.service; do sleep 1; done'"
    )


@pytest.mark.parametrize(
    "name", ["apparmor", "greetd", "ModemManager", "NetworkManager"]
)
def test_service(host: Host, name: str) -> None:
    wait_for_service(host, name)

    assert host.service(name).is_running


def test_apparmor_enabled(host: Host) -> None:
    assert host.run("aa-enabled").rc == 0
