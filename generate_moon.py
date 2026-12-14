"""Render a daily Moon-phase card (moon.svg) for the GitHub profile README.

Ephemeris: PyEphem (VSOP87 Sun + ELP 2000-82 Moon), geocentric.
Orientation: north up, as seen from the Northern Hemisphere.

Usage:
    python .github/workflows/generate_moon.py                  # now (UTC)
    python .github/workflows/generate_moon.py 2026-12-24T00:00 # any UTC instant
"""
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import ephem

# Principal phases are instants; a +/- 1 day window keeps the label useful at a daily cadence
PRINCIPAL_WINDOW_D = 1.0
AU_KM = 149_597_870.7
# Write next to README.md (repo root) whatever the working directory is
OUT_PATH = Path(__file__).resolve().parents[2] / "moon.svg"

# Approximate mare centres (x east-right, y north-up, in Moon radii) and radii, for texture only
MARIA = [
    (-0.55, 0.15, 0.30),  # Oceanus Procellarum
    (-0.25, 0.55, 0.24),  # Mare Imbrium
    (0.25, 0.45, 0.17),   # Mare Serenitatis
    (0.40, 0.15, 0.19),   # Mare Tranquillitatis
    (0.70, 0.30, 0.11),   # Mare Crisium
    (0.63, -0.10, 0.12),  # Mare Fecunditatis
    (0.43, -0.27, 0.09),  # Mare Nectaris
    (-0.20, -0.35, 0.14), # Mare Nubium
]


def moon_state(when):
    # PyEphem expects naive UTC datetimes
    d = ephem.Date(when.astimezone(timezone.utc).replace(tzinfo=None))
    moon = ephem.Moon(d)

    k = moon.moon_phase
    age_d = d - ephem.previous_new_moon(d)
    next_full = ephem.next_full_moon(d)
    next_new = ephem.next_new_moon(d)
    # Waxing until the next full Moon arrives before the next new Moon stops being true
    waxing = next_full < next_new

    principal = {
        "New Moon": (ephem.previous_new_moon(d), next_new),
        "First Quarter": (ephem.previous_first_quarter_moon(d), ephem.next_first_quarter_moon(d)),
        "Full Moon": (ephem.previous_full_moon(d), next_full),
        "Last Quarter": (ephem.previous_last_quarter_moon(d), ephem.next_last_quarter_moon(d)),
    }
    name = None
    for label, (prev, nxt) in principal.items():
        if min(d - prev, nxt - d) <= PRINCIPAL_WINDOW_D:
            name = label
            break
    if name is None:
        name = f"{'Waxing' if waxing else 'Waning'} {'Crescent' if k < 0.5 else 'Gibbous'}"

    return {
        "name": name,
        "k": k,
        "waxing": waxing,
        "age_d": age_d,
        "constellation": ephem.constellation(moon)[1],
        "dist_km": moon.earth_distance * AU_KM,
        "diam_arcmin": moon.size / 60.0,
        "next_full": next_full.datetime(),
        "next_new": next_new.datetime(),
    }


def lit_path(cx, cy, r, k, waxing):
    """SVG path of the sunlit part of the disk for illuminated fraction k."""
    # The terminator is a great circle seen in projection: a half-ellipse with x semi-axis r|2k - 1|
    a = r * abs(2 * k - 1)
    gibbous = k > 0.5
    # Lit limb is on the right while waxing (Northern Hemisphere view); sweep flags follow from that
    limb_sweep = 1 if waxing else 0
    term_sweep = int(gibbous) if waxing else int(not gibbous)
    return (
        f"M {cx:.2f} {cy - r:.2f} "
        f"A {r:.2f} {r:.2f} 0 0 {limb_sweep} {cx:.2f} {cy + r:.2f} "
        f"A {a:.2f} {r:.2f} 0 0 {term_sweep} {cx:.2f} {cy - r:.2f} Z"
    )


def render(state, when):
    cx, cy, r = 70, 70, 46
    path = lit_path(cx, cy, r, state["k"], state["waxing"])
    maria = "\n    ".join(
        f'<circle cx="{cx + x * r:.1f}" cy="{cy - y * r:.1f}" r="{s * r:.1f}"/>' for x, y, s in MARIA
    )
    km = f"{state['dist_km']:,.0f}".replace(",", " ")
    stamp = f"{when.day} {when:%b %Y %H:%M} UTC"
    full = f"{state['next_full'].day} {state['next_full']:%b}"
    new = f"{state['next_new'].day} {state['next_new']:%b}"
    illum = state["k"] * 100

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="480" height="140" viewBox="0 0 480 140"
     role="img" aria-labelledby="t d">
  <title id="t">Moon phase: {state['name']}</title>
  <desc id="d">{state['name']}, {illum:.1f}% illuminated, age {state['age_d']:.1f} days, in {state['constellation']}. Computed {stamp}.</desc>
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#070b1a"/>
      <stop offset="1" stop-color="#101a3a"/>
    </linearGradient>
    <radialGradient id="glow" cx="0.5" cy="0.5" r="0.5">
      <stop offset="0.6" stop-color="#cfd8ff" stop-opacity="0.18"/>
      <stop offset="1" stop-color="#cfd8ff" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="lit"><path d="{path}"/></clipPath>
    <filter id="soft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="2.2"/></filter>
  </defs>
  <rect width="480" height="140" rx="12" fill="url(#bg)"/>
  <rect x="0.5" y="0.5" width="479" height="139" rx="11.5" fill="none" stroke="#2a3766"/>
  <g fill="#ffffff">
    <circle cx="150" cy="12" r="0.9" opacity="0.5"/><circle cx="252" cy="134" r="0.7" opacity="0.4"/>
    <circle cx="300" cy="10" r="1.0" opacity="0.6"/><circle cx="404" cy="133" r="0.8" opacity="0.35"/>
    <circle cx="438" cy="16" r="1.1" opacity="0.55"/><circle cx="462" cy="112" r="0.7" opacity="0.4"/>
    <circle cx="18" cy="128" r="0.8" opacity="0.45"/><circle cx="460" cy="58" r="0.6" opacity="0.3"/>
  </g>

  <circle cx="{cx}" cy="{cy}" r="{r + 14}" fill="url(#glow)"/>
  <!-- night side, faintly earthlit -->
  <circle cx="{cx}" cy="{cy}" r="{r}" fill="#1c2236"/>
  <!-- day side -->
  <path d="{path}" fill="#ece7d6"/>
  <g clip-path="url(#lit)">
    <g fill="#8a8574" opacity="0.42" filter="url(#soft)">
    {maria}
    </g>
  </g>
  <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#3a4570" stroke-width="0.8"/>

  <g font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace">
    <text x="140" y="36" font-size="17" font-weight="700" fill="#e8eeff">{state['name']}</text>
    <text x="140" y="60" font-size="12" fill="#9fb0e0">Illuminated {illum:.1f} %  ·  age {state['age_d']:.1f} d</text>
    <text x="140" y="79" font-size="12" fill="#9fb0e0">In {state['constellation']}  ·  {km} km  ·  {state['diam_arcmin']:.1f}′</text>
    <text x="140" y="98" font-size="12" fill="#9fb0e0">Next full {full}  ·  next new {new}</text>
    <text x="140" y="124" font-size="10" fill="#56679a">geocentric · north up · {stamp}</text>
  </g>
</svg>
"""


def main():
    if len(sys.argv) > 1:
        when = datetime.fromisoformat(sys.argv[1]).replace(tzinfo=timezone.utc)
    else:
        when = datetime.now(timezone.utc)

    state = moon_state(when)
    OUT_PATH.write_text(render(state, when), encoding="utf-8")
    print(
        f"{state['name']} - {state['k'] * 100:.1f}% illuminated, "
        f"age {state['age_d']:.2f} d, in {state['constellation']} -> {OUT_PATH}"
    )


if __name__ == "__main__":
    main()
