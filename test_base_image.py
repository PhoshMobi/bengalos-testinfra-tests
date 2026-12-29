#
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Copyright (C) 2026 Phosh.mobi e.V.
#
# Check the image itself: identity, partitions and how it was booted

import json
import re

import pytest
from testinfra.host import Host


@pytest.fixture
def os_release(host: Host) -> dict[str, str]:
    lines = host.file("/etc/os-release").content_string.splitlines()

    return {k: v.strip('"') for k, v in (line.split("=", 1) for line in lines)}


def test_os_release(os_release: dict[str, str]) -> None:
    assert os_release["NAME"] == "Phosh BengalOS"
    assert os_release["ID"] == "bengalos"


def test_booted_version(host: Host, os_release: dict[str, str]) -> None:
    version = os_release["IMAGE_VERSION"]

    uki = host.check_output("bootctl --print-stub-path")
    assert uki == f"/boot/EFI/Linux/BengalOS_{version}_x86-64.efi"


def test_secure_boot(host: Host) -> None:
    status = host.check_output("bootctl status | grep 'Secure Boot:'")

    # "user" means that keys are enrolled
    assert status.strip() == "Secure Boot: enabled (user)"


def test_partitions(host: Host, os_release: dict[str, str]) -> None:
    version = os_release["IMAGE_VERSION"]
    lsblk = host.check_output(
        "lsblk --json --bytes --output NAME,PARTLABEL,SIZE /dev/vda"
    )
    disk = json.loads(lsblk)["blockdevices"][0]
    partitions = disk["children"]

    assert [p["partlabel"] for p in partitions] == [
        "esp",
        f"BengalOS-{version}-vs",
        f"BengalOS-{version}-v",
        f"BengalOS-{version}",
        # For the next update
        "_empty",
        "_empty",
        "_empty",
        "BengalOS-root",
        "BengalOS-home",
    ]
    # Partitions should cover all space when grown
    assert disk["size"] - sum(p["size"] for p in partitions) < 4 * 1024 * 1024


def test_usr(host: Host) -> None:
    usr = host.mount_point("/usr")

    assert usr.device == "/dev/mapper/usr"
    assert usr.filesystem == "erofs"
    assert host.run("touch /usr/test").rc == 1

    # Only there if the kernel verified the signature
    verity = host.check_output("dmsetup table usr")
    assert " verity " in verity
    assert " root_hash_sig_key_desc " in verity


def test_machine_id(host: Host) -> None:
    # Must be created on first boot
    shipped = host.file("/usr/share/factory/etc/machine-id").content_string.strip()
    assert shipped in ("", "uninitialized")

    assert len(host.file("/etc/machine-id").content_string.strip()) == 32


def test_plymouth_theme(host: Host) -> None:
    # The theme used on shutdown, on boot it's the one in the initrd
    assert host.check_output("plymouth-set-default-theme") == "bengalos"


def test_plymouth_initrd_theme(host: Host) -> None:
    log = host.file("/run/plymouth-debug.log").content_string
    themes = re.findall(r"Loading boot splash theme '.*/(.+)\.plymouth'", log)

    assert themes[-1:] == ["bengalos"]
