import type { Photo } from './data'

export interface Act {
  key: string
  name: string
  frames: number
  /** the frame where the shutter fires */
  peak: number
  /** where the subject stands, 0..1 across, for screens too narrow for the whole frame */
  centre: number
}

export const ACTS: Act[] = [
  { key: 'dunk', name: 'Dunk', frames: 48, peak: 30, centre: 0.42 },
  { key: 'wedding', name: 'Wedding', frames: 48, peak: 24, centre: 0.4 },
  { key: 'race', name: 'Race', frames: 48, peak: 31, centre: 0.48 },
]

/** Opening line for each scene. */
export const CALLS = ['Fourth quarter, nobody sits down.', 'Everybody jump on three.', 'One lap to go, and one chance to pan.']

// Openly licensed photographs, six for each scene. Exposure is left out where the file does not record it.
export const ACTION_PHOTOS: Photo[] = [
  { file: 'act_jump_ball', title: 'Who gets there first', alt: 'Two players stretch for a red ball thrown up between them in front of a dark crowd', set: 'Basketball', shutter: '1/250', aperture: '4.0', iso: '1600', credit: { by: 'Jeff Ruane', licence: 'CC BY 2.0', page: 'https://commons.wikimedia.org/wiki/File:Tristan_da_Silva_and_Fardaws_Aimaq_facing_off_for_a_jumpball_(53918395550).jpg' } },
  { file: 'act_one_hand', title: 'One hand is enough', alt: 'A player seen from behind holds the ball high above the rim in one hand', set: 'Basketball', portrait: true, shutter: '1/400', aperture: '4.0', iso: '1250', credit: { by: 'Daniel Hughes, U.S. Air Force', licence: 'public domain', page: 'https://commons.wikimedia.org/wiki/File:James_Harden_dunk_vs_Dominican_Republic_2012_120712-F-AQ406-467_(cropped)_(cropped).jpg' } },
  { file: 'act_wheelchair', title: 'Fast break', alt: 'A wheelchair basketball player in yellow held sharp against a gym blurred by the panning camera', set: 'Basketball', shutter: '1/25', aperture: '8.0', iso: '640', credit: { by: 'U.S. Department of Defense', licence: 'public domain', page: 'https://commons.wikimedia.org/wiki/File:130226-M-AR635-002_(8515535715).jpg' } },
  { file: 'act_crazy_dunkers', title: 'Off his shoulders', alt: 'An acrobat somersaults above a tower of teammates beside the basket in a full arena', set: 'Basketball', portrait: true, shutter: '1/60', aperture: '4.5', iso: '400', credit: { by: 'Crazy Dunkers', licence: 'CC0', page: 'https://commons.wikimedia.org/wiki/File:Crazy_dunkers_1.JPG' } },
  { file: 'act_autumn_court', title: 'Season over', alt: 'An empty outdoor basketball court at night covered in yellow leaves', set: 'Basketball', aperture: '16', iso: '100', credit: { by: 'Ximonic (Simo Räsänen)', licence: 'CC BY 3.0', page: 'https://commons.wikimedia.org/wiki/File:Autumn_night_at_basketball_court_at_Havukoski_youth_centre,_Havukoski,_Vantaa,_Finland,_2021_October.jpg' } },
  { file: 'act_street_silhouette', title: 'Last shot before dark', alt: 'Silhouette of a player releasing the ball under a street hoop against a grey sky', set: 'Basketball', portrait: true, shutter: '1/320', aperture: '8.0', iso: '200', credit: { by: 'Mette1977', licence: 'CC BY 2.0', page: 'https://commons.wikimedia.org/wiki/File:Untiteld.jpg_-_Flickr_-_Mette1977_(1).jpg' } },
  { file: 'act_petals', title: 'Petals, mid-air', alt: 'A hand throws pale petals that hang in front of a dark green hedge', set: 'Weddings', shutter: '1/4000', aperture: '1.0', iso: '800', credit: { by: 'xlibber', licence: 'CC BY 2.0', page: 'https://commons.wikimedia.org/wiki/File:Confetti_(5873905556).jpg' } },
  { file: 'act_bouquet', title: 'Before the toss', alt: 'A bride in white holds a round bouquet of pink, white and purple flowers', set: 'Weddings', portrait: true, credit: { by: 'Beatriz Pérez Moya', licence: 'CC0', page: 'https://commons.wikimedia.org/wiki/File:Bride_with_a_regal_bouquet_(Unsplash).jpg' } },
  { file: 'act_rings', title: 'Both rings', alt: 'Two open hands in lace sleeves holding a pair of gold wedding rings', set: 'Weddings', credit: { by: 'Petr Ovralov', licence: 'CC0', page: 'https://commons.wikimedia.org/wiki/File:Bride_holds_wedding_bands_(Unsplash).jpg' } },
  { file: 'act_hands', title: 'Hold on', alt: 'A couple clasp hands while dancing, her lace sleeve against his dark jacket', set: 'Weddings', shutter: '1/160', aperture: '2.8', iso: '500', credit: { by: 'Alvin Mahmudov', licence: 'CC0', page: 'https://commons.wikimedia.org/wiki/File:11_(Unsplash).jpg' } },
  { file: 'act_first_dance', title: 'First dance', alt: 'A couple dance in a pool of light on a wooden floor while guests watch from the dark', set: 'Weddings', shutter: '1/100', aperture: '2.8', iso: '1600', credit: { by: 'Al Smith', licence: 'CC BY 3.0', page: 'https://commons.wikimedia.org/wiki/File:500px_photo_(29448273).jpeg' } },
  { file: 'act_sparklers', title: 'What was left at midnight', alt: 'Two hands hold burning sparklers together against a deep blue dusk', set: 'Weddings', credit: { by: 'Ian Schneider', licence: 'CC0', page: 'https://commons.wikimedia.org/wiki/File:Ian_Schneider_2016_(Unsplash).jpg' } },
  { file: 'act_yellow_spray', title: 'Standing water', alt: 'A yellow racing car throws up spray and reflects in the wet track', set: 'Racing', shutter: '1/500', aperture: '5.6', iso: '800', credit: { by: 'jo3hug', licence: 'CC BY 2.0', page: 'https://commons.wikimedia.org/wiki/File:Coloni_FC188B_2008_Donington_Park.jpg' } },
  { file: 'act_stars', title: 'Close enough to touch', alt: 'The blue nose and star-covered side of a racing car streaking past the camera', set: 'Racing', shutter: '1/15', aperture: '22', iso: '100', credit: { by: 'Elisandro Diaz, U.S. Navy', licence: 'public domain', page: 'https://commons.wikimedia.org/wiki/File:US_Navy_110116-N-6499D-230_Jeff_Sinden,_driver_and_co-owner_of_the_modified_Dallara_IZOD_IndyCar_Series_two-seat_race_car,_takes_a_military_member.jpg' } },
  { file: 'act_pit_lane', title: 'From the roof', alt: 'A pit crew in dark green gathers round a car seen from high above the pit lane', set: 'Racing', portrait: true, shutter: '1/5291', aperture: '1.6', iso: '32', credit: { by: 'Declan M Martin', licence: 'public domain', page: 'https://commons.wikimedia.org/wiki/File:Aston_Martin_pit_USGP_2021.jpg' } },
  { file: 'act_pit_stop', title: 'Four tyres', alt: 'Mechanics in red swarm a red racing car during a pit stop, seen from above', set: 'Racing', shutter: '1/3200', aperture: '3.8', iso: '400', credit: { by: 'Francesco Crippa', licence: 'CC BY 2.0', page: 'https://commons.wikimedia.org/wiki/File:Massa_stand_monza_2012.jpg' } },
  { file: 'act_wet_track', title: 'Drying line', alt: 'A white, green and orange racing car sharp against a wet track blurred into streaks', set: 'Racing', credit: { by: 'waegook cook', licence: 'CC BY 2.0', page: 'https://commons.wikimedia.org/wiki/File:Force_India_Cor%C3%A9e_2010.jpg' } },
  { file: 'act_night_1931', title: 'Le Mans, 1931', alt: 'A black and white view of the pits lit at night with a crowd along the fence', set: 'Racing', credit: { by: 'Agence de presse Meurisse', licence: 'public domain', page: 'https://commons.wikimedia.org/wiki/File:Pitting_at_night_at_the_1931_24_Hours_of_Le_Mans.jpg' } },
]
