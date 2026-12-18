"""Scoped styles for category filters using the map's shared palette."""

from ecomap.taxonomy import category_color, category_label


def category_filter_css(categories):
    """Build scoped filter styles using the shared category colors."""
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


def category_legend_html(categories, visible):
    """Render a responsive legend with expandable, filter-aware counts."""
    from html import escape

    cards = []
    for category in categories:
        records = visible.loc[visible["category"] == category]
        names = records["scientific_name"].astype("string").str.strip().dropna()
        unique_names = names[names.ne("")].nunique()
        red, green, blue = category_color(category)
        cards.append(f"""
          <details class="eco-legend-card">
            <summary>
              <span class="eco-legend-dot" style="background:rgb({red},{green},{blue})"></span>
              <span class="eco-legend-name">{escape(category_label(category))}</span>
              <span class="eco-legend-arrow" aria-hidden="true"></span>
            </summary>
            <div class="eco-legend-stats">
              <div>Observations <strong>{len(records):,}</strong></div>
              <div>Scientific names <strong>{unique_names:,}</strong></div>
            </div>
          </details>
        """)
    return """
      <style>
        .eco-legend { margin: 12px 0 18px; color: inherit; }
        .eco-legend h3 { font-size: 1.15rem; margin: 0 0 4px; }
        .eco-legend-help { font-size: .85rem; opacity: .72; margin: 0 0 12px; }
        .eco-legend-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(min(150px, 100%), 1fr));
          gap: 8px;
          align-items: start;
        }
        .eco-legend-card {
          border: 1px solid rgba(128,128,128,.3);
          border-radius: 10px;
          overflow: hidden;
        }
        .eco-legend-card summary {
          display: flex;
          align-items: center;
          gap: 9px;
          min-height: 42px;
          padding: 8px 12px;
          cursor: pointer;
          list-style: none;
          font-size: .92rem;
          font-weight: 600;
        }
        .eco-legend-card summary::-webkit-details-marker { display: none; }
        .eco-legend-card summary:hover { background: rgba(128,128,128,.09); }
        .eco-legend-card summary:focus-visible { outline: 2px solid currentColor; outline-offset: -2px; }
        .eco-legend-dot { width: 12px; height: 12px; border-radius: 50%; flex: 0 0 12px; }
        .eco-legend-name { flex: 1; }
        .eco-legend-arrow {
          width: 7px; height: 7px;
          border-right: 1.5px solid currentColor;
          border-bottom: 1.5px solid currentColor;
          transform: rotate(45deg);
          margin: 0 3px 3px 0;
          opacity: .7;
        }
        .eco-legend-card[open] .eco-legend-arrow { transform: rotate(225deg); margin-bottom: 0; }
        .eco-legend-stats {
          border-top: 1px solid rgba(128,128,128,.22);
          padding: 8px 12px 10px;
          font-size: .8rem;
        }
        .eco-legend-stats div { display: flex; justify-content: space-between; gap: 8px; padding: 3px 0; }
      </style>
      <section class="eco-legend" aria-label="Map categories">
        <h3>Map categories</h3>
        <p class="eco-legend-help">Select a category to see counts for the current filters.</p>
        <div class="eco-legend-grid">
    """ + "".join(cards) + "</div></section>"
