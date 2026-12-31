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
ESTADO = {'pt': ('Desligado', 'Ligado'), 'en': ('Off', 'On'), 'es': ('Apagado', 'Encendido'),
          'de': ('Aus', 'Ein'), 'fr': ('Désactivé', 'Activé'), 'it': ('Spento', 'Acceso')}
CHAVE, TXT, QUEM = '#sessionMetroSwitch', '#metroStateText', '#metroBoxTopic'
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
        assunto = f'Assunto {alvo + 1}'
        ok(nome + ': desligado, só uma linha com o assunto da vez', g.inner_text(QUEM) == assunto
           and g.inner_text(TXT) == 'Desligado' and not g.is_visible('.bpm-controls'))
        g.click(CHAVE); g.wait_for_timeout(250)
        s = g.evaluate(ST)
        ok('  um toque liga só ele', s == [alvo == 0, alvo == 1, True], s)
        ok('  o quadro abre com o andamento', g.is_visible('.bpm-controls') and g.inner_text(TXT) == 'Ligado'
           and g.get_attribute(CHAVE, 'aria-checked') == 'true')
        foto(g, 'metro-ligado-' + modo + str(alvo + 1))
        g.click(CHAVE); g.wait_for_timeout(200)
        ok('  desligar silencia e volta a uma linha', g.evaluate(ST) == [False] * 3 and not g.is_visible('.bpm-controls'))

    # Cada assunto mostra o próprio estado quando chega a vez dele
    g = novo('turns'); g.click(CHAVE); g.evaluate('endTurn(); beginTurn()'); g.wait_for_timeout(200)
    ok('Assunto 1 ligado, 2 desligado: no 2, a chave aparece desligada e nada toca',
       g.inner_text(TXT) == 'Desligado' and g.evaluate(ST) == [True, False, False])
    g.evaluate('endTurn(); beginTurn()'); g.wait_for_timeout(200)
    ok('  de volta ao 1, ligado e tocando', g.inner_text(TXT) == 'Ligado' and g.evaluate(ST) == [True, False, True])

    g = novo('turns', 'endTurn()')
    ok('espera: a linha já fala do próximo assunto', g.inner_text(QUEM) == 'Assunto 2')
    g.click(CHAVE)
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
    g.click(CHAVE)
    ok('pausa do sorteio: liga o Assunto 1, em silêncio', g.evaluate(ST) == [True, False, False])
    g = novo('random', 'togglePause()')
    g.click(CHAVE); antes = g.evaluate(ST); g.evaluate('togglePause()'); g.wait_for_timeout(200)
    ok('sessão pausada: liga e só toca ao continuar', antes == [True, False, False] and g.evaluate(ST) == [True, False, True])

    for larg in (320, 390):
        g = novo('random', w=larg, h=568)
        for l, (desl, lig) in ESTADO.items():
            for on in (False, True):
                g.evaluate(f"state.metroOnMain = {str(on).lower()}; setLanguage('{l}')")
                r = g.evaluate("""() => { const q = s => document.querySelector(s).getBoundingClientRect(), k = q('.metro-knob'), c = q('#sessionMetroBox'),
                    t = q('#metroStateText'), n = q('#metroBoxTitle'), p = q('#metroBoxTopic');
                    return [k.right <= c.right - 5, q('#sessionMetroSwitch').height >= 44, n.right <= (t.width ? t.left : k.left), p.right <= (t.width ? t.left : k.left), p.height < 32,
                      document.documentElement.scrollWidth <= innerWidth] }""")
                ok(f'{l}, {larg} px: {lig if on else desl}', g.text_content(TXT) == (lig if on else desl) and all(r), '' if all(r) else r)
            if larg == 320 and l == 'fr':
                foto(g, 'metro-fr-320')

    ok('sem erros na página', not erros, erros or '')
    nav.close()

print('Tudo certo.' if not falhas else f'{len(falhas)} falha(s): {falhas}')
raise SystemExit(bool(falhas))
