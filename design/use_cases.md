# Beyond Hiking — Use Cases

## UC-01: Browse Hiking Trails

**Interaction Flow:**

1. The user opens the Beyond Hiking website.
2. The homepage displays available hiking trails around Seattle.
3. The user selects a trail of interest.

**Implementation Design:**

- Use HTML and CSS to construct and style the homepage.
- Use JavaScript to display trail information and handle user interactions.
- Organize hiking trail information collected from sources such as Washington Trails Association (WTA) and Google Maps.

## UC-02: View Trail Details

**Interaction Flow:**

1. The user clicks on a hiking trail.
2. The website navigates to the corresponding trail detail page.
3. The user views the trail information and geographic route.

**Implementation Design:**

- Use JavaScript to handle page navigation and dynamically display the selected trail information.
- Use Python and Pandas to process hiking trail data.
- Use PyDeck to visualize hiking routes and geographic information on an interactive map.
- Reuse a common HTML page structure for different hiking trails.

## UC-03: Explore Surrounding Ecology

**Interaction Flow:**

1. The user views the plant distribution surrounding the selected hiking trail.
2. The user moves the cursor across different locations along the route.
3. The map displays corresponding ecological information.
4. The user explores plant species and their geographic distribution.

**Implementation Design:**

- Obtain plant observation data from iNaturalist.
- Use Python and Pandas to clean and organize species information and geographic coordinates.
- Use PyDeck, built on deck.gl and WebGL, to integrate hiking routes and plant observations into multiple visualization layers.
- Use interactive map layers and tooltips to display relevant ecological information.
- Provide links to iNaturalist for further exploration of plant species and observations.

## UC-04: Explore Another Hiking Trail

**Interaction Flow:**

1. The user returns to the homepage.
2. The user selects another hiking trail.
3. The website displays the corresponding trail details and surrounding ecological distribution.

**Implementation Design:**

- Use HTML hyperlinks and JavaScript to support navigation between pages.
- Reuse the same visualization and data-processing components for different trails.
- Load the corresponding geographic and ecological datasets based on the selected trail.
