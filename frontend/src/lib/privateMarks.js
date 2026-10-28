export const FAVOURITES_KEY = 'sacp_cbx_favourites';
export const VIDEOS_WATCHED_KEY = 'sacp_self_journey_videos';

const KEYS = ['sacp_self_journey_done', 'sacp_journey_library_done', FAVOURITES_KEY, VIDEOS_WATCHED_KEY];

// Quick Exit erases everything the private tools keep on this phone (page ids, watched videos and starred templates).
export function clearPrivateMarks() {
  try {
    KEYS.forEach((k) => localStorage.removeItem(k));
  } catch {}
}
