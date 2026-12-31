# BengalOS testinfra tests

[testinfra][] tests for the BengalOS VM images. The image is booted in QEMU and
the tests log in via ssh over vsock, so neither guest network nor changes to
the image are needed.

## Install

Install qemu and other dependencies, systemd is needed for `systemd-ssh-proxy`:

```
sudo apt install e2fsprogs openssh-client ovmf python3-venv qemu-system-x86 systemd
```

Install [testinfra][]:

``` sh
python3 -m venv venv
. venv/bin/activate
pip install -r requirements.txt
```

Then run the tests using

``` sh
pytest --verbose --image=BengalOS_<version>.qcow2
```

## Running all the tests

`run.sh` runs all tests without and with sysexts. This is also used by
[ben +[bengalos-recipes][] so both jobs run the same things.

``` sh
./run.sh
```

The results are in `results/`.

## How it works

Our VM images listen on vsock so:

- Each run creates a new ssh key and passes the public key to the VM as systemd
  credential (`ssh.ephemeral-authorized_keys-all`)
- ssh connects to the VM's vsock address using `systemd-ssh-proxy`

[bengalos-recipes]: https://salsa.debian.org/BengalOS-team/bengalos-recipes
[testinfra]: https://testinfra.readthedocs.io/
