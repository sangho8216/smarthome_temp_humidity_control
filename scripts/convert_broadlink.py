#!/usr/bin/env python3
"""Convert ir-ctl pulse/space files into Broadlink RM3 raw Base64 IR codes.

Usage:
  python3 scripts/convert_broadlink.py --input-dir ir_codes --output config/broadlink_codes.json
"""
import argparse
import base64
import json
import os
import struct


def load_pulses(code_dir: str, name: str) -> list[int]:
    path = os.path.join(code_dir, f"{name}.txt")
    vals: list[int] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            parts = line.split()
            if len(parts) == 2 and parts[0] in ("pulse", "space"):
                vals.append(int(parts[1]))
    while len(vals) % 2 == 0 and vals:
        vals.pop()
    return vals


def build_hold_pulses(frame_vals: list[int], seconds: float = 3.0) -> list[int]:
    """Build NEC long-press waveform: 1 full frame + NEC repeats every 108ms."""
    frame_us = sum(frame_vals)
    out = list(frame_vals)
    out.append(max(108000 - frame_us, 20000))
    rep = [9000, 2250, 560]
    rep_us = sum(rep)
    rep_space = 108000 - rep_us  # 96190 us
    count = int(seconds * 1000 / 108)  # 27 repeats for 3.0s
    for i in range(count):
        out.extend(rep)
        if i < count - 1:
            out.append(rep_space)
    return out


def pulses_to_broadlink(vals: list[int], repeat: int = 0) -> bytes:
    """Encode microsecond pulse/space list into Broadlink RM raw IR packet."""
    payload = bytearray()
    for us in vals:
        ticks = round(us * 269 / 8192)
        if ticks < 256:
            payload.append(ticks)
        else:
            payload.append(0x00)
            payload.append((ticks >> 8) & 0xFF)
            payload.append(ticks & 0xFF)
    payload.extend([0x0D, 0x05])
    pkt = bytearray([0x26, repeat & 0xFF])
    pkt.extend(struct.pack("<H", len(payload)))
    pkt.extend(payload)
    return bytes(pkt)


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert ir-ctl codes to Broadlink Base64 JSON")
    parser.add_argument("--input-dir", default="ir_codes", help="Directory containing power/mist/timer .txt files")
    parser.add_argument("--output", default="config/broadlink_codes.json", help="Output JSON file path")
    parser.add_argument("--hold-seconds", type=float, default=3.0, help="Duration for long-press buttons")
    args = parser.parse_args()

    power_frame = load_pulses(args.input_dir, "power")
    mist_frame = load_pulses(args.input_dir, "mist")
    timer_frame = load_pulses(args.input_dir, "timer")

    codes = {
        "power": pulses_to_broadlink(build_hold_pulses(power_frame, args.hold_seconds)),
        "power_short": pulses_to_broadlink(power_frame),
        "mist": pulses_to_broadlink(mist_frame),
        "timer": pulses_to_broadlink(timer_frame),
        "sleep": pulses_to_broadlink(build_hold_pulses(timer_frame, args.hold_seconds)),
    }

    out = {k: base64.b64encode(raw).decode("ascii") for k, raw in codes.items()}
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    for k, raw in codes.items():
        print(f"{k}: {len(raw)} bytes")
    print(f"Saved {args.output}")


if __name__ == "__main__":
    main()
