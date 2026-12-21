"""Deterministic, testable introductory physics models for animation.

Models state their assumptions. SI units are used throughout.
"""
from __future__ import annotations
import math
from typing import Any

def _positive(name: str, value: float, *, allow_zero: bool = False) -> float:
    value=float(value)
    if not math.isfinite(value) or (value < 0 if allow_zero else value <= 0):
        raise ValueError(f"{name} must be finite and {'non-negative' if allow_zero else 'positive'}")
    return value

def _samples(duration: float, fps: int) -> list[float]:
    duration=_positive("duration",duration,allow_zero=True)
    if not isinstance(fps,int) or isinstance(fps,bool) or not 1<=fps<=240:
        raise ValueError("fps must be an integer between 1 and 240")
    count=max(1,math.ceil(duration*fps))
    return [min(duration,i/fps) for i in range(count+1)]

def free_fall(initial_height: float,duration: float,fps: int=24,gravity: float=9.81,initial_velocity: float=0.0)->dict[str,Any]:
    """Vertical fall, constant gravity, no air resistance, ground clamped."""
    h=_positive("initial_height",initial_height,allow_zero=True); g=_positive("gravity",gravity)
    v0=float(initial_velocity)
    if not math.isfinite(v0): raise ValueError("initial_velocity must be finite")
    rows=[]; impact=None
    for t in _samples(duration,fps):
        raw=h+v0*t-0.5*g*t*t; y=max(0.0,raw); velocity=v0-g*t if raw>0 else 0.0
        if raw<=0 and impact is None: impact=t
        rows.append({"time_s":round(t,6),"height_m":round(y,6),"velocity_m_s":round(velocity,6)})
    return {"model":"free_fall","assumptions":["constant gravity","no air resistance","rigid point mass"],
            "gravity_m_s2":g,"impact_time_s":impact,"samples":rows}

def projectile_motion(speed: float,angle_degrees: float,launch_height: float=0.0,gravity: float=9.81,fps: int=24)->dict[str,Any]:
    """Ideal 2D projectile trajectory without air resistance."""
    v=_positive("speed",speed,allow_zero=True); h=_positive("launch_height",launch_height,allow_zero=True); g=_positive("gravity",gravity)
    angle=float(angle_degrees)
    if not math.isfinite(angle) or not -89.9<=angle<=89.9: raise ValueError("angle_degrees must be finite and between -89.9 and 89.9")
    theta=math.radians(angle); vx=v*math.cos(theta); vz=v*math.sin(theta)
    flight=(vz+math.sqrt(vz*vz+2*g*h))/g
    rows=[{"time_s":round(t,6),"x_m":round(vx*t,6),"height_m":round(max(0.0,h+vz*t-0.5*g*t*t),6),
           "vx_m_s":round(vx,6),"vz_m_s":round(vz-g*t,6)} for t in _samples(flight,fps)]
    return {"model":"projectile_motion","assumptions":["constant gravity","no air resistance","flat landing plane"],
            "flight_time_s":round(flight,6),"range_m":round(vx*flight,6),"samples":rows}

def bounce_series(drop_height: float,restitution: float,bounces: int=5,gravity: float=9.81)->dict[str,Any]:
    """Ideal vertical bounce; rebound height equals e² times previous drop height."""
    h=_positive("drop_height",drop_height,allow_zero=True); g=_positive("gravity",gravity); e=float(restitution)
    if not math.isfinite(e) or not 0.0<=e<=1.0: raise ValueError("restitution must be between 0 and 1")
    if not isinstance(bounces,int) or isinstance(bounces,bool) or not 0<=bounces<=100: raise ValueError("bounces must be an integer between 0 and 100")
    rows=[]; current=h
    for index in range(bounces+1):
        impact=math.sqrt(2*g*current) if current else 0.0; rebound=e*impact; next_h=current*e*e
        rows.append({"impact_index":index+1,"drop_height_m":round(current,8),"impact_speed_m_s":round(impact,8),
                     "rebound_speed_m_s":round(rebound,8),"next_peak_height_m":round(next_h,8),
                     "energy_retained_fraction":round(e*e,8)})
        current=next_h
    return {"model":"vertical_bounce","assumptions":["fixed floor","constant gravity","constant restitution","no air resistance"],
            "restitution":e,"bounces":rows}

def kinetic_energy(mass_kg:float,speed_m_s:float)->float:
    return 0.5*_positive("mass_kg",mass_kg)*_positive("speed_m_s",speed_m_s,allow_zero=True)**2

def gravitational_potential_energy(mass_kg:float,height_m:float,gravity:float=9.81)->float:
    return _positive("mass_kg",mass_kg)*_positive("gravity",gravity)*_positive("height_m",height_m,allow_zero=True)

def impulse(mass_kg:float,velocity_before:float,velocity_after:float)->float:
    m=_positive("mass_kg",mass_kg); before=float(velocity_before); after=float(velocity_after)
    if not math.isfinite(before) or not math.isfinite(after): raise ValueError("velocities must be finite")
    return m*(after-before)
