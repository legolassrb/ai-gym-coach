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

// Today → plan card: choose the music for this session (Coach pick · My playlist · No music)
export function musicPlanRow() {
  const opts = ["Coach pick", "My playlist", "No music"];
  return `<div class="music-plan">
    <div class="row between"><span class="label row" style="gap:6px">${NOTE}Music</span><span class="row" style="gap:0">${spotifyTag()}${SOON}</span></div>
    <div class="segmented unavail" role="group" aria-label="Music for this workout, coming soon" aria-disabled="true" style="margin-top:6px">
      ${opts.map((o, i) => `<button disabled class="${i === 2 ? "on" : ""}" aria-pressed="${i === 2}">${o}</button>`).join("")}
    </div>
    <p class="hint">Connect Spotify in Settings to start a playlist together with your workout.</p>
  </div>`;
}

// Today → planned workout: the playlist that will start with it
export function musicPlannedRow() {
  return `<div class="music-planned unavail" aria-disabled="true">
    <span class="art" aria-hidden="true">${NOTE}</span>
    <div class="grow"><strong>No music</strong><div class="hint">Spotify playlists start with your workout</div></div>${SOON}
  </div>`;
}
