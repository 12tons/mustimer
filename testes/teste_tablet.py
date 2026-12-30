"""Tablet: sessão em andamento maior; deitado, duas colunas sem rolar. No celular, nada muda, nem deitado.

Rodar: python3 testes/teste_tablet.py   (precisa do Playwright com o Chromium)
MUSTIMER_FOTOS=pasta guarda fotos das telas. Modelo: testes/teste_tablet.py do 12tons/12tons.
"""
import json, os, shutil, threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright

PASTA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOTOS = os.environ.get('MUSTIMER_FOTOS')


class Servidor(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(Servidor, directory=PASTA))
threading.Thread(target=srv.serve_forever, daemon=True).start()
U = f'http://localhost:{srv.server_port}/'

TELAS = [('pe', 820, 1106), ('pe', 768, 954), ('pe', 1024, 1292), ('deitado', 1180, 746), ('deitado', 1024, 694), ('deitado', 1024, 640),
         ('deitado', 1366, 950), ('celular', 390, 844), ('celular', 844, 390), ('celular', 915, 412)]
LINGUAS = ['en', 'es', 'de', 'fr', 'it', 'pt']
# nome: [modo, metrônomo ligado, tempos no compasso, o que fazer depois de iniciar]
CENAS = {
    'sorteio': ['random', 1, 4, ''],
    'sorteado': ['random', 1, 7, 'triggerChallenge()'],
    'turnos': ['turns', 1, 21, ''],
    'espera': ['turns', 1, 32, 'endTurn()'],
    'pausa': ['random', 1, 4, 'startBreak()'],
    'pausado': ['turns', 1, 12, 'togglePause()'],
    'recolhido': ['turns', 0, 4, ''],
    'aberto': ['turns', 0, 16, 'toggleMetroPanel()'],
}
INICIA = """([modo, liga, tempos, depois]) => {
  if (state.running) returnToSetup();
  setPracticeMode(modo); totalMinutes.value = 240; turnMain.value = 120; challengeCount.value = 4;
  ['main', 'challenge'].forEach(t => writeMetroSetup(t, { on: !!liga, bpm: 400, beats: tempos, sub: 1, accents: Array(tempos).fill(0), rhythm: '' }));
  startSession(); logRep('hard'); logRep('easy'); eval(depois); renderUI(); scrollTo(0, 0);
}"""
MEDE = """() => {
  const q = s => document.querySelector(s).getBoundingClientRect(), c = q('#sessionCard'), t = q('.timer-display'), r = q('#sessionRepBox'), b = q('#sessionControlsRow');
  const visiveis = [...document.querySelectorAll('#sessionCard *, .lang-btn, .brand-name')].filter(x => x.offsetParent && x.getClientRects().length);
  const ajuda = q('#mtq-help-btn'), bate = (a, b) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;
  return { larga: document.documentElement.scrollWidth - innerWidth, sobra: innerHeight - c.bottom, lado: r.left >= t.right, botoesNoLado: b.left >= t.right,
    relogio: parseFloat(getComputedStyle(mainClock).fontSize), coluna: q('.container').width,
    // a seta da linha do metrônomo gira ao abrir e, no meio do giro, parece sair dela
    corta: visiveis.filter(x => !/^sessionMetro(Fold|Row)$/.test(x.id) && x.scrollWidth > x.clientWidth + 1 && x.clientWidth && getComputedStyle(x).display !== 'inline').map(x => x.id || x.className),
    vaza: visiveis.filter(x => { const k = x.getBoundingClientRect(), p = x.closest('.metro-box, .rep-box, .timer-display'); if (!p) return false; const m = p.getBoundingClientRect(); return k.bottom > m.bottom + 1 || k.right > m.right + 1; }).map(x => x.id || x.className),
    ajuda: visiveis.filter(x => bate(x.getBoundingClientRect(), ajuda)).map(x => x.id || x.className) };
}"""

with sync_playwright() as p:
    exe = os.environ.get('CHROME') or next(filter(None, map(shutil.which, ('google-chrome', 'chromium', 'chromium-browser'))), None)
    b = p.chromium.launch(args=['--no-sandbox'], **({'executable_path': exe} if exe else {})); erros = []; ruins = []
    assert json.load(open(PASTA + '/manifest.json'))['orientation'] == 'any'
    for nome, w, h in TELAS:
        pg = b.new_page(viewport=dict(width=w, height=h), locale='pt-BR'); pg.on('pageerror', lambda x: erros.append(str(x)))
        pg.add_init_script("localStorage.mustimer_quickstart_off_v1 = '1'"); pg.goto(U); pg.wait_for_timeout(500); pg.click('#opening')
        assert pg.evaluate("document.querySelector('.container').getBoundingClientRect().width") <= 480, 'tela inicial na coluna de sempre'
        pg.evaluate("studyItems[0].name = 'Bach: Prelúdio da Suíte nº 1 em Sol maior'; saveStudyItems(); populateSetupItemSelects()")
        for cena, passos in CENAS.items():
            pg.evaluate(INICIA, passos)
            for lingua in LINGUAS:
                pg.evaluate("l => { setLanguage(l); scrollTo(0, 0); }", lingua); m = pg.evaluate(MEDE)
                falha = [k for k, ruim in dict(
                    larga=m['larga'] > 0, corta=m['corta'], vaza=m['vaza'],
                    celular=nome == 'celular' and (m['relogio'] != 64 or m['coluna'] > 480 or m['lado']),
                    pe=nome == 'pe' and (m['relogio'] < 130 or m['lado']),
                    deitado=nome == 'deitado' and (m['relogio'] < 110 or not m['lado'] or not m['botoesNoLado']),
                    rolar=nome == 'deitado' and m['sobra'] < 0 or (w, h) in ((820, 1106), (1024, 1292)) and m['sobra'] < 0,
                    ajuda=nome != 'celular' and m['ajuda']).items() if ruim]
                if falha: ruins.append((nome, w, h, cena, lingua, falha, {k: m[k] for k in ('sobra', 'relogio', 'corta', 'vaza', 'ajuda')}))
            if FOTOS: pg.screenshot(path=f'{FOTOS}/{nome}-{w}x{h}-{cena}.png')
        pg.evaluate("finishSession(true)"); assert pg.evaluate("document.querySelector('.container').getBoundingClientRect().width") <= 480, 'resumo na coluna de sempre'
        pg.evaluate("returnToSetup()"); assert not pg.evaluate("document.body.classList.contains('in-session')"); pg.close()

    # Girar no meio da sessão: o tempo segue, o metrônomo não para e nada se perde
    pg = b.new_page(viewport=dict(width=820, height=1106)); pg.on('pageerror', lambda x: erros.append(str(x)))
    pg.add_init_script("localStorage.mustimer_quickstart_off_v1 = '1'"); pg.goto(U); pg.wait_for_timeout(500); pg.click('#opening')
    pg.evaluate(INICIA, CENAS['turnos']); ident = pg.evaluate("state.sessionId"); inicio = pg.evaluate("[state.elapsedSec, performance.now()]")
    for w, h in ((1180, 746), (820, 1106), (1180, 746)):
        pg.set_viewport_size(dict(width=w, height=h)); pg.wait_for_timeout(1500)
        assert pg.evaluate("state.running && !state.paused && metroRunning && state.repLog.length === 2 && state.mode === 'main'") and pg.evaluate("state.sessionId") == ident
    fim = pg.evaluate("[state.elapsedSec, performance.now()]"); assert abs((fim[0] - inicio[0]) - (fim[1] - inicio[1]) / 1000) < 1.3, (inicio, fim)
    b.close()
for r in ruins[::6][:40]: print(*r)
assert not ruins, f'{len(ruins)} casos com problema'
assert not erros, erros
print(f'Tudo certo: {len(TELAS)} telas, {len(CENAS)} situações, {len(LINGUAS)} idiomas.')
