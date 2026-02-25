"""
JuicySMS Service IDs & Country Codes

⚠️  Service IDs can change! To get the latest IDs:
    1. Log into https://juicysms.com
    2. Go to your Account page
    3. Click "Show API ID's On Service Page"
    4. The service ID will appear next to each service name

The IDs below are common ones for reference. Update them if they
don't match your dashboard.
"""

# ─── Popular Service IDs (verify on your dashboard!) ──────────────
SERVICES = {
    # Social Media
    "whatsapp":     1,
    "telegram":     2,
    "instagram":    3,
    "facebook":     4,
    "twitter":      5,
    "tiktok":       6,
    "snapchat":     7,
    "discord":      8,

    # Tech / Email
    "google":       9,
    "microsoft":    10,
    "apple":        11,
    "yahoo":        12,
    "amazon":       13,

    # Ride / Delivery
    "uber":         14,
    "lyft":         15,
    "doordash":     16,

    # Dating
    "tinder":       17,
    "bumble":       18,

    # Finance
    "paypal":       19,
    "cashapp":      20,
    "venmo":        21,

    # Messaging
    "signal":       22,
    "viber":        23,
    "line":         24,

    # Other
    "spotify":      25,
    "netflix":      26,
    "linkedin":     27,
    "openai":       28,
}

# ─── Supported Countries ──────────────────────────────────────────
COUNTRIES = {
    "usa":          "USA",
    "us":           "USA",
    "united states":"USA",
    "netherlands":  "NL",
    "nl":           "NL",
    "uk":           "UK",
    "united kingdom": "UK",
    "england":      "UK",
    "gb":           "UK",
}


def resolve_service(name_or_id) -> int:
    """
    Resolve a service name (e.g. 'whatsapp') or numeric ID to the integer service ID.
    """
    if isinstance(name_or_id, int):
        return name_or_id
    try:
        return int(name_or_id)
    except ValueError:
        pass

    key = str(name_or_id).lower().strip()
    if key in SERVICES:
        return SERVICES[key]

    raise ValueError(
        f"Unknown service '{name_or_id}'. Use a numeric ID or one of: "
        f"{', '.join(sorted(SERVICES.keys()))}"
    )


def resolve_country(name_or_code) -> str:
    """
    Resolve a country name/code to the API country code (USA, NL, UK).
    """
    key = str(name_or_code).lower().strip()
    if key in COUNTRIES:
        return COUNTRIES[key]
    # If already uppercase and looks like a code, pass through
    upper = name_or_code.upper().strip()
    if upper in ("USA", "NL", "UK"):
        return upper
    raise ValueError(
        f"Unknown country '{name_or_code}'. Use: USA, NL, or UK"
    )

