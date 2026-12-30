export const SEASONS = ['Summer', 'Fall', 'Winter', 'Spring'] as const
export type Season = (typeof SEASONS)[number]

export interface Photo {
  file: string
  title: string
  alt: string
  /** the season or city the print belongs to */
  set: string
  portrait?: boolean
  shutter?: string
  aperture?: string
  iso?: string
  credit?: { by: string; licence: string; page: string }
}

// Mock portfolio. The hero ends in spring, so the spiral picks the year up there.
export const PHOTOS: Photo[] = [
  { file: 'misty_pines', title: 'Pines, before the fog lifted', alt: 'Tall pine trunks fading into white fog above green undergrowth', set: 'Spring', portrait: true, shutter: '1/60', aperture: '8.0', iso: '400' },
  { file: 'lauter_waterfall', title: 'High water', alt: 'A stream in flood running under fresh green trees', set: 'Spring', shutter: '1/15', aperture: '11', iso: '100' },
  { file: 'mossy_forest', title: 'Ferns on the north side', alt: 'Ferns and mossy boulders under twisted branches', set: 'Spring', shutter: '1/30', aperture: '5.6', iso: '800' },
  { file: 'xanderklinge', title: 'Red rock ravine', alt: 'A thin waterfall over layered red rock with mossy logs in front', set: 'Spring', portrait: true, shutter: '1/4', aperture: '16', iso: '100' },
  { file: 'je_gray_02', title: 'Long shadows, short grass', alt: 'Low sun behind tall trees throwing long shadows across a lawn', set: 'Summer', shutter: '1/250', aperture: '16', iso: '100' },
  { file: 'river_walk_1', title: 'Under the fig', alt: 'A dark leaning trunk framed by bright leaves and ferns', set: 'Summer', portrait: true, shutter: '1/125', aperture: '4.0', iso: '400' },
  { file: 'meadow', title: "The keeper's house", alt: 'A brick cottage at the edge of an uncut meadow among tall trees', set: 'Summer', shutter: '1/200', aperture: '8.0', iso: '200' },
  { file: 'lakeside', title: 'Nothing on the lake', alt: 'Open blue water with a low dry hill on the far shore', set: 'Summer', shutter: '1/500', aperture: '8.0', iso: '100' },
  { file: 'sunny_vondelpark', title: 'First yellow', alt: 'Sun flaring through the first yellow trees at the edge of a lawn', set: 'Fall', shutter: '1/320', aperture: '4.0', iso: '100' },
  { file: 'dresden_moat', title: 'The moat in October', alt: 'A yellow tree reflected in still, dark water', set: 'Fall', shutter: '1/80', aperture: '8.0', iso: '200' },
  { file: 'autumn_forest_01', title: 'Rock, moss, beech', alt: 'Orange beech leaves banked against a mossy rock face', set: 'Fall', shutter: '1/40', aperture: '8.0', iso: '400' },
  { file: 'autumn_forest_04', title: 'Last light, last leaves', alt: 'A low sun behind bare trees above a floor of fallen leaves', set: 'Fall', portrait: true, shutter: '1/60', aperture: '5.6', iso: '400' },
  { file: 'birchwood', title: 'Birches at four', alt: 'White birch trunks standing in snow at dusk', set: 'Winter', shutter: '1/50', aperture: '4.0', iso: '800' },
  { file: 'snowy_forest_path_01', title: 'Loaded spruce', alt: 'Spruce branches bent under heavy snow', set: 'Winter', portrait: true, shutter: '1/200', aperture: '8.0', iso: '200' },
  { file: 'snowy_park_01', title: 'The forked tree', alt: 'Snow caught in the fork of a bare black tree', set: 'Winter', shutter: '1/160', aperture: '5.6', iso: '400' },
  { file: 'winter_lake_01', title: 'Walked across it', alt: 'Footprints on a frozen lake with tower blocks on the horizon', set: 'Winter', shutter: '1/125', aperture: '11', iso: '200' },
]

export const VISITS: Record<Season, string> = {
  Summer: 'Photographs the same places until they change.',
  Fall: 'The same clearing, second visit.',
  Winter: 'Third visit. The path had gone.',
  Spring: 'Fourth visit, in the rain.',
}

export const EMAIL = 'hello@dorotalis.example'
