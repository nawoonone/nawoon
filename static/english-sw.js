/* Mia English 서비스 워커 — /app/static/ 범위에서만 동작.
   문서는 네트워크 우선(업데이트 즉시 반영), 실패하면 캐시된 english.html로 오프라인 실행.
   아이콘·manifest·포스터는 캐시 우선. 영상(english_media/*.mp4)은 브라우저가 직접 스트리밍하도록 건드리지 않는다.
   그 외 경로(사이트 본체 등)는 건드리지 않는다. */
const CACHE = "mia-english-v3-1";
const CORE = [
  "./english.html",
  "./english-manifest.json",
  "./english-icon-192.png",
  "./english-icon-512.png",
  "./english-apple-touch-icon.png",
  "./english_media/mia_poster.jpg"
];

self.addEventListener("install", (e) => {
  e.waitUntil(
    caches.open(CACHE)
      .then((c) => c.addAll(CORE))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys.filter((k) => k.indexOf("mia-english-") === 0 && k !== CACHE).map((k) => caches.delete(k))
      ))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname.indexOf("/app/static/english") !== 0) return;
  // 영상은 서비스 워커를 거치지 않고 브라우저 기본 스트리밍(Range 요청)으로 재생
  if (url.pathname.indexOf("/english_media/") >= 0) return;

  if (req.mode === "navigate") {
    e.respondWith(
      fetch(req)
        .then((res) => {
          if (res && res.ok) {
            const cp = res.clone();
            caches.open(CACHE).then((c) => c.put("./english.html", cp));
          }
          return res;
        })
        .catch(() => caches.match("./english.html"))
    );
    return;
  }

  e.respondWith(
    caches.match(req).then((hit) => hit || fetch(req).then((res) => {
      if (res && res.ok) {
        const cp = res.clone();
        caches.open(CACHE).then((c) => c.put(req, cp));
      }
      return res;
    }))
  );
});
