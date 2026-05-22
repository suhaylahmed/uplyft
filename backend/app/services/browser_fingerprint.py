"""
Browser Fingerprint Generator — anti-detection identity profiles.

Generates realistic browser fingerprints that include:
- User-Agent strings (Chrome/Firefox/Edge on Windows/Mac/Linux)
- Viewport dimensions (common screen resolutions)
- Timezone identifiers
- Language/locale strings
- WebGL renderer info
- Navigator platform strings

Each fingerprint is a complete, internally-consistent identity assigned
to a long-lived browser context to avoid detection.
"""

import random
from dataclasses import dataclass, field
from typing import List, Optional


# ---------------------------------------------------------------------------
# Realistic User-Agent strings (updated quarterly)
# ---------------------------------------------------------------------------

_CHROME_VERSIONS = [
    "124.0.0.0", "123.0.0.0", "122.0.0.0", "121.0.0.0",
    "120.0.0.0", "119.0.0.0", "125.0.0.0", "126.0.0.0",
]

_USER_AGENTS: List[str] = [
    # Chrome on Windows 10/11
    *(
        f"Mozilla/5.0 (Windows NT {nt}; Win64; x64) "
        f"AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{v} Safari/537.36"
        for v in _CHROME_VERSIONS
        for nt in ("10.0", "11.0")
    ),
    # Chrome on macOS
    *(
        f"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        f"AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{v} Safari/537.36"
        for v in _CHROME_VERSIONS
    ),
    # Firefox on Windows
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:124.0) Gecko/20100101 Firefox/124.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:123.0) Gecko/20100101 Firefox/123.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:122.0) Gecko/20100101 Firefox/122.0",
    # Firefox on macOS
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:124.0) Gecko/20100101 Firefox/124.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:123.0) Gecko/20100101 Firefox/123.0",
    # Edge on Windows
    *(
        f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        f"AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{v} Safari/537.36 Edg/{v}"
        for v in _CHROME_VERSIONS[:4]
    ),
]

# ---------------------------------------------------------------------------
# Viewport sizes — common desktop resolutions
# ---------------------------------------------------------------------------

_VIEWPORTS = [
    {"width": 1920, "height": 1080},
    {"width": 1366, "height": 768},
    {"width": 1536, "height": 864},
    {"width": 1440, "height": 900},
    {"width": 1280, "height": 720},
    {"width": 1600, "height": 900},
    {"width": 2560, "height": 1440},
    {"width": 1280, "height": 800},
    {"width": 1680, "height": 1050},
    {"width": 1920, "height": 1200},
]

# ---------------------------------------------------------------------------
# Timezones — US-heavy (most LinkedIn job searches are US-based)
# ---------------------------------------------------------------------------

_TIMEZONES = [
    "America/New_York",
    "America/Chicago",
    "America/Denver",
    "America/Los_Angeles",
    "America/Phoenix",
    "America/Anchorage",
    "Pacific/Honolulu",
    "America/Toronto",
    "Europe/London",
    "Europe/Berlin",
    "Asia/Kolkata",
    "Asia/Tokyo",
    "Australia/Sydney",
]

# ---------------------------------------------------------------------------
# Language / Locale pairs
# ---------------------------------------------------------------------------

_LOCALES = [
    "en-US",
    "en-GB",
    "en-CA",
    "en-AU",
    "en-IN",
]

# ---------------------------------------------------------------------------
# Platform strings (must match UA)
# ---------------------------------------------------------------------------

_PLATFORMS = {
    "Windows": "Win32",
    "Macintosh": "MacIntel",
    "Linux": "Linux x86_64",
}


@dataclass
class BrowserFingerprint:
    """A complete browser identity profile."""

    user_agent: str
    viewport: dict
    timezone_id: str
    locale: str
    platform: str
    color_depth: int = 24
    device_scale_factor: float = 1.0
    has_touch: bool = False
    is_mobile: bool = False
    # Extra JS navigator overrides
    hardware_concurrency: int = 8
    device_memory: int = 8
    max_touch_points: int = 0
    webgl_vendor: str = "Google Inc. (Intel)"
    webgl_renderer: str = "ANGLE (Intel, Intel(R) UHD Graphics 630, OpenGL 4.5)"

    def to_context_options(self) -> dict:
        """Convert to Playwright browser context options."""
        return {
            "user_agent": self.user_agent,
            "viewport": self.viewport,
            "locale": self.locale,
            "timezone_id": self.timezone_id,
            "color_scheme": random.choice(["light", "dark", "no-preference"]),
            "device_scale_factor": self.device_scale_factor,
            "has_touch": self.has_touch,
            "is_mobile": self.is_mobile,
        }


def generate_fingerprint() -> BrowserFingerprint:
    """Generate a randomized but internally-consistent browser fingerprint."""
    ua = random.choice(_USER_AGENTS)

    # Derive platform from UA
    if "Windows" in ua:
        platform = _PLATFORMS["Windows"]
    elif "Macintosh" in ua:
        platform = _PLATFORMS["Macintosh"]
    else:
        platform = _PLATFORMS["Linux"]

    viewport = random.choice(_VIEWPORTS)
    scale = random.choice([1.0, 1.25, 1.5, 2.0])
    hw_concurrency = random.choice([4, 8, 12, 16])
    dev_memory = random.choice([4, 8, 16, 32])

    return BrowserFingerprint(
        user_agent=ua,
        viewport=viewport,
        timezone_id=random.choice(_TIMEZONES),
        locale=random.choice(_LOCALES),
        platform=platform,
        device_scale_factor=scale,
        hardware_concurrency=hw_concurrency,
        device_memory=dev_memory,
        webgl_vendor=random.choice([
            "Google Inc. (Intel)",
            "Google Inc. (NVIDIA)",
            "Google Inc. (AMD)",
        ]),
        webgl_renderer=random.choice([
            "ANGLE (Intel, Intel(R) UHD Graphics 630, OpenGL 4.5)",
            "ANGLE (NVIDIA, NVIDIA GeForce GTX 1650, OpenGL 4.5)",
            "ANGLE (AMD, AMD Radeon RX 580, OpenGL 4.5)",
            "ANGLE (Intel, Intel(R) Iris(TM) Plus Graphics, OpenGL 4.1)",
        ]),
    )


def generate_fingerprints(count: int = 3) -> List[BrowserFingerprint]:
    """Generate multiple unique fingerprints for a browser pool."""
    fingerprints = []
    used_uas: set = set()
    for _ in range(count):
        for _attempt in range(20):
            fp = generate_fingerprint()
            if fp.user_agent not in used_uas:
                used_uas.add(fp.user_agent)
                fingerprints.append(fp)
                break
        else:
            fingerprints.append(generate_fingerprint())
    return fingerprints
