// Music (Spotify Premium) — the look only. Spotify isn't connected yet, so every control here is
// shown as unavailable ("Soon"), like the other designed-but-not-built parts of the app.
const NOTE = '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 18V5l11-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="17" cy="16" r="3"/></svg>';
const SOON = '<span class="soon">Soon</span>';
const unavailable = (inner, cls, name) =>
  `<button class="${cls} unavail" disabled aria-disabled="true" aria-label="${name}, coming soon">${inner}${SOON}</button>`;
export const spotifyTag = () => `<span class="sp-tag"><span class="sp-dot" aria-hidden="true"></span>Spotify</span>`;

// Settings → Music: what connecting will give you, and the (not yet working) Connect button
export function musicSettingsCard() {
  return `<section class="card stack music-card">
    <div class="row between"><h3 class="row" style="gap:8px">${NOTE}Music</h3>${spotifyTag()}</div>
    <p class="muted">Control Spotify from your workouts: pick music while planning, and play, pause or skip without leaving the Train screen.</p>
    ${unavailable("Connect Spotify", "btn-spotify", "Connect Spotify")}
    <p class="muted small">Needs Spotify Premium. You'll sign in on Spotify's own page, so the app never sees your password.</p>
  </section>`;
}
