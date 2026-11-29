#!/usr/bin/env python3
"""Run a fresh reviewer with a restricted filesystem view on Linux."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    packet = args.packet.resolve()
    command = args.command
    if command and command[0] == "--":
        command = command[1:]
    if not packet.is_dir() or packet == Path("/") or not command:
        parser.error("provide a prepared packet directory and a reviewer command")

    bwrap = shutil.which("bwrap")
    if bwrap is None:
        parser.error("bubblewrap is required for filesystem isolation")

    sandbox = [
        bwrap, "--unshare-user", "--unshare-pid", "--unshare-ipc",
        "--unshare-uts", "--die-with-parent", "--new-session", "--cap-drop", "ALL",
        "--ro-bind", "/usr", "/usr", "--dev", "/dev", "--proc", "/proc",
        "--tmpfs", "/tmp", "--dir", "/home/reviewer",
        "--ro-bind", str(packet), "/packet", "--chdir", "/packet",
    ]
    for path in ("/bin", "/lib", "/lib64", "/sbin"):
        if os.path.islink(path):
            sandbox.extend(("--symlink", os.readlink(path), path))
        elif os.path.isdir(path):
            sandbox.extend(("--ro-bind", path, path))
    for path in ("/etc/ssl/certs", "/etc/resolv.conf", "/etc/hosts", "/etc/nsswitch.conf"):
        if os.path.exists(path):
            sandbox.extend(("--ro-bind", path, path))

    env = {
        "HOME": "/home/reviewer",
        "PATH": "/packet/bin:/usr/bin:/bin",
        "LANG": "C.UTF-8",
        "TMPDIR": "/tmp",
    }
    for key in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY"):
        if key in os.environ:
            env[key] = os.environ[key]
    return subprocess.run(
        [*sandbox, "--", *command], env=env, stdin=subprocess.DEVNULL
    ).returncode


if __name__ == "__main__":
    sys.exit(main())
