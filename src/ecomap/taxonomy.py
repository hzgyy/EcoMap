"""Raw iconic taxon keys, labels, and fixed colors shared by map and controls."""

from hashlib import sha256

TAXONOMY = {
    "Plantae": ("Plants", (42, 145, 75)),
    "Fungi": ("Fungi", (153, 92, 190)),
    "Aves": ("Birds", (40, 122, 200)),
    "Mammalia": ("Mammals", (185, 100, 48)),
    "Reptilia": ("Reptiles", (126, 142, 42)),
    "Amphibia": ("Amphibians", (0, 155, 145)),
    "Actinopterygii": ("Ray-finned fishes", (45, 159, 203)),
    "Insecta": ("Insects", (222, 152, 35)),
    "Arachnida": ("Arachnids", (195, 73, 89)),
    "Mollusca": ("Molluscs", (219, 117, 150)),
    "Animalia": ("Other animals", (121, 111, 99)),
    "Protozoa": ("Protozoa", (89, 115, 180)),
    "Chromista": ("Chromista", (167, 136, 51)),
    "Unknown": ("Unknown", (128, 137, 148)),
}
FALLBACK_COLORS = ((65, 145, 170), (180, 95, 160), (170, 130, 65), (95, 145, 95))


def category_key(value):
    """Normalize a raw taxon category, using Unknown for blank values."""
    value = str(value).strip()
    return "Unknown" if not value or value.lower() == "unknown" else value


def category_label(key):
    """Return the display label for a category key."""
    return TAXONOMY.get(key, (key, None))[0]


def category_color(key):
    """Return an RGB color, with a stable fallback for new categories."""
    if key in TAXONOMY:
        return list(TAXONOMY[key][1])
    index = int(sha256(key.encode()).hexdigest()[:8], 16) % len(FALLBACK_COLORS)
    return list(FALLBACK_COLORS[index])


def ordered_categories(values):
    """Sort unique categories in display order."""
    order = {key: index for index, key in enumerate(TAXONOMY)}
    return sorted(set(values), key=lambda key: (order.get(key, len(order)), key))
