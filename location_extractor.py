"""Location extraction helpers for job descriptions and scraped text."""

from __future__ import annotations

import re
from typing import Optional

_MISSING_LOCATION_MARKERS = {
    "",
    "not specified",
    "unknown",
    "no location",
    "location unknown",
    "multiple locations",
    "multiple location",
    "2 locations",
    "3 locations",
}

_REMOTE_RE = re.compile(
    r"\b(remote|us-remote|work\s+from\s+home|work\s+remotely|distributed|anywhere)\b",
    re.IGNORECASE,
)

_CITY_STATE_RE = re.compile(
    r"\b([A-Z][a-z]+(?:[\s-][A-Z][a-z]+){0,3}),\s*([A-Z]{2})\b"
)

_LABEL_PATTERNS = [
    re.compile(r"\bwork\s+location\s*[:\-]\s*([^\n\r|]+)", re.IGNORECASE),
    re.compile(r"\blocation\s*[:\-]\s*([^\n\r|]+)", re.IGNORECASE),
    re.compile(r"\bbased\s+in\s+([^\n\r|.;]+)", re.IGNORECASE),
    re.compile(r"\bposition\s+located\s+(?:at|in)\s+([^\n\r|.;]+)", re.IGNORECASE),
    re.compile(r"\blocated\s+(?:at|in)\s+([^\n\r|.;]+)", re.IGNORECASE),
]

# High-frequency defense/military location markers.
_DOD_INSTALLATIONS = {
    "hanscom afb": "Hanscom AFB, MA",
    "eglin afb": "Eglin AFB, FL",
    "hill afb": "Hill AFB, UT",
    "nellis afb": "Nellis AFB, NV",
    "andrews afb": "Andrews AFB, MD",
    "kirtland afb": "Kirtland AFB, NM",
    "langley afb": "Langley AFB, VA",
    "wright-patterson afb": "Wright-Patterson AFB, OH",
    "tinker afb": "Tinker AFB, OK",
    "edwards afb": "Edwards AFB, CA",
    "offutt afb": "Offutt AFB, NE",
    "vandenberg": "Vandenberg SFB, CA",
    "buckley": "Buckley SFB, CO",
    "peterson": "Peterson SFB, CO",
    "los angeles air force base": "Los Angeles AFB, CA",
    "fort bragg": "Fort Bragg, NC",
    "fort liberty": "Fort Liberty, NC",
    "fort belvoir": "Fort Belvoir, VA",
    "fort meade": "Fort Meade, MD",
    "fort hood": "Fort Hood, TX",
    "fort cavazos": "Fort Cavazos, TX",
    "fort bliss": "Fort Bliss, TX",
    "fort gordon": "Fort Gordon, GA",
    "fort eisenhower": "Fort Eisenhower, GA",
    "fort irwin": "Fort Irwin, CA",
    "fort leavenworth": "Fort Leavenworth, KS",
    "fort campbell": "Fort Campbell, KY",
    "camp pendleton": "Camp Pendleton, CA",
    "camp lejeune": "Camp Lejeune, NC",
    "camp smith": "Camp Smith, HI",
    "naval base san diego": "San Diego, CA",
    "naval station norfolk": "Norfolk, VA",
    "norfolk naval": "Norfolk, VA",
    "navsea": "Washington, DC",
    "navwar": "San Diego, CA",
    "niwc pacific": "San Diego, CA",
    "niwc atlantic": "Charleston, SC",
    "navair": "Patuxent River, MD",
    "patuxent river": "Patuxent River, MD",
    "redstone arsenal": "Huntsville, AL",
    "aberdeen proving ground": "Aberdeen, MD",
    "yuma proving ground": "Yuma, AZ",
    "joint base andrews": "Andrews AFB, MD",
    "joint base lewis-mcchord": "Tacoma, WA",
    "joint base pearl harbor-hickam": "Honolulu, HI",
    "johns hopkins apl": "Laurel, MD",
    "pentagon": "Arlington, VA",
}


def location_is_missing(location: Optional[str]) -> bool:
    """Return True when location value is empty or a placeholder marker."""
    if location is None:
        return True
    return location.strip().lower() in _MISSING_LOCATION_MARKERS


def _clean_candidate(raw: Optional[str]) -> Optional[str]:
    text = re.sub(r"\s+", " ", (raw or "")).strip().strip(".,;:-")
    if not text:
        return None

    # Strip common trailing metadata if the scrape merged fields on one line.
    text = re.split(
        r"\b(travel|clearance|salary|department|employment\s*type|job\s*type|shift)\s*:",
        text,
        maxsplit=1,
        flags=re.IGNORECASE,
    )[0].strip().strip(".,;:-")

    if not text:
        return None

    if _REMOTE_RE.search(text):
        return "Remote"

    if text.lower().endswith(", afb"):
        text = re.sub(r",\s*afb$", " AFB", text, flags=re.IGNORECASE)

    city_state = _CITY_STATE_RE.search(text)
    if city_state:
        return f"{city_state.group(1)}, {city_state.group(2)}"

    if len(text) > 100:
        return None

    return text


def extract_location_from_description(text: str) -> Optional[str]:
    """Extract a best-effort location string from unstructured description text.

    Priority:
      A. Explicit labels
      B. City, ST pattern in the first 500 chars
      C. Known military/DoD installation names
      D. Remote indicators
    """
    if not text:
        return None

    normalized = re.sub(r"\s+", " ", text).strip()
    if len(normalized) < 20:
        return None

    # Priority A: explicit labels.
    for pattern in _LABEL_PATTERNS:
        match = pattern.search(normalized)
        if not match:
            continue
        candidate = _clean_candidate(match.group(1))
        if candidate:
            return candidate

    # Priority B: City, ST pattern near the top.
    head = normalized[:500]
    city_state = _CITY_STATE_RE.search(head)
    if city_state:
        return f"{city_state.group(1)}, {city_state.group(2)}"

    # Priority C: known military / DoD locations.
    low = normalized.lower()
    for marker, canonical in _DOD_INSTALLATIONS.items():
        if marker in low:
            return canonical

    # Priority D: remote signal.
    if _REMOTE_RE.search(normalized):
        return "Remote"

    return None

