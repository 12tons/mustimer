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

    # O aparelho corta o áudio no meio da sessão (relato do dono, 2027-01-01): a chave dizia "Ligado", sem som
    ESPIA = """window.CLIQUES = 0; for (const P of [OscillatorNode, AudioBufferSourceNode]) { const s = P.prototype.start;
      P.prototype.start = function () { if (!this.context.morto) CLIQUES++; return s.apply(this, arguments); }; } 0"""
    CORTA = """estado => { const c = audioCtx, t = c.currentTime; c.morto = true; c.resume = () => Promise.resolve();
      Object.defineProperty(c, 'currentTime', { get: () => t }); Object.defineProperty(c, 'state', { get: () => estado }); }"""

    def cliques(g, ms=1600):
        g.evaluate('CLIQUES = 0'); g.wait_for_timeout(ms)
        return g.evaluate('CLIQUES')

    for modo in ('turns', 'random'):
        for estado in ('interrupted', 'suspended', 'running'):
            g = novo(modo); g.evaluate(ESPIA)
            g.click(CHAVE)
            ok(f'{modo}, {estado}: toca antes do corte', cliques(g) >= 2)
            g.evaluate('state.metroOnChallenge = true; ' + ('endTurn(); beginTurn()' if modo == 'turns' else 'triggerChallenge()'))
            g.evaluate(CORTA, estado)
            g.evaluate('endTurn(); beginTurn()' if modo == 'turns' else 'finishChallenge()')
            g.wait_for_timeout(200); g.click(CHAVE); g.click(CHAVE)
            ok('  desligar e ligar traz o som de volta', cliques(g) >= 2)
            g.evaluate(CORTA, estado); g.wait_for_timeout(8000)
            ok('  sem tocar em nada, volta sozinho', cliques(g) >= 2)
    # O caso relatado: sai do app sem pausar, volta um minuto depois, pausa, continua, vai ao 2 e volta ao 1
    SOME = """v => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => v });
      Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => v ? 'hidden' : 'visible' });
      document.dispatchEvent(new Event('visibilitychange')); }"""
    for estado in ('interrupted', 'suspended', 'running'):
        g = novo('turns'); g.evaluate(ESPIA); g.click(CHAVE); g.evaluate('state.metroOnChallenge = true')
        g.evaluate(SOME, True); g.evaluate(CORTA, estado); g.evaluate('lastTickMs -= 70000'); g.wait_for_timeout(1500)
        g.evaluate(SOME, False); g.wait_for_timeout(300); g.click('#pauseBtn'); g.wait_for_timeout(300)
        ok(f'sair, voltar e pausar ({estado}): em silêncio', cliques(g) == 0)
        g.click('#pauseBtn'); ok('  ao continuar, toca', cliques(g) >= 2)
        g.evaluate('endTurn()'); g.click('#turnBtn'); ok('  Assunto 2 toca', cliques(g) >= 2)
        g.evaluate('endTurn()'); g.click('#turnBtn'); ok('  de volta ao 1, toca', cliques(g) >= 2)

    g = novo('random'); g.evaluate(ESPIA); g.click(CHAVE); g.wait_for_timeout(400)
    g.evaluate('CLIQUES = 0; metroNextNoteTime -= 600; metroScheduler()')
    ok('dez minutos parado em segundo plano: sem rajada de cliques', g.evaluate('CLIQUES') <= 2, g.evaluate('CLIQUES'))
    ok('  e segue no andamento', 2 <= cliques(g, 3000) <= 5)
    g = novo('random'); g.evaluate(ESPIA); g.click(CHAVE); g.evaluate('window.A = audioCtx'); g.wait_for_timeout(6000)
    ok('áudio saudável: não é trocado à toa', g.evaluate('A === audioCtx'))

    ok('sem erros na página', not erros, erros or '')
    nav.close()

print('Tudo certo.' if not falhas else f'{len(falhas)} falha(s): {falhas}')
raise SystemExit(bool(falhas))
