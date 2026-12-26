/**
 * The example tire sets shown on the landing page.
 *
 * Every set is a real photograph Sam took of real tires, from one folder of his. None of them is for
 * sale and none is claimed to be in stock; they show a driver the kind of set the site can look for.
 * The size comes from the name Sam gave the folder and is only written when that name states it - a
 * guessed size on a card is exactly the invented number the copy rules forbid. The set named only
 * "Efficient grip" therefore carries no size.
 *
 * The files live under `public/examples/<id>/`. They are resized, re-encoded copies: no original is in
 * this repository, and re-encoding from decoded pixels strips the GPS coordinates the phone wrote.
 * Provenance for every folder is in `docs/IMAGE_LOG.md`.
 *
 * Order here is the order the plan of record reads them in; the page rotates the order by date, so
 * what leads on any given day differs. Nothing in this file may state condition, price, stock or tread.
 */
export const EXAMPLE_TIRES = [
  {
    id: "bridgestone-dueler-225-65r17",
    size: "225/65R17",
    photos: [
      { src: "/examples/bridgestone-dueler-225-65r17/1.webp", width: 760, height: 1013, alt: "One tire standing upright on asphalt with trees behind it" },
      { src: "/examples/bridgestone-dueler-225-65r17/2.webp", width: 760, height: 1013, alt: "A single tire seen from above, lying on asphalt" },
      { src: "/examples/bridgestone-dueler-225-65r17/3.webp", width: 760, height: 1013, alt: "Four tires leaning together on asphalt in sunlight" },
      { src: "/examples/bridgestone-dueler-225-65r17/4.webp", width: 760, height: 1013, alt: "A single tire leaning on asphalt with its shadow beside it" },
      { src: "/examples/bridgestone-dueler-225-65r17/5.webp", width: 760, height: 1013, alt: "A close look along the tread of a tire" },
      { src: "/examples/bridgestone-dueler-225-65r17/6.webp", width: 760, height: 1013, alt: "Several tires stacked and leaning on asphalt" },
    ],
  },
  {
    id: "goodyear-fuelmax-225-55r17",
    size: "225/55R17",
    photos: [
      { src: "/examples/goodyear-fuelmax-225-55r17/1.webp", width: 760, height: 1013, alt: "One tire leaning at an angle on asphalt" },
      { src: "/examples/goodyear-fuelmax-225-55r17/2.webp", width: 760, height: 1013, alt: "A single tire seen from above on paving stones" },
      { src: "/examples/goodyear-fuelmax-225-55r17/3.webp", width: 760, height: 1013, alt: "A close look along the tread of a tire" },
      { src: "/examples/goodyear-fuelmax-225-55r17/4.webp", width: 760, height: 1013, alt: "One tire leaning upright on asphalt in daylight" },
      { src: "/examples/goodyear-fuelmax-225-55r17/5.webp", width: 760, height: 1013, alt: "The edge of a tire showing tread and sidewall" },
      { src: "/examples/goodyear-fuelmax-225-55r17/6.webp", width: 760, height: 1013, alt: "Several tires stacked with their treads showing" },
    ],
  },
  {
    id: "turanza-225-55r17",
    size: "225/55R17",
    photos: [
      { src: "/examples/turanza-225-55r17/1.webp", width: 760, height: 1013, alt: "Two tires leaning together on asphalt" },
      { src: "/examples/turanza-225-55r17/2.webp", width: 760, height: 1013, alt: "A single tire seen from above on asphalt" },
      { src: "/examples/turanza-225-55r17/3.webp", width: 760, height: 1013, alt: "Tires standing against the door of a garage" },
      { src: "/examples/turanza-225-55r17/4.webp", width: 760, height: 1013, alt: "One tire at an angle on gravel, tread and sidewall showing" },
      { src: "/examples/turanza-225-55r17/5.webp", width: 760, height: 1013, alt: "One tire standing upright on gravel" },
      { src: "/examples/turanza-225-55r17/6.webp", width: 760, height: 1013, alt: "Several tires stacked against a wall" },
    ],
  },
  {
    id: "jan17-225-55r17",
    size: "225/55R17",
    photos: [
      { src: "/examples/jan17-225-55r17/1.webp", width: 760, height: 1013, alt: "A row of tires leaning outside on gravel in sunlight" },
      { src: "/examples/jan17-225-55r17/2.webp", width: 760, height: 1013, alt: "A single tire seen from above on asphalt" },
      { src: "/examples/jan17-225-55r17/3.webp", width: 760, height: 1013, alt: "Four tires stacked and leaning on a driveway" },
      { src: "/examples/jan17-225-55r17/4.webp", width: 760, height: 1013, alt: "A single tire leaning on asphalt in daylight" },
      { src: "/examples/jan17-225-55r17/5.webp", width: 760, height: 1013, alt: "Several tires stacked at an angle on asphalt" },
      { src: "/examples/jan17-225-55r17/6.webp", width: 760, height: 1013, alt: "A close look along the tread of a tire" },
    ],
  },
  {
    id: "efficientgrip-225-55r17",
    size: "225/55R17",
    photos: [
      { src: "/examples/efficientgrip-225-55r17/1.webp", width: 760, height: 1013, alt: "One whole tire at an angle, tread and sidewall showing" },
      { src: "/examples/efficientgrip-225-55r17/2.webp", width: 760, height: 1013, alt: "A close look along the tread of a tire" },
      { src: "/examples/efficientgrip-225-55r17/3.webp", width: 760, height: 1013, alt: "A set of tires standing in a line outdoors" },
      { src: "/examples/efficientgrip-225-55r17/4.webp", width: 760, height: 1013, alt: "One tire lying flat on asphalt with its sidewall facing up" },
    ],
  },
  {
    id: "goodyear-205-55r16",
    size: "205/55R16",
    photos: [
      { src: "/examples/goodyear-205-55r16/1.webp", width: 760, height: 1013, alt: "Four tires leaning in a row on gravel beside a fence" },
    ],
  },
  {
    id: "efficient-grip",
    size: null,
    photos: [
      { src: "/examples/efficient-grip/1.webp", width: 760, height: 1013, alt: "Four tires leaning in a row on gravel under a clear sky" },
    ],
  },
];

/**
 * The photographs the landing page's hero turns through.
 *
 * A visitor decides in seconds whether this site is about their problem, and a photograph of real
 * tires answers that faster than any sentence. These are chosen from the sets above for how they read
 * at a glance: whole tires, a row on gravel, a garage doorway, tread close up. Every one is a supplied
 * photograph of a set that was sold, served from our own host, and none is captioned with a price, a
 * shop or a claim of stock. Provenance is in `docs/IMAGE_LOG.md`, the reasoning in
 * `docs/LANDING_TIRE_IMAGES_PLAN.md`.
 */
export const HERO_PHOTOS = [
  { src: "/examples/bridgestone-dueler-225-65r17/1.webp", width: 760, height: 1013, alt: "One tire standing upright on asphalt with trees behind it" },
  { src: "/examples/jan17-225-55r17/1.webp", width: 760, height: 1013, alt: "A row of tires leaning outside on gravel in sunlight" },
  { src: "/examples/turanza-225-55r17/3.webp", width: 760, height: 1013, alt: "Tires standing against the door of a garage" },
  { src: "/examples/goodyear-205-55r16/1.webp", width: 760, height: 1013, alt: "Four tires leaning in a row on gravel beside a fence" },
  { src: "/examples/goodyear-fuelmax-225-55r17/3.webp", width: 760, height: 1013, alt: "A close look along the tread of a tire" },
  { src: "/examples/efficient-grip/1.webp", width: 760, height: 1013, alt: "Four tires leaning in a row on gravel under a clear sky" },
];
