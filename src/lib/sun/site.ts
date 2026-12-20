// Where the plot is, for the sun. Kept at city level on purpose (about 10 km):
// sunrise and sunset move by seconds, and no exact address is in the code or the
// built app. For the exact spot, put VITE_SITE_LAT / VITE_SITE_LON in .env.local
// (gitignored), but note that values there are still bundled into a build.
const envNumber = (value: string | undefined, fallback: number) => {
  const n = Number(value);
  return value && Number.isFinite(n) ? n : fallback;
};

export const SITE = {
  lat: envNumber(import.meta.env.VITE_SITE_LAT, 54.7),
  lon: envNumber(import.meta.env.VITE_SITE_LON, 56.2),
  utcOffsetMin: 5 * 60, // UTC+5 all year (no daylight saving)
  // True bearing of the plan's "up" (-z), measured from the satellite image
  planNorthBearing: 17,
};
