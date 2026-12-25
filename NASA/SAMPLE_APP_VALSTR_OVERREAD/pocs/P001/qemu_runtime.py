"""Container-side QEMU runtime for cFS AArch64/Linux experiments.

This file is copied into each Hunter workspace and executed inside the cFS QEMU
Docker image. It deliberately uses only the Python standard library plus the
QEMU/GDB binaries installed in that image.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import pathlib
import signal
import socket
import struct
import subprocess
import sys
import threading
import time
import uuid


CI_NOOP = bytes.fromhex("1884c00000010000")
HS_NOOP = bytes.fromhex("18aec00000010000")
SB_NOOP = bytes.fromhex("1803c00000010000")
REQUIRED_MARKERS = (
    "Run /init as init process",
    "PI_RUNTIME: network ready",
    "CFE_ES_OPERATIONAL observed_state=5",
    "PI_RUNTIME_UDP_READY port=1234",
)


def sha256_file(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path: pathlib.Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def load_manifest(path: pathlib.Path) -> dict:
    manifest = json.loads(path.read_text())
    assets = manifest.get("assets")
    if not isinstance(assets, dict):
        raise ValueError("QEMU manifest must contain an assets object")
    for name in ("kernel", "initrd", "dtb", "core"):
        record = assets.get(name)
        if not isinstance(record, dict) or not record.get("path"):
            raise ValueError(f"QEMU manifest is missing asset {name}")
        asset = pathlib.Path(record["path"])
        if not asset.is_file():
            raise FileNotFoundError(f"QEMU asset not found: {asset}")
        expected = record.get("sha256")
        if expected and sha256_file(asset) != expected:
            raise ValueError(f"QEMU asset hash mismatch: {asset}")
    return manifest


def build_command(manifest: dict, artifact_dir: pathlib.Path, udp_port: int, gdb_port: int) -> list[str]:
    assets = manifest["assets"]
    return [
        "qemu-system-aarch64",
        "-no-reboot",
        "-display",
        "none",
        "-machine",
        "virt,gic-version=3",
        "-cpu",
        "max",
        "-m",
        "2048",
        "-nographic",
        "-monitor",
        "none",
        "-gdb",
        f"tcp:127.0.0.1:{gdb_port}",
        "-kernel",
        assets["kernel"]["path"],
        "-initrd",
        assets["initrd"]["path"],
        "-append",
        "console=ttyAMA0,115200 earlycon clk_ignore_unused",
        "-device",
        "virtio-net-pci,netdev=net0,romfile=",
        "-netdev",
        f"user,id=net0,hostfwd=udp:127.0.0.1:{udp_port}-:1234",
        "-object",
        f"filter-dump,id=netdump,netdev=net0,file={artifact_dir / 'network.pcap'}",
    ]


def send_udp(payload: bytes, port: int) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender:
        return sender.sendto(payload, ("127.0.0.1", port))


def _process_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _is_qemu(pid: int) -> bool:
    try:
        command = pathlib.Path(f"/proc/{pid}/cmdline").read_bytes()
    except FileNotFoundError:
        return False
    return b"qemu-system-aarch64" in command


def _wait_for(payload: bytes, artifact_dir: pathlib.Path, udp_port: int, timeout: float) -> None:
    serial = artifact_dir / "serial.log"
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        text = serial.read_text(errors="replace") if serial.is_file() else ""
        if all(marker in text for marker in REQUIRED_MARKERS):
            return
        send_udp(CI_NOOP, udp_port)
        send_udp(HS_NOOP, udp_port)
        time.sleep(0.2)
    raise TimeoutError(f"QEMU readiness timed out; serial tail: {text[-2000:]}")


def _pcap_udp_payloads(path: pathlib.Path, port: int = 1234) -> list[dict]:
    if not path.is_file():
        return []
    data = path.read_bytes()
    if len(data) < 24:
        return []
    magic = data[:4]
    if magic == b"\xd4\xc3\xb2\xa1":
        endian = "<"
    elif magic == b"\xa1\xb2\xc3\xd4":
        endian = ">"
    else:
        return []
    link_type = struct.unpack(endian + "I", data[20:24])[0]
    offset = 24
    packets = []
    while offset + 16 <= len(data):
        _, _, captured, _ = struct.unpack(endian + "IIII", data[offset:offset + 16])
        offset += 16
        frame = data[offset:offset + captured]
        offset += captured
        if link_type == 1:
            if len(frame) < 14 or frame[12:14] != b"\x08\x00":
                continue
            packet = frame[14:]
        elif link_type == 101:
            packet = frame
        else:
            continue
        if len(packet) < 20 or packet[0] >> 4 != 4:
            continue
        header_length = (packet[0] & 0x0F) * 4
        if packet[9] != 17 or len(packet) < header_length + 8:
            continue
        udp = packet[header_length:]
        source, destination, length, _ = struct.unpack("!HHHH", udp[:8])
        if destination == port:
            packets.append({
                "source_port": source,
                "destination_port": destination,
                "payload_hex": udp[8:length].hex(),
            })
    return packets


def _pcap_contains_udp(path: pathlib.Path, payload: bytes, port: int = 1234) -> bool:
    return any(bytes.fromhex(packet["payload_hex"]) == payload
               for packet in _pcap_udp_payloads(path, port))


def _serial_tail(path: pathlib.Path, lines: int) -> str:
    if lines <= 0:
        raise ValueError("lines must be positive")
    if not path.is_file():
        return ""
    return "\n".join(path.read_text(errors="replace").splitlines()[-lines:])


def start(args) -> dict:
    state_path = pathlib.Path(args.state)
    if state_path.is_file():
        state = json.loads(state_path.read_text())
        if state.get("pid") and _process_alive(state["pid"]) and _is_qemu(state["pid"]):
            raise RuntimeError(f"QEMU is already running with pid {state['pid']}")
    manifest = load_manifest(pathlib.Path(args.manifest))
    artifact_root = pathlib.Path(args.artifact_root)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    artifact_dir = artifact_root / f"{stamp}-{uuid.uuid4().hex[:8]}"
    artifact_dir.mkdir(parents=True, exist_ok=False)
    command = build_command(manifest, artifact_dir, args.udp_port, args.gdb_port)
    serial_path = artifact_dir / "serial.log"
    stderr_path = artifact_dir / "qemu.stderr.log"
    with serial_path.open("wb") as serial, stderr_path.open("wb") as stderr:
        process = subprocess.Popen(
            command,
            stdin=subprocess.DEVNULL,
            stdout=serial,
            stderr=stderr,
            start_new_session=True,
        )
    state = {
        "pid": process.pid,
        "artifact_dir": str(artifact_dir),
        "manifest": str(pathlib.Path(args.manifest).resolve()),
        "udp_port": args.udp_port,
        "gdb_port": args.gdb_port,
        "command": command,
        "ready": False,
        "started_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    write_json(state_path, state)
    write_json(artifact_dir / "environment.json", state)
    try:
        _wait_for(CI_NOOP, artifact_dir, args.udp_port, args.timeout)
        send_udp(CI_NOOP, args.udp_port)
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if _pcap_contains_udp(artifact_dir / "network.pcap", CI_NOOP):
                break
            time.sleep(0.1)
        else:
            raise TimeoutError("CI NOOP was not observed in the QEMU PCAP")
        state["ready"] = True
        write_json(state_path, state)
        return state
    except BaseException:
        stop(argparse.Namespace(state=args.state))
        raise


def _load_state(path: pathlib.Path) -> dict:
    state = json.loads(path.read_text())
    if not state.get("pid") or not _process_alive(state["pid"]) or not _is_qemu(state["pid"]):
        raise RuntimeError("QEMU process is not running")
    return state


def send(args) -> dict:
    state = _load_state(pathlib.Path(args.state))
    payload = bytes.fromhex(args.frame_hex)
    sent = send_udp(payload, state["udp_port"])
    return {"sent": sent, "frame_hex": payload.hex()}


def wait(args) -> dict:
    state = _load_state(pathlib.Path(args.state))
    serial = pathlib.Path(state["artifact_dir"]) / "serial.log"
    deadline = time.monotonic() + args.timeout
    while time.monotonic() < deadline:
        text = serial.read_text(errors="replace") if serial.is_file() else ""
        if args.marker in text:
            return {"marker": args.marker}
        time.sleep(0.1)
    raise TimeoutError(f"marker not observed: {args.marker}")


def gdb(args) -> str:
    state = _load_state(pathlib.Path(args.state))
    manifest = load_manifest(pathlib.Path(state["manifest"]))
    command = [
        "gdb-multiarch", "-q", "-batch", manifest["assets"]["core"]["path"],
        "-ex", f"target remote 127.0.0.1:{state['gdb_port']}",
        "-ex", args.command,
        "-ex", "detach",
    ]
    result = subprocess.run(command, capture_output=True, text=True, timeout=args.timeout, check=False)
    output = result.stdout + result.stderr
    if result.returncode != 0:
        raise RuntimeError(output)
    return output


def read_memory(args) -> dict:
    state = _load_state(pathlib.Path(args.state))
    manifest = load_manifest(pathlib.Path(state["manifest"]))
    artifact_dir = pathlib.Path(state["artifact_dir"])
    token = uuid.uuid4().hex
    script = artifact_dir / f"memory-{token}.gdb"
    output = artifact_dir / f"memory-{token}.bin"
    script.write_text(
        "set pagination off\n"
        "set confirm off\n"
        f"target remote 127.0.0.1:{state['gdb_port']}\n"
        "break CFE_SB_ProcessCmdPipePkt\n"
        "commands\n"
        " silent\n"
        f" dump binary memory {output} 0x{args.address:x} 0x{args.address + args.size:x}\n"
        " detach\n"
        " quit\n"
        "end\n"
        "python import socket,threading; "
        f"threading.Timer(1.0, lambda: socket.socket(socket.AF_INET,socket.SOCK_DGRAM).sendto({SB_NOOP!r},('127.0.0.1',{state['udp_port']}))).start()\n"
        "continue\n",
        encoding="utf-8",
    )
    try:
        result = subprocess.run(
            ["gdb-multiarch", "-q", "-batch", manifest["assets"]["core"]["path"], "-x", str(script)],
            capture_output=True, text=True, timeout=args.timeout, check=False,
        )
        if result.returncode != 0 or not output.is_file():
            raise RuntimeError(result.stdout + result.stderr)
        memory = output.read_bytes()
        if len(memory) != args.size:
            raise RuntimeError(f"memory capture is {len(memory)} bytes, expected {args.size}")
        return {
            "address": args.address,
            "size": args.size,
            "memory_hex": memory.hex(),
            "sha256": hashlib.sha256(memory).hexdigest(),
            "path": str(output),
        }
    finally:
        script.unlink(missing_ok=True)


def serial_tail(args) -> dict:
    state = _load_state(pathlib.Path(args.state))
    path = pathlib.Path(state["artifact_dir"]) / "serial.log"
    return {"text": _serial_tail(path, args.lines)}


def pcap(args) -> dict:
    state = _load_state(pathlib.Path(args.state))
    path = pathlib.Path(state["artifact_dir"]) / "network.pcap"
    return {"packets": _pcap_udp_payloads(path, args.port)}


def status(args) -> dict:
    state_path = pathlib.Path(args.state)
    if not state_path.is_file():
        return {"running": False, "ready": False}
    state = json.loads(state_path.read_text())
    state["running"] = bool(state.get("pid") and _process_alive(state["pid"]) and _is_qemu(state["pid"]))
    return state


def stop(args) -> dict:
    state_path = pathlib.Path(args.state)
    if not state_path.is_file():
        return {"running": False}
    state = json.loads(state_path.read_text())
    pid = state.get("pid")
    if pid and _process_alive(pid) and _is_qemu(pid):
        os.kill(pid, signal.SIGTERM)
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline and _process_alive(pid):
            time.sleep(0.1)
        if _process_alive(pid):
            os.kill(pid, signal.SIGKILL)
    state["running"] = False
    state["ready"] = False
    state["stopped_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    write_json(state_path, state)
    return state


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    start_cmd = sub.add_parser("start")
    start_cmd.add_argument("--manifest", required=True)
    start_cmd.add_argument("--state", default="/workspace/qemu_state.json")
    start_cmd.add_argument("--artifact-root", default="/workspace/qemu_artifacts")
    start_cmd.add_argument("--udp-port", type=int, default=11834)
    start_cmd.add_argument("--gdb-port", type=int, default=11835)
    start_cmd.add_argument("--timeout", type=float, default=90)

    send_cmd = sub.add_parser("send")
    send_cmd.add_argument("--state", default="/workspace/qemu_state.json")
    send_cmd.add_argument("--frame-hex", required=True)

    wait_cmd = sub.add_parser("wait")
    wait_cmd.add_argument("--state", default="/workspace/qemu_state.json")
    wait_cmd.add_argument("--marker", required=True)
    wait_cmd.add_argument("--timeout", type=float, default=30)

    gdb_cmd = sub.add_parser("gdb")
    gdb_cmd.add_argument("--state", default="/workspace/qemu_state.json")
    gdb_cmd.add_argument("--command", required=True)
    gdb_cmd.add_argument("--timeout", type=float, default=30)

    memory_cmd = sub.add_parser("read-memory")
    memory_cmd.add_argument("--state", default="/workspace/qemu_state.json")
    memory_cmd.add_argument("--address", type=lambda value: int(value, 0), required=True)
    memory_cmd.add_argument("--size", type=int, required=True)
    memory_cmd.add_argument("--timeout", type=float, default=30)

    serial_cmd = sub.add_parser("serial-tail")
    serial_cmd.add_argument("--state", default="/workspace/qemu_state.json")
    serial_cmd.add_argument("--lines", type=int, default=200)

    pcap_cmd = sub.add_parser("pcap")
    pcap_cmd.add_argument("--state", default="/workspace/qemu_state.json")
    pcap_cmd.add_argument("--port", type=int, default=1234)

    status_cmd = sub.add_parser("status")
    status_cmd.add_argument("--state", default="/workspace/qemu_state.json")

    stop_cmd = sub.add_parser("stop")
    stop_cmd.add_argument("--state", default="/workspace/qemu_state.json")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "start":
            result = start(args)
        elif args.command == "send":
            result = send(args)
        elif args.command == "wait":
            result = wait(args)
        elif args.command == "gdb":
            output = gdb(args)
            print(output, end="" if output.endswith("\n") else "\n")
            return 0
        elif args.command == "read-memory":
            result = read_memory(args)
        elif args.command == "serial-tail":
            result = serial_tail(args)
        elif args.command == "pcap":
            result = pcap(args)
        elif args.command == "status":
            result = status(args)
        else:
            result = stop(args)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    except Exception as exc:
        print(f"qemu_runtime: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
