#
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Copyright (C) 2026 Phosh.mobi e.V.
#
# Check that the sysexts given via --sysext are applied

import json

import pytest
from testinfra.host import Host


def test_sysexts_merged(host: Host, request: pytest.FixtureRequest) -> None:
    sysexts = request.config.getoption("sysext")
    if not sysexts:
        pytest.skip("No sysexts given")

    status = json.loads(host.check_output("systemd-sysext status --json=short"))
    merged = {h["hierarchy"]: h["extensions"] for h in status}

    assert sorted(merged["/usr"]) == sorted(sysext.stem for sysext in sysexts)
