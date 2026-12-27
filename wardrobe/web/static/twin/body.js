// Estimates the measurements of a person and shapes a body that has them. No page and no 3D library in here.
// The same formulas as in wardrobe/twin/statistics.py and shape.py, which made the model file.

function unpack(text, Type) {
  const bytes = Uint8Array.from(atob(text), (character) => character.charCodeAt(0));
  return new Type(bytes.buffer);
}

/** Turn the JSON from /twin/model into numbers. */
export function decodeModel(raw) {
  const bodies = Object.fromEntries(Object.entries(raw.bodies).map(([sex, body]) => [sex, {
    ...body, mean: unpack(body.mean, Int16Array), directions: unpack(body.directions, Int16Array), parts: unpack(body.parts, Uint8Array),
  }]));
  return { measures: raw.measures, faces: unpack(raw.faces, Uint16Array), bodies };
}

/**
 * Estimated measurements in cm as {chest: {value, error}, ...}. error is one standard deviation: about two of three
 * people with this height and weight are closer than that. known holds what the person measured, such as {waist: 84}.
 */
export function estimate(model, { sex, height, weight, known = {} }) {
  const { weights, covariance } = model.bodies[sex];
  const h = (height - 170) / 10;
  const w = (weight - 75) / 15;
  const features = [1, h, w, h * h, h * w, w * w];
  const mean = model.measures.map((_, column) => features.reduce((sum, value, row) => sum + value * weights[row][column], 0));
  let spread = covariance.map((row) => [...row]);
  for (const [name, value] of Object.entries(known)) {
    const column = model.measures.indexOf(name);
    // A known measurement moves the others the way they vary together in real people, and makes them more certain.
    const gain = spread.map((row) => row[column] / spread[column][column]);
    const surprise = value - mean[column];
    const before = spread;
    spread = before.map((row, i) => row.map((cell, j) => (i === column || j === column ? 0 : cell - gain[i] * before[column][j])));
    gain.forEach((share, i) => { mean[i] += share * surprise; });
  }
  return Object.fromEntries(model.measures.map((name, i) => [name, { value: mean[i], error: Math.sqrt(Math.max(spread[i][i], 0)) }]));
}

/** Length of a tape around the body in cm. */
function ringLength(points, { a, b, t }) {
  let length = 0;
  let previous = null;
  for (let i = 0; i <= a.length; i += 1) {
    const k = i % a.length; // one step more than points, to close the ring
    const point = [0, 1, 2].map((axis) => points[a[k] * 3 + axis] * (1 - t[k]) + points[b[k] * 3 + axis] * t[k]);
    if (previous) length += Math.hypot(point[0] - previous[0], point[1] - previous[1], point[2] - previous[2]);
    previous = point;
  }
  return length * 100;
}

/** Measure a body with the tape from the model file. Order: height first, then as in model.measures. */
export function measureBody(body, points) {
  let floor = Infinity;
  let top = -Infinity;
  for (let i = 1; i < points.length; i += 3) {
    if (points[i] < floor) floor = points[i];
    if (points[i] > top) top = points[i];
  }
  const [left, right] = body.shoulders.map((index) => index * 3);
  return [
    (top - floor) * 100,
    ...Object.values(body.rings).map((ring) => ringLength(points, ring)),
    (points[body.crotch * 3 + 1] - floor) * 100,
    Math.hypot(points[left] - points[right], points[left + 1] - points[right + 1], points[left + 2] - points[right + 2]) * 100,
  ];
}

/** The points of a body with these measurements, as x, y, z in metres with y pointing up. */
export function shapeBody(body, wanted, rounds = 6) {
  const points = new Float32Array(body.mean.length);
  const asked = [...wanted];
  for (let round = 0; round < rounds; round += 1) {
    for (let i = 0; i < points.length; i += 1) points[i] = body.mean[i] / 1e4;
    asked.forEach((value, measure) => {
      const factor = (value - body.average[measure]) * body.scales[measure];
      const start = measure * points.length;
      for (let i = 0; i < points.length; i += 1) points[i] += factor * body.directions[start + i];
    });
    // Girths are not exactly linear, so ask for a little more or less until the tape shows the wanted value.
    measureBody(body, points).forEach((value, measure) => { asked[measure] += wanted[measure] - value; });
  }
  return points;
}
