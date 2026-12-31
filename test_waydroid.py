#
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Copyright (C) 2026 Phosh.mobi e.V.
#
# Check that waydroid is there if (and only if) its sysext is applied

import pytest
from testinfra.host import Host


@pytest.fixture
def has_sysext(request: pytest.FixtureRequest) -> bool:
    sysexts = request.config.getoption("sysext")

    return any("-waydroid-sysext_" in sysext.name for sysext in sysexts)


def test_waydroid_present(host: Host, has_sysext: bool) -> None:
    if not has_sysext:
        pytest.skip("waydroid sysext not applied")

    assert host.run("waydroid --help").rc == 0


def test_waydroid_absent(host: Host, has_sysext: bool) -> None:
    if has_sysext:
        pytest.skip("waydroid sysext applied")

    # 127: command not found
    assert host.run("waydroid --help").rc == 127
