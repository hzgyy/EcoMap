const trails = [
  {
    slug: "mount-si",
    name: "Mount Si",
    photo: "assets/trails/mount-si.jpg",
    path: "M9 84 C20 74 18 57 31 53 S39 31 52 34 64 54 74 46 79 19 101 13",
    start: [9, 84],
    end: [101, 13],
    detail: "A trail page is ready for your future Mount Si content.",
  },
  {
    slug: "twin-falls",
    name: "Twin Falls",
    photo: "assets/trails/twin-falls.jpg",
    path: "M9 23 C24 27 20 43 34 44 S48 31 56 43 63 68 78 64 87 46 101 48",
    start: [9, 23],
    end: [101, 48],
    detail: "A trail page is ready for your future Twin Falls content.",
  },
  {
    slug: "rattlesnake",
    name: "Rattlesnake",
    photo: "assets/trails/rattlesnake.jpg",
    path: "M9 84 C18 68 30 75 32 60 S44 53 48 43 47 26 59 28 70 45 78 34 87 18 101 13",
    start: [9, 84],
    end: [101, 13],
    detail: "A trail page is ready for your future Rattlesnake content.",
  },
  {
    slug: "wallace-fall",
    name: "Wallace Fall",
    photo: "assets/trails/wallace-falls.jpg",
    path: "M9 72 C20 74 27 61 34 67 S44 85 54 73 60 45 71 48 82 65 88 43 91 24 101 17",
    start: [9, 72],
    end: [101, 17],
    detail: "A trail page is ready for your future Wallace Fall content.",
  },
];

const trailGrid = document.querySelector("#trail-grid");

if (trailGrid) {
  trailGrid.innerHTML = trails.map(renderTrailCard).join("");
}

const routeContent = document.querySelector("#route-content");

if (routeContent) {
  const slug = new URLSearchParams(window.location.search).get("trail");
  const selectedTrail = trails.find((trail) => trail.slug === slug);

  document.title = selectedTrail
    ? `${selectedTrail.name} — Beyond Hiking`
    : "Trail not found — Beyond Hiking";
  routeContent.innerHTML = selectedTrail
    ? renderTrailDetail(selectedTrail)
    : renderMissingTrail();
}

function renderTrailCard(trail) {
  return `
    <a
      class="trail-card"
      href="route.html?trail=${trail.slug}"
      style="--trail-photo: url('${trail.photo}')"
      aria-label="Explore ${trail.name}"
    >
      <svg class="trail-art" viewBox="0 0 110 100" role="img" aria-label="A sketch of the ${trail.name} trail">
        <path class="fine" d="M8 70c19-19 36-26 52-20s24 18 43 5M12 81c21-16 35-20 53-13s22 13 37 4" />
        <path d="${trail.path}" />
        <circle cx="${trail.start[0]}" cy="${trail.start[1]}" r="3.3" />
        <circle cx="${trail.end[0]}" cy="${trail.end[1]}" r="4.3" />
      </svg>
      <span class="trail-name">${trail.name}</span>
    </a>
  `;
}

function renderTrailDetail(trail) {
  return `
    <a class="detail-back" href="index.html#trails">All trails</a>
    <div class="detail-mark" aria-hidden="true">✳</div>
    <p class="eyebrow">A SEATTLE AREA TRAIL</p>
    <h1 id="trail-title">${trail.name}</h1>
    <svg class="detail-curve" viewBox="0 0 110 100" aria-hidden="true">
      <path d="${trail.path}" />
    </svg>
    <p>${trail.detail}</p>
    <div class="detail-slot">YOUR TRAIL SCRIPT CAN BE CONNECTED HERE</div>
  `;
}

function renderMissingTrail() {
  return `
    <a class="detail-back" href="index.html#trails">All trails</a>
    <h1 id="trail-title">Trail not found</h1>
    <p>Please choose one of the available trails.</p>
  `;
}
