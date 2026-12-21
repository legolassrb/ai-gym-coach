// Caches the app shell so the PWA opens instantly and offline. API calls always go to the network.
const CACHE = "gym-coach-v15";
const SHELL = ["./", "index.html", "theme.css", "styles.css", "theme.js", "app.js", "figures.js", "figures.css", "visuals.js", "music.js", "music.css", "settings.css", "charts.js", "manifest.json", "apple-touch-icon.png", "icons/icon-192.png", "icons/icon-512.png"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL.map((u) => new Request(u, { cache: "reload" })))).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

// Network-first for the shell (so updates land quickly), cache fallback when offline.
// `cache: "no-cache"` makes every fetch revalidate with the server. Without it the browser may hand back its own
// HTTP-cached copy (GitHub Pages allows 10 minutes), so a fresh deploy could look missing right after it lands.
self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== self.location.origin) return;
  e.respondWith(
    fetch(e.request.url, { cache: "no-cache", credentials: "same-origin" })
      .then((res) => {
        const copy = res.clone();
        caches.open(CACHE).then((c) => c.put(e.request, copy));
        return res;
      })
      .catch(() => caches.match(e.request).then((r) => r || caches.match("index.html")))
  );
});
