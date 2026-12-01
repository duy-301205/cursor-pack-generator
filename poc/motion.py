"""Periodic motion tracks and export sampling for the POC."""
from math import cos, pi, sin

def sample_track(motion, time, allow_orbit=True):
    preset = motion.get("preset", "flow")
    if preset not in ("flow", "sway", "orbit"):
        raise ValueError(f"unsupported motion preset {preset}")
    amplitude = float(motion.get("amplitude", 2.8))
    phase = time + float(motion.get("phase", 0))
    angle = 2*pi*phase
    if preset == "sway":
        return phase, amplitude, (amplitude*.52*sin(angle),0), .84+.16*cos(angle)
    if preset == "orbit" and allow_orbit:
        return phase, amplitude, (amplitude*.48*cos(angle),amplitude*.48*sin(angle)), 1
    return phase, amplitude, (0,0), 1

def playback(motion):
    count = motion.get("frames", 12)
    speed = motion.get("speed", 1)
    delay = round(motion.get("jiffies",6)/speed) if speed > 0 else 0
    if type(count) is not int or not 2 <= count <= 40 or not 1 <= delay or count*delay > 1800:
        raise ValueError("timeline outside POC export limits")
    return count, delay

