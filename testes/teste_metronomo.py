"""Ligar e desligar o metrônomo no meio da sessão, nos dois modos, em qualquer momento. MUSTIMER_FOTOS=pasta guarda fotos."""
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
LIGAR = {'pt': ('Ligar', 'Desligar'), 'en': ('Turn on', 'Turn off'), 'es': ('Encender', 'Apagar'),
         'de': ('Einschalten', 'Ausschalten'), 'fr': ('Activer', 'Désactiver'), 'it': ('Accendi', 'Spegni')}
ON, FOLD, B1, B2 = '#sessionMetroOnBtn', '#sessionMetroFold', '#sessionMetroMainBtn', '#sessionMetroChalBtn'
ST = '[state.metroOnMain, state.metroOnChallenge, metroRunning]'

with sync_playwright() as p:
    nav = p.chromium.launch()
    erros = []

    def novo(modo, depois='', w=390, h=844):
        g = nav.new_context(viewport={'width': w, 'height': h}, locale='pt-BR', service_workers='block').new_page()
        g.on('pageerror', lambda v: erros.append(str(v)))
        g.add_init_script("localStorage.mustimer_quickstart_off_v1 = '1'")
        g.goto(f'http://localhost:{srv.server_port}/'); g.wait_for_timeout(300); g.click('#opening')
        g.evaluate(f"setPracticeMode('{modo}'); startSession(); {depois}; renderUI()")
        return g

    def foto(g, nome):
        if FOTOS:
            g.screenshot(path=os.path.join(FOTOS, nome + '.png'))

    for modo, depois, alvo, nome in (
            ('random', '', 0, 'sorteio, Assunto 1'), ('random', 'triggerChallenge()', 1, 'sorteio, Assunto 2'),
            ('turns', '', 0, 'turnos, Assunto 1'), ('turns', 'endTurn(); beginTurn()', 1, 'turnos, Assunto 2')):
        g = novo(modo, depois)
        if nome == 'sorteio, Assunto 1':
            foto(g, 'metro-linha')
        g.click(ON); g.wait_for_timeout(200)
        s = g.evaluate(ST)
        ok(nome + ': um toque liga só o assunto da vez', s == [alvo == 0, alvo == 1, True], s)
        botoes = [g.inner_text(b + ' .metro-topic-act') for b in (B1, B2)]
        ok('  botões dizem o que fazem', botoes == (['Desligar', 'Ligar'] if alvo == 0 else ['Ligar', 'Desligar']), botoes)
        ok('  o quadro abre com o andamento', g.is_visible('.bpm-controls') and not g.is_visible(ON))
        if nome == 'sorteio, Assunto 1':
            foto(g, 'metro-ligado')
        g.click([B1, B2][alvo]); g.wait_for_timeout(200)
        ok('  desligar silencia, e o quadro continua aberto',
           g.evaluate(ST) == [False] * 3 and g.is_visible('.bpm-controls') and not g.is_visible(ON))

    g = novo('turns', 'endTurn()')
    ok('espera: a linha já fala do próximo assunto', 'Assunto 2' in g.inner_text(FOLD), g.inner_text(FOLD))
    g.click(ON)
    ok('  liga o próximo, sem tocar ainda', g.evaluate(ST) == [False, True, False])
    g.click('.bpm-step-btn >> text="+5"')
    ok('  o andamento ajustado é o do próximo', g.evaluate('[state.metroBpmMain, state.metroBpmChallenge]') == [80, 105])
    g.evaluate("logRep('easy')")
    ok('  repetição na espera continua no assunto que terminou', g.evaluate("getActiveStudyTopic()") == 'main')
    g.click('#turnBtn'); g.wait_for_timeout(200)
    ok('  e toca quando o turno começa', g.evaluate(ST) == [False, True, True])

    g = novo('turns', 'state.breakPending = true; state.breakTimeLeft = 60; endTurn()')
    ok('pausa dos turnos: vale o próximo assunto', g.evaluate("[state.mode, getMetroTopic()]") == ['break', 'challenge'])
    g = novo('random', 'startBreak()')
    g.click(ON)
    ok('pausa do sorteio: liga o Assunto 1, em silêncio', g.evaluate(ST) == [True, False, False])
    g = novo('random', 'togglePause()')
    g.click(ON); antes = g.evaluate(ST); g.evaluate('togglePause()'); g.wait_for_timeout(200)
    ok('sessão pausada: liga e só toca ao continuar', antes == [True, False, False] and g.evaluate(ST) == [True, False, True])

    g = novo('random')
    g.click(FOLD)
    ok('tocar no resto da linha só abre o quadro', g.evaluate(ST) == [False] * 3 and g.is_visible('.bpm-controls'))
    foto(g, 'metro-aberto')

    g = novo('random', w=320, h=568)
    for l, (liga, desliga) in LIGAR.items():
        g.evaluate(f"state.metroPanelOpen = false; state.metroOnMain = false; setLanguage('{l}')")
        larga = g.evaluate("document.documentElement.scrollWidth - innerWidth")
        r = g.evaluate("""() => { const a = document.querySelector('#sessionMetroOnBtn').getBoundingClientRect(),
            c = document.querySelector('#sessionMetroBox').getBoundingClientRect(),
            f = document.querySelector('#sessionMetroFold .fold-title'); return [a.right <= c.right - 5, a.height >= 44, f.scrollWidth <= f.clientWidth + 1] }""")
        t1 = g.inner_text(ON); g.click(ON); t2 = g.inner_text(B1 + ' .metro-topic-act')
        ok(f'{l}: textos e espaço em celular pequeno', (t1, t2) == (liga, desliga) and larga <= 0 and all(r), [t1, t2, r])

    ok('sem erros na página', not erros, erros or '')
    nav.close()

print('Tudo certo.' if not falhas else f'{len(falhas)} falha(s): {falhas}')
raise SystemExit(bool(falhas))
