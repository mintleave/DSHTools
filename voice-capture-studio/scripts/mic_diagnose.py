#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Inspect Windows microphone endpoints (mute/volume) and optionally unmute one.

Common cause of "recording has no sound": the microphone array endpoint is muted
in Windows. Run `--list` first; then `--unmute --match "麦克风阵列"` if appropriate.
Requires pycaw on Windows: pip install pycaw
"""
from __future__ import annotations

import argparse
import sys


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="列出/解除 Windows 录音输入设备静音")
    ap.add_argument("--list", action="store_true", help="列出所有活动录音设备的静音与音量（默认动作）")
    ap.add_argument("--unmute", action="store_true", help="解除匹配设备的静音（建议先用 --list 确认）")
    ap.add_argument("--match", default="", help="设备名称包含的文字；--unmute 时必填")
    args = ap.parse_args()
    try:
        from pycaw.pycaw import AudioUtilities
    except Exception as e:
        print("缺少 pycaw；请先运行：python -m pip install pycaw comtypes")
        print("原因：", e)
        return 2

    devices = []
    for d in AudioUtilities.GetAllDevices():
        try:
            ev = getattr(d, "EndpointVolume", None)
            if ev is None:
                continue
            name = d.FriendlyName
            state = str(getattr(d, "state", ""))
            devices.append((name, state, ev))
        except Exception:
            continue

    # Input-capable active endpoints are the ones with volume control in the
    # capture set; playback devices are shown separately by name filtering.
    print("捕获/回放设备中名称匹配麦克风的条目：")
    matched = [x for x in devices if any(k in x[0] for k in ("麦克风", "Microphone", "Mic", "混音", "Stereo Mix"))]
    for name, state, ev in matched:
        print(f"  {name!r:40s} state={state:28s} mute={ev.GetMute()} vol={ev.GetMasterVolumeLevelScalar():.2f}")
    print("提示：若同时出现「立体声混音」，它只能录电脑播放声，不能录人声。")
    if args.unmute:
        if not args.match:
            print("--unmute 需要指定 --match，例如：--match 麦克风阵列")
            return 2
        changed = []
        for name, state, ev in devices:
            if args.match.lower() in name.lower() and "Active" in state:
                before = (ev.GetMute(), ev.GetMasterVolumeLevelScalar())
                if ev.GetMute():
                    ev.SetMute(0, None)
                if before[1] < 0.85:
                    ev.SetMasterVolumeLevelScalar(1.0, None)
                print(f"  UNMUTE {name!r}: {before} -> mute={ev.GetMute()}, vol={ev.GetMasterVolumeLevelScalar():.2f}")
                changed.append(name)
        if not changed:
            print("没有匹配到可解静音的活动设备。")
            return 1
        print("已解除静音。请回录音页点“刷新设备”，再录一段测试。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
