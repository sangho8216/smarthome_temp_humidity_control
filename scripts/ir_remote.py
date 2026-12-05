#!/usr/bin/env python3
"""가습기 IR 리모컨 학습/송신 도구 (Raspberry Pi GPIO + ir-ctl 기반)

사용법:
  python3 ir_remote.py learn <이름>      # 리모컨 버튼 신호를 학습해 저장
  python3 ir_remote.py send  <이름>      # 저장된 신호를 송신
  python3 ir_remote.py hold  <이름> [초]  # 버튼을 길게 누른 것처럼 송신 (기본 3초)
  python3 ir_remote.py list              # 저장된 신호 목록
"""
import fcntl
import glob
import os
import struct
import subprocess
import sys
import time

CODE_DIR = os.path.expanduser("~/ir_codes")


def find_device(feature):
    """ir-ctl -f 결과로 수신/송신 lirc 장치를 자동으로 찾는다 (재부팅 시 번호가 바뀔 수 있음)."""
    for dev in sorted(glob.glob("/dev/lirc*")):
        out = subprocess.run(["ir-ctl", "-d", dev, "-f"],
                             capture_output=True, text=True).stdout
        if feature in out:
            return dev
    sys.exit(f"'{feature}' 기능의 lirc 장치를 찾지 못했습니다. dtoverlay 설정을 확인하세요.")


def learn(name):
    os.makedirs(CODE_DIR, exist_ok=True)
    path = os.path.join(CODE_DIR, f"{name}.txt")
    dev = find_device("Device can receive raw IR")
    print(f"[{dev}] 수신기에 리모컨을 대고 버튼을 한 번 누르세요...", flush=True)
    while True:
        subprocess.run(["ir-ctl", "-d", dev, "-1", "-t", "100000",
                        "--mode2", f"--receive={path}"], check=True)
        with open(path) as f:
            lines = [l for l in f if l.split() and l.split()[0] in ("pulse", "space")]
        while lines and lines[-1].startswith("space"):
            lines.pop()
        if len(lines) >= 10:
            break
        print(f"  노이즈 무시({len(lines)}개 구간), 계속 대기 중...", flush=True)
    with open(path, "w") as f:
        f.writelines(lines)
    print(f"저장 완료: {path} ({len(lines)}개 구간)")


def build_hold(lines, seconds):
    """NEC 길게 누르기: 원본 프레임 + (9ms pulse, 2.25ms space, 560us pulse) 리피트를 108ms 주기로 반복"""
    frame_us = sum(int(l.split()[1]) for l in lines)
    out = list(lines)
    out.append(f"space {max(108000 - frame_us, 20000)}\n")
    repeat = ["pulse 9000\n", "space 2250\n", "pulse 560\n"]
    rep_us = 9000 + 2250 + 560
    for _ in range(int(seconds * 1000 / 108)):
        out += repeat
        out.append(f"space {108000 - rep_us}\n")
    out.pop()
    return out


def send_hold(dev, lines, seconds):
    """길게 누르기 송신. 커널 송신 버퍼 한계를 피하기 위해 108ms 주기로 직접 write 한다."""
    LIRC_SET_SEND_MODE = 0x40046911
    LIRC_SET_SEND_CARRIER = 0x40046913
    LIRC_MODE_PULSE = 2
    period = 0.108
    frame = [int(l.split()[1]) for l in lines]
    repeat = [9000, 2250, 560]
    fd = os.open(dev, os.O_RDWR)
    try:
        fcntl.ioctl(fd, LIRC_SET_SEND_MODE, struct.pack("I", LIRC_MODE_PULSE))
        fcntl.ioctl(fd, LIRC_SET_SEND_CARRIER, struct.pack("I", 38000))
        t0 = time.monotonic()
        os.write(fd, struct.pack(f"{len(frame)}I", *frame))
        n = 1
        while n * period < seconds:
            wait = t0 + n * period - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            os.write(fd, struct.pack("3I", *repeat))
            n += 1
    finally:
        os.close(fd)


def send(name, repeat=1, hold=0.0):
    path = os.path.join(CODE_DIR, f"{name}.txt")
    if not os.path.exists(path):
        sys.exit(f"신호 파일이 없습니다: {path}")
    dev = find_device("Device can send raw IR")
    if hold > 0:
        with open(path) as f:
            lines = [l for l in f if l.strip()]
        send_hold(dev, lines, hold)
        print(f"송신 완료: {name} (길게 {hold}초)")
        return
    for _ in range(repeat):
        subprocess.run(["ir-ctl", "-d", dev, "-c", "38000", "-s", path], check=True)
    print(f"송신 완료: {name}" + (f" (길게 {hold}초)" if hold else ""))


def list_codes():
    files = sorted(glob.glob(os.path.join(CODE_DIR, "*.txt")))
    print("\n".join(os.path.basename(f)[:-4] for f in files) or "(저장된 신호 없음)")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "learn":
        learn(sys.argv[2])
    elif len(sys.argv) >= 3 and sys.argv[1] == "send":
        send(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 1)
    elif len(sys.argv) >= 3 and sys.argv[1] == "hold":
        send(sys.argv[2], hold=float(sys.argv[3]) if len(sys.argv) > 3 else 3.0)
    elif len(sys.argv) >= 2 and sys.argv[1] == "list":
        list_codes()
    else:
        print(__doc__)
