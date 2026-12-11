"""Scoped styles for category filters using the map's shared palette."""

from ecomap.taxonomy import category_color, category_label


def category_filter_css(categories):
    rules = []
    for category in categories:
        rgb = category_color(category)
        channels = [value / 255 for value in rgb]
        linear = [value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4
                  for value in channels]
        luminance = sum(value * weight for value, weight in zip(linear, (0.2126, 0.7152, 0.0722)))
        foreground = "#000" if luminance > 0.179 else "#fff"
        # CSS escapes keep arbitrary labels safe inside selectors and style tags.
        label = '"' + "".join(f"\\{ord(char):x} " for char in category_label(category)) + '"'
        # Support both native Streamlit tags and older BaseWeb multiselects.
        selectors = (
            f'.st-key-category-filter [data-tag][aria-label={label}]',
            f'.st-key-category-filter [data-baseweb="tag"]:has([title={label}])',
        )
        rules.append(f'{", ".join(selectors)} {{ background-color: rgb({", ".join(map(str, rgb))}); color: {foreground}; }}')
    rules.append("""
        .st-key-category-filter [data-tag] button,
        .st-key-category-filter [data-baseweb="tag"] [role="button"] {
            color: inherit;
        }
    """)
    return "\n".join(rules)
