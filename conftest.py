#
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Copyright (C) 2026 Phosh.mobi e.V.
#
# Boot a BengalOS VM image and connect to it via ssh over vsock

import base64
import os
import pathlib
import random
import shutil
import socket
import subprocess
import time
from collections.abc import Iterator

import pytest
import testinfra
from testinfra.host import Host

# Long enough to boot without KVM
BOOT_TIMEOUT = 900
OVMF = pathlib.Path("/usr/share/OVMF")

SSH_CONFIG = """
Host bengalos
  User root
  ProxyCommand /usr/lib/systemd/systemd-ssh-proxy vsock/{cid} 22
  ProxyUseFdpass yes
  IdentityFile {key}
  IdentitiesOnly yes
  BatchMode yes
  StrictHostKeyChecking no
  UserKnownHostsFile /dev/null
  LogLevel ERROR
"""


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--image", type=pathlib.Path, required=True, help="The qcow2 image to test"
    )
    parser.addoption(
        "--sysext",
        type=pathlib.Path,
        action="append",
        default=[],
        help="Sysext to apply, can be used multiple times",
    )


def create_sysext_disk(sysexts: list[pathlib.Path], tmp_path: pathlib.Path) -> str:
    content = tmp_path / "extensions"
    disk = tmp_path / "extensions.img"

    content.mkdir()
    for sysext in sysexts:
        shutil.copy(sysext, content)
    # Leave room for the file system's metadata
    size = sum(sysext.stat().st_size for sysext in sysexts) * 11 // 10
    size += 16 * 1024 * 1024
    subprocess.run(["truncate", "-s", str(size), disk], check=True)
    subprocess.run(
        ["/sbin/mkfs.ext4", "-q", "-L", "extensions", "-d", content, disk], check=True
    )

    return str(disk)


def start_vm(
    image: pathlib.Path,
    sysexts: list[pathlib.Path],
    tmp_path: pathlib.Path,
    cid: int,
    pubkey: str,
) -> subprocess.Popen:
    efivars = tmp_path / "efivars.fd"
    shutil.copyfile(OVMF / "OVMF_VARS_4M.fd", efivars)
    cred = base64.b64encode(pubkey.encode()).decode()
    sysext_args = []

    if sysexts:
        disk = create_sysext_disk(sysexts, tmp_path)
        # Apply them in the initrd as it's done for installed ones
        options = "ro,x-initrd.mount,x-systemd.before=systemd-sysext-sysroot.service"
        fstab = f"LABEL=extensions /var/lib/extensions ext4 {options} 0 0".encode()
        # fmt: off
        sysext_args = [
            "-drive", f"if=virtio,format=raw,readonly=on,file={disk}",
            "-smbios", "type=11,value=io.systemd.credential.binary:"
                       f"fstab.extra={base64.b64encode(fstab).decode()}",
        ]
        # fmt: on

    # fmt: off
    return subprocess.Popen([
        "qemu-system-x86_64",
        "-machine", "q35,accel=kvm:tcg,smm=on",
        "-cpu", "max",
        "-smp", str(os.cpu_count()),
        "-m", "4096",
        # Secure boot capable firmware without enrolled keys
        "-global", "driver=cfi.pflash01,property=secure,value=on",
        "-drive", "if=pflash,format=raw,unit=0,readonly=on,"
                  f"file={OVMF}/OVMF_CODE_4M.secboot.fd",
        "-drive", f"if=pflash,format=raw,unit=1,file={efivars}",
        "-drive", f"if=virtio,format=qcow2,snapshot=on,file={image}",
        "-nic", "user,model=virtio-net-pci",
        "-device", "virtio-vga",
        "-display", "none",
        "-serial", "file:vm-serial.log",
        "-monitor", f"unix:{tmp_path}/monitor,server=on,wait=off",
        "-device", f"vhost-vsock-pci,guest-cid={cid}",
        "-smbios", "type=11,value=io.systemd.credential.binary:"
                   f"ssh.ephemeral-authorized_keys-all={cred}",
        # Allows us to analyze the bootsplash
        "-smbios", "type=11,value=io.systemd.stub.kernel-cmdline-extra="
                   "plymouth.debug=stream:/run/plymouth-debug.log",
        *sysext_args,
    ])
    # fmt: on


def wait_for_vm(vm: subprocess.Popen, ssh_config: pathlib.Path) -> None:
    deadline = time.monotonic() + BOOT_TIMEOUT
    cmd = ["ssh", "-F", str(ssh_config), "-o", "ConnectTimeout=5", "bengalos", "true"]

    while time.monotonic() < deadline:
        if vm.poll() is not None:
            pytest.fail(f"QEMU exited with status {vm.returncode}")
        if subprocess.run(cmd).returncode == 0:
            return
        time.sleep(1)

    pytest.fail(f"VM not reachable after {BOOT_TIMEOUT} seconds")


def stop_vm(vm: subprocess.Popen, monitor: pathlib.Path) -> None:
    # Always screenshot the VM to ease diagnosing errors
    with socket.socket(socket.AF_UNIX) as sock:
        sock.connect(str(monitor))
        sock.sendall(b"screendump vm-screenshot.png -f png\nquit\n")
        vm.wait(timeout=30)
    if not pathlib.Path("vm-screenshot.png").exists():
        print("Failed to take screenshot")


@pytest.fixture(scope="session")
def host(
    request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory
) -> Iterator[Host]:
    tmp_path = tmp_path_factory.mktemp("vm")
    ssh_config = tmp_path / "ssh_config"
    key = tmp_path / "id_ed25519"
    # 0 to 2 are reserved
    cid = random.randrange(3, 2**31)

    subprocess.run(
        ["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", key], check=True
    )
    ssh_config.write_text(SSH_CONFIG.format(cid=cid, key=key))

    vm = start_vm(
        request.config.getoption("image"),
        request.config.getoption("sysext"),
        tmp_path,
        cid,
        key.with_suffix(".pub").read_text(),
    )
    try:
        wait_for_vm(vm, ssh_config)
        yield testinfra.get_host("ssh://bengalos", ssh_config=str(ssh_config))
    finally:
        try:
            if vm.poll() is None:
                stop_vm(vm, tmp_path / "monitor")
        finally:
            vm.kill()
            vm.wait()
