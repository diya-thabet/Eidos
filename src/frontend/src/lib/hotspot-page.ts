/** The most the hotspots endpoint returns at once, and it does not say how many there are in all. */
export const HOTSPOT_PAGE = 500;
export const HOTSPOTS = `hotspots?limit=${HOTSPOT_PAGE}`;

/** A count taken from one page: a full page may not be all there is. */
export const atLeast = (count: number) => (count === HOTSPOT_PAGE ? `${count} or more` : `${count}`);
