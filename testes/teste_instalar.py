"""Link #instalar (janela de instalação direta) e logo do rodapé. MUSTIMER_FOTOS=pasta guarda fotos."""
import functools, http.server, os, pathlib, threading
from playwright.sync_api import sync_playwright

RAIZ = pathlib.Path(__file__).resolve().parent.parent
FOTOS = os.environ.get('MUSTIMER_FOTOS')
falhas = []


def ok(nome, certo, extra=''):
    print('ok   ' if certo else 'FALHA', nome, extra)
    if not certo:
        falhas.append(nome)


class Quieto(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quieto, directory=str(RAIZ)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
U = f'http://localhost:{srv.server_port}/'
M, GUIA, B = '#mustimer-install-modal', '#mtq-overlay.mtq-open', '#mustimer-brand a'
CONVITE = """() => { window.CALLS = window.CALLS || 0; const e = new Event('beforeinstallprompt', {cancelable: true});
  e.prompt = () => { CALLS++ }; e.userChoice = Promise.resolve({outcome: 'dismissed'}); dispatchEvent(e) }"""
INSTALADO = "Object.defineProperty(navigator, 'standalone', {value: true});"
IPHONE = ('Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) '
          'Version/18.0 Mobile/15E148 Safari/604.1')
FIREFOX = 'Mozilla/5.0 (X11; Linux x86_64; rv:143.0) Gecko/20100101 Firefox/143.0'
TITULOS = {'pt-BR': 'Instalar o Mustimer', 'en-US': 'Install Mustimer', 'es-ES': 'Instalar Mustimer',
           'de-DE': 'Mustimer installieren', 'fr-FR': 'Installer Mustimer', 'it-IT': 'Installa Mustimer'}

with sync_playwright() as p:
    nav = p.chromium.launch()
    erros = []

    def novo(fim='#instalar', init='', locale='pt-BR', espera=700, w=390, h=844, sw='block', **k):
        c = nav.new_context(viewport={'width': w, 'height': h}, locale=locale, service_workers=sw, **k)
        if init:
            c.add_init_script(init)
        g = c.new_page()
        g.on('pageerror', lambda v: erros.append(str(v)))
        g.goto(U + fim)
        g.wait_for_timeout(espera)
        return g

    def foto(g, nome):
        if FOTOS:
            g.screenshot(path=os.path.join(FOTOS, nome + '.png'))

    for loc, titulo in TITULOS.items():
        g = novo(locale=loc)
        ok(f'{loc}: janela aberta, sem guia nem abertura',
           g.is_visible(M) and g.inner_text(M + ' h3') == titulo and not g.locator(GUIA).count()
           and not g.locator('#opening').count(), g.inner_text(M + ' h3'))
        foto(g, 'instalar-' + loc[:2])

    g = novo()
    ok('#instalar sai do endereço', g.url == U, g.url)
    g.click('.mustimer-install-close')
    g.wait_for_timeout(300)
    ok('fechar mostra o app, sem o guia', not g.locator(M).count() and not g.locator(GUIA).count())
    g.reload(); g.wait_for_timeout(700)
    ok('ao reabrir, volta ao normal: guia, sem janela', not g.locator(M).count() and g.locator(GUIA).count() == 1)
    g.evaluate("location.hash = '#instalar'"); g.wait_for_timeout(200)
    ok('app já aberto na aba: troca o guia pela janela', g.locator(M).count() == 1 and not g.locator(GUIA).count())
    g.click('.mustimer-install-close')
    g.evaluate('startSession()'); g.wait_for_timeout(200)
    g.evaluate("location.hash = '#instalar'"); g.wait_for_timeout(200)
    ok('durante a sessão: não interrompe', not g.locator(M).count())

    g = novo(init="localStorage.mustimer_lang = 'de'; localStorage.mustimer_quickstart_seen_v1 = '1';")
    ok('vale o idioma escolhido no app, não o do aparelho', g.inner_text(M + ' h3') == TITULOS['de-DE'])

    g = novo(init=INSTALADO, espera=2600)
    ok('app instalado: ignora e abre como sempre', not g.locator(M).count() and g.locator(GUIA).count() == 1)
    g = novo(init="const mm = matchMedia; window.matchMedia = q => /standalone/.test(q) ? {matches: true} : mm(q);",
             espera=2600)
    ok('app instalado (Android): ignora', not g.locator(M).count() and g.locator(GUIA).count() == 1)

    g = novo(init="addEventListener('DOMContentLoaded', () => { (" + CONVITE + ")() });")
    ok('convite chegou antes: botão pronto, nada chamado sozinho',
       g.is_visible('.mustimer-install-now') and g.evaluate('CALLS') == 0)
    foto(g, 'instalar-agora')
    g.click('.mustimer-install-now')
    ok('o toque chama o convite', g.evaluate('CALLS') == 1)
    g = novo()
    ok('sem convite ainda: botão escondido', not g.is_visible('.mustimer-install-now'))
    g.evaluate(CONVITE)
    ok('convite chega depois: botão aparece', g.is_visible('.mustimer-install-now'))

    g = novo(user_agent=IPHONE)
    ok('iPhone: instruções próprias', 'Compartilhar' in g.inner_text(M))
    foto(g, 'instalar-iphone')
    g = novo(user_agent=FIREFOX, w=1366, h=768)
    ok('Firefox no Linux: copiar link', g.is_visible('.mustimer-install-copy'))

    g = novo('', espera=2600)
    ok('endereço normal: guia, sem janela', not g.locator(M).count() and g.locator(GUIA).count() == 1)
    g.click('#mtq-close')
    ok('logo do rodapé: destino', g.get_attribute(B, 'href') == 'https://12tons.github.io')
    g.context.route('https://12tons.github.io/**', lambda r: r.fulfill(body='pagina 12tons'))
    g.locator(B).scroll_into_view_if_needed()
    foto(g, 'rodape')
    with g.context.expect_page() as nova:
        g.click(B)
    nova.value.wait_for_load_state()
    ok('logo abre a página da marca, e o app continua aberto',
       nova.value.url == 'https://12tons.github.io/' and g.url == U)

    # Com a cópia guardada, inclusive sem internet
    g = novo('', espera=2600, sw='allow')
    g.evaluate('navigator.serviceWorker.ready.then(() => 1)')
    g.reload(); g.wait_for_timeout(500)
    g.context.set_offline(True)
    g2 = g.context.new_page(); g2.goto(U + '#instalar'); g2.wait_for_timeout(700)
    ok('pela cópia guardada, sem internet', g2.is_visible(M) and not g2.locator(GUIA).count())

    ok('sem erros na página', not erros, erros or '')
    nav.close()

print('Tudo certo.' if not falhas else f'{len(falhas)} falha(s): {falhas}')
raise SystemExit(bool(falhas))
