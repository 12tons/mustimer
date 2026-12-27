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

    # Idioma pelo link: escolhido no app, link, aparelho
    def lingua(g):
        return g.evaluate("[currentLang, document.documentElement.lang, localStorage.mustimer_lang, document.querySelector('.lang-btn.active').dataset.lang]")

    for loc, titulo in TITULOS.items():
        l = loc[:2]
        g = novo(f'?lang={l}#instalar', locale='de-DE' if l != 'de' else 'pt-BR')
        ok(f'?lang={l}#instalar: janela no idioma do link', lingua(g) == [l] * 4 and g.inner_text(M + ' h3') == titulo
           and not g.locator(GUIA).count() and g.url == U, g.url)
    g = novo('?lang=es', espera=2600)
    ok('?lang=es sem #instalar: guia em espanhol', lingua(g)[0] == 'es' and g.locator(GUIA).count() == 1 and g.url == U)
    g.goto(U); g.wait_for_timeout(300)
    ok('  o idioma do link fica guardado', lingua(g)[0] == 'es')
    g.goto(U + '?lang=fr'); g.wait_for_timeout(300)
    ok('  outro link depois não troca (igual ao SorTom)', lingua(g)[0] == 'es')

    g = novo('', espera=2600); g.click('#mtq-close'); g.click('.lang-btn[data-lang=it]')
    g.goto(U + '?lang=es#instalar'); g.wait_for_timeout(500)
    ok('escolha na bandeira vale mais que o link', lingua(g)[0] == 'it' and g.inner_text(M + ' h3') == TITULOS['it-IT'])
    g = novo('', espera=2600); g.click('.mtq-lang-btn[data-mtq-lang=pt]')
    g.goto(U + '?lang=es'); g.wait_for_timeout(500)
    ok('escolha no guia também, mesmo igual à do aparelho', lingua(g)[0] == 'pt')
    g = novo('', espera=2600); g.goto(U + '?lang=es'); g.wait_for_timeout(500)
    ok('já abriu o app, mas nunca escolheu: vale o link', lingua(g)[0] == 'es')
    g = novo('?lang=es', init="if (!localStorage.mustimer_lang) { localStorage.mustimer_lang = 'fr'; localStorage.mustimer_quickstart_seen_v1 = '1'; }")
    ok('aluno antigo com idioma diferente do aparelho: mantém', lingua(g)[0] == 'fr')
    for ruim in ('xx', '', 'constructor', 'ES', '%3Cb%3E'):
        g = novo('?lang=' + ruim, locale='de-DE')
        ok(f'link com idioma inválido ({ruim or "vazio"}): vale o do aparelho', lingua(g)[0] == 'de' and g.url == U)
    g = novo('?x=1&lang=es#instalar')
    ok('o resto do endereço fica', g.url == U + '?x=1' and lingua(g)[0] == 'es', g.url)
    g = novo('?lang=es', init="Object.defineProperty(window, 'localStorage', {get() { throw new Error('x') }});")
    ok('sem armazenamento: o link vale', g.evaluate('currentLang') == 'es')

    # Navegadores embutidos em outros aplicativos
    AND = 'Mozilla/5.0 (Linux; Android 15; SM-S921B Build/X; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/143.0 Mobile Safari/537.36'
    IOS = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148'
    CLIP = "Object.defineProperty(navigator, 'clipboard', {value: {writeText: t => { window.COPIADO = t; return Promise.resolve(); }}});"
    for nome, ua, app, real in (
            ('Instagram Android', AND + ' Instagram 444.0.0.46.85 Android (35/15)', 'do Instagram', 'Chrome'),
            ('Instagram iPhone', IOS + ' Instagram 444.0.0.31.65 (iPhone18,3) Safari/604.1', 'do Instagram', 'Safari'),
            ('Facebook iPhone', IOS + ' Safari/604.1 [FBAN/FBIOS;FBAV/575.0.0.30.70]', 'do Facebook', 'Safari'),
            ('Facebook Android', AND + ' [FB_IAB/FB4A;FBAV/575.0]', 'do Facebook', 'Chrome'),
            ('TikTok iPhone', IOS + ' musical_ly_40.1 BytedanceWebview/abc', 'do TikTok', 'Safari'),
            ('desconhecido Android', AND, 'de outro aplicativo', 'Chrome'),
            ('desconhecido iPhone', IOS, 'de outro aplicativo', 'Safari')):
        g = novo(user_agent=ua, init=CLIP)
        tx = g.inner_text(M)
        outro = 'Safari' if real == 'Chrome' else 'Chrome'
        ok(nome, f'dentro {app},' in tx and real in tx and outro not in tx and '{' not in tx
           and not g.locator('.mustimer-install-wait').count() and g.inner_text('.mib-install') == 'Como instalar')
        ok('  "abrir no navegador" leva à instalação', g.url == U + '?lang=pt#instalar', g.url)
        g.click('.mustimer-install-copy')
        g.wait_for_timeout(50)
        ok('  link copiado leva à instalação', g.evaluate('COPIADO') == U + '?lang=pt#instalar'
           and g.inner_text('.mustimer-install-copy') == 'Link copiado')
    for loc in TITULOS:
        g = novo(user_agent=AND + ' Instagram 444.0.0.46.85 Android (35/15)', locale=loc, w=320, h=568)
        r = g.evaluate("""() => { const c = document.querySelector('.mustimer-install-card').getBoundingClientRect();
            return [c.top, c.bottom, c.left, c.right] }""")
        ok(f'{loc}: cabe em celular pequeno', r[0] >= 0 and r[1] <= 568 and r[2] >= 0 and r[3] <= 320, [round(v) for v in r])
        foto(g, 'instagram-' + loc[:2])
    g = novo('?lang=es#instalar', user_agent=AND + ' Instagram 444.0.0.46.85 Android (35/15)', init=CLIP)
    g.click('.mustimer-install-copy')
    ok('Instagram em espanhol: o idioma segue no link', g.evaluate('COPIADO') == U + '?lang=es#instalar' == g.url)
    CHROME = AND.replace('; wv', '').replace('Version/4.0 ', '')
    for nome, ua in (('Chrome Android', CHROME), ('Safari iPhone', IPHONE), ('Chrome iPhone', IPHONE.replace('Version/18.0', 'CriOS/143.0')),
                     ('Firefox iPhone', IPHONE.replace('Version/18.0', 'FxiOS/143.0')), ('Samsung', CHROME.replace('Chrome/', 'SamsungBrowser/28.0 Chrome/'))):
        g = novo(user_agent=ua)
        ok(nome + ': navegador de verdade, sem o aviso', 'dentro' not in g.inner_text(M) and not g.locator('.mustimer-install-copy').count())
    g = novo('', user_agent=AND + ' Instagram 444.0.0.46.85 Android (35/15)', espera=2600)
    ok('Instagram, endereço comum: guia como sempre', not g.locator(M).count() and g.locator(GUIA).count() == 1)
    g.click('#mtq-close'); g.click('.mib-install')
    ok('  e a faixa do topo mostra o aviso', 'do Instagram' in g.inner_text(M) and g.url == U + '?lang=pt#instalar')
    g = novo(user_agent=AND + ' Instagram 444.0.0.46.85 Android (35/15)')
    foto(g, 'instagram-android')
    g = novo(user_agent=IOS + ' Instagram 444.0.0.31.65 (iPhone18,3) Safari/604.1')
    foto(g, 'instagram-iphone')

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
    g2 = g.context.new_page(); g2.goto(U + '?lang=pt#instalar'); g2.wait_for_timeout(700)
    ok('pela cópia guardada, sem internet', g2.is_visible(M) and not g2.locator(GUIA).count())

    ok('sem erros na página', not erros, erros or '')
    nav.close()

print('Tudo certo.' if not falhas else f'{len(falhas)} falha(s): {falhas}')
raise SystemExit(bool(falhas))
