// Abre na hora, com a cópia guardada, e busca a versão nova por trás: ela aparece na abertura seguinte.
// (Antes buscava na internet primeiro; com 4G fraco, o app ficava parado no ícone até baixar tudo.)
// O SorTom mora no mesmo endereço (12tons.github.io) e divide o espaço de cache:
// aqui só se apagam caches que começam com PREFIX.
const PREFIX = 'mustimer-';
const CACHE_NAME = PREFIX + 'v10';
const PAGE = './';
const APP_SHELL = [PAGE, './manifest.json', './icon3-192.png', './icon3-512.png'];
const urlOf = (path) => new URL(path, self.registration.scope).href;

const cleanOldCaches = () =>
  caches.keys().then((keys) =>
    Promise.all(
      keys
        .filter((key) => key.startsWith(PREFIX) && key !== CACHE_NAME)
        .map((key) => caches.delete(key))
    )
  );

// Sem skipWaiting nem clients.claim, de propósito: uma versão nova deste arquivo assume quando o app é
// fechado e aberto de novo. Tomar o lugar da antiga com o app aberto travava, de vez em quando, a página
// recarregada naquele instante.
self.addEventListener('install', (event) => {
  // "reload" evita guardar uma cópia velha que ainda esteja no navegador
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) =>
      cache.addAll(APP_SHELL.map((path) => new Request(path, { cache: 'reload' })))
    )
  );
});

self.addEventListener('fetch', (event) => {
  const url = new URL(event.request.url);
  if (event.request.method !== 'GET' || url.origin !== self.location.origin) return;

  // A página tem uma chave só, com ou sem index.html e parâmetros no endereço
  url.search = url.hash = '';
  const isPage = url.href === urlOf(PAGE) || url.href === urlOf('./index.html');
  const key = isPage ? urlOf(PAGE) : url.href;
  if (!isPage && !APP_SHELL.some((path) => urlOf(path) === key)) return; // o resto segue o caminho normal

  // "no-cache" pergunta ao servidor se mudou: quando não mudou, quase não gasta internet
  const fromNetwork = fetch(key, { cache: 'no-cache' }).then(async (response) => {
    if (response.status === 200) {
      const cache = await caches.open(CACHE_NAME);
      await cache.put(key, response.clone());
    }
    return response;
  });
  event.waitUntil(fromNetwork.catch(() => {}));

  // Limpa a cada abertura: a versão antiga pode recriar a cópia dela ao terminar um pedido atrasado
  if (isPage) event.waitUntil(cleanOldCaches());

  event.respondWith(
    caches.open(CACHE_NAME)
      .then((cache) => cache.match(key))
      .then((saved) => saved || fromNetwork)
  );
});
