"""Abre na hora com internet ruim ou sem internet, atualiza por trás, guarda os dados do aluno,
e a abertura não encurta em celular lento.

Rodar: python3 testes/teste_arranque.py   (precisa do Playwright com o Chromium)
MUSTIMER_PASTA testa uma cópia do app em outra pasta. Modelo: testes/teste_arranque.py do 12tons/12tons.
"""
import os, shutil, threading, time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright

PASTA = os.environ.get('MUSTIMER_PASTA') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ATUAL = 'mustimer-v10'
estado = {'atraso': 0, 'versao': 'A', 'sw_antigo': False}

# O sw.js de antes: internet primeiro
SW_ANTIGO = """const C='mustimer-v7',A=['./','./index.html','./manifest.json','./icon-192.png','./icon-512.png'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(A)));self.skipWaiting()});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x.startsWith('mustimer-')&&x!==C).map(x=>caches.delete(x)))));self.clients.claim()});
self.addEventListener('fetch',e=>{if(e.request.method!=='GET')return;e.respondWith(fetch(e.request).then(r=>{if(r&&r.status===200){const k=r.clone();caches.open(C).then(c=>c.put(e.request,k))}return r}).catch(()=>caches.match(e.request).then(c=>c||caches.match('./index.html'))))});"""


class Servidor(SimpleHTTPRequestHandler):
    """Serve o app em /mustimer/, como no GitHub Pages, com o atraso e a versão pedidos."""
    def log_message(self, *a): pass

    def do_GET(self):
        time.sleep(estado['atraso'])
        nome = self.path.split('?')[0]
        if nome in ('/mustimer/', '/mustimer/index.html'):
            texto = open(PASTA + '/index.html', encoding='utf-8').read()
            texto = texto.replace('<title>', f'<meta name="versao" content="{estado["versao"]}"><title>', 1)
            self.manda(texto, 'text/html; charset=utf-8')
        elif nome == '/mustimer/sw.js':
            self.manda(SW_ANTIGO if estado['sw_antigo'] else open(PASTA + '/sw.js', encoding='utf-8').read(), 'text/javascript')
        elif nome.startswith('/mustimer/') and os.path.isfile(PASTA + nome[len('/mustimer'):]):
            self.manda(open(PASTA + nome[len('/mustimer'):], 'rb').read(), self.guess_type(nome))
        else:
            self.send_error(404)

    def manda(self, corpo, tipo):
        corpo = corpo.encode() if isinstance(corpo, str) else corpo
        try:
            self.send_response(200)
            self.send_header('Content-Type', tipo)
            self.send_header('Content-Length', str(len(corpo)))
            self.end_headers()
            self.wfile.write(corpo)
        except OSError:
            pass


srv = ThreadingHTTPServer(('127.0.0.1', 0), Servidor)
threading.Thread(target=srv.serve_forever, daemon=True).start()
U = f'http://localhost:{srv.server_port}/mustimer/'


def abre(pg, url=U):
    """Segundos até o app estar pronto para usar."""
    inicio = time.time()
    pg.goto(url, wait_until='domcontentloaded')
    pg.wait_for_function("typeof startSession === 'function'")
    return time.time() - inicio


versao = lambda pg: pg.get_attribute('meta[name=versao]', 'content')


def espera(pg, js, arg=None, segundos=12):
    """Repete uma pergunta assíncrona à página até a resposta ser verdadeira."""
    fim = time.time() + segundos
    while not pg.evaluate(js, arg):
        assert time.time() < fim, js
        pg.wait_for_timeout(100)


def reabre(cx, pg, erros):
    """Fecha o app e abre de novo: é aí que uma versão nova do sw.js assume."""
    pg.close(); time.sleep(1)
    pg = cx.new_page(); pg.on('pageerror', lambda x: erros.append(str(x)))
    return pg, abre(pg)


INSTALADO = """async c => { const r = await navigator.serviceWorker.getRegistration();
  return !!r && !r.installing && !!(r.waiting || r.active) && await caches.has(c); }"""


CRIA_DADOS = """() => {
  localStorage.mustimer_quickstart_off_v1 = '1';
  studyItems.push({ id: 'meu', name: 'Bach BWV 1007' }); saveStudyItems();
  selectedItemIds.main = 'meu'; populateSetupItemSelects(); saveLastSelectedItems();
  startSession(); logRep('easy'); state.elapsedSec = 900; state.mainElapsedSec = 900; finishSession(true); returnToSetup();
  togglePresetForm(true); presetNameInput.value = 'Manhã'; saveCustomPreset();
  mergeUserRhythms([{ id: 'r1', name: '21/16', beats: 21, sub: 1, accents: Array(21).fill(0) }]);
  startSession(); logRep('hard'); state.elapsedSec = 300; state.totalSecLeft -= 300; saveActiveSession();
}"""
FIXOS = ['mustimer_sessions_v1', 'mustimer_items_v1', 'mustimer_presets_v1', 'mustimer_rhythms_v1', 'mustimer_selected_v1']
guarda = lambda pg: pg.evaluate("ks => ks.map(k => localStorage[k])", FIXOS)


def confere_dados(pg, antes, quando):
    assert guarda(pg) == antes and all(antes), f'dados mudaram: {quando}'
    pg.wait_for_selector('#recoverCard:not(.hidden)', timeout=8000)
    assert '5' in pg.inner_text('#recoverDesc'), quando
    assert pg.locator('.preset-btn.custom').inner_text() == 'Manhã', quando


def testa_internet(b):
    for comeca in ('novo', 'antigo'):  # quem instala agora e quem já tem a versão de antes
        estado.update(sw_antigo=comeca == 'antigo', atraso=0, versao='A')
        cx = b.new_context(locale='pt-BR'); pg = cx.new_page(); erros = []
        pg.on('pageerror', lambda x: erros.append(str(x)))
        abre(pg)
        espera(pg, INSTALADO, 'mustimer-v7' if comeca == 'antigo' else ATUAL); pg, _ = reabre(cx, pg, erros)
        espera(pg, '() => !!navigator.serviceWorker.controller')
        pg.evaluate(CRIA_DADOS); antes = guarda(pg)
        pg.evaluate("caches.open('sorteador-v3').then(c => c.put('/12tons/', new Response('x')))")

        if comeca == 'antigo':
            estado['atraso'] = 3; t = abre(pg)
            print(f'  antes: com 3 s de atraso por pedido, abria em {t:.1f} s'); assert t > 3
            estado.update(atraso=0, sw_antigo=False); abre(pg)
            espera(pg, INSTALADO, ATUAL); abre(pg)  # recarregar no meio da troca não atrapalha
        # A versão antiga pode recriar o cache dela; cada abertura limpa de novo
        # Com pedidos lentos pendentes, a antiga pode ficar mais uma abertura; duas reaberturas têm que bastar
        pg.evaluate("caches.open('mustimer-v7')")
        for vezes in (1, 2):
            pg, _ = reabre(cx, pg, erros); pg.wait_for_timeout(1500)
            if not pg.evaluate("caches.has('mustimer-v7')"): break
        print(f'  {comeca}: versão nova no comando depois de {vezes} reabertura(s)')
        nomes = sorted(pg.evaluate("caches.keys()")); assert nomes == [ATUAL, 'sorteador-v3'], nomes  # o do SorTom fica
        confere_dados(pg, antes, comeca + ': depois de atualizar')

        # Internet péssima: cada pedido leva 6 s, e mesmo assim abre na hora
        estado.update(versao='B', atraso=6); pg, t = reabre(cx, pg, erros)
        assert t < 2 and versao(pg) == 'A', (t, versao(pg))
        print(f'  {comeca}: com 6 s de atraso por pedido, abre em {t:.1f} s')
        confere_dados(pg, antes, comeca + ': internet lenta')
        estado['atraso'] = 0; pg.wait_for_timeout(6500); abre(pg)
        assert versao(pg) == 'B', 'a versão nova aparece na abertura seguinte'

        # Uma chave só para a página; o que não é do app não passa pelo cache
        assert abre(pg, U + '?utm=1') < 2 and abre(pg, U + 'index.html') < 2; pg.wait_for_timeout(500)
        assert pg.evaluate("c => caches.open(c).then(c => c.keys()).then(k => k.length)", ATUAL) == 4
        assert pg.evaluate("fetch('./naoexiste.txt').then(r => r.status)") == 404

        cx.set_offline(True); t = abre(pg); assert t < 2 and versao(pg) == 'B'
        print(f'  {comeca}: sem internet, abre em {t:.1f} s')
        confere_dados(pg, antes, comeca + ': sem internet')
        pg.wait_for_selector('#opening', state='detached', timeout=12000)
        pg.click('#recoverCard .btn-primary'); pg.wait_for_timeout(1300)
        assert pg.evaluate("state.running && state.elapsedSec > 300 && state.repLog.length === 1"), 'continuar a sessão'
        assert not erros, erros; cx.close()


MEDE = """window.Q = []; requestAnimationFrame(function f() {
  const o = document.getElementById('opening');
  const aro = o && o.querySelector('.op-ring'); // pode ainda não ter chegado
  if (aro) {
    const m = new DOMMatrix(getComputedStyle(aro).transform);
    Q.push([performance.now(), (Math.atan2(m.b, m.a) * 180 / Math.PI + 360.001) % 360 - .001, +getComputedStyle(o).opacity, document.readyState]);
  } else if (!o && document.readyState === 'complete') { window.FIM = performance.now(); return; }
  requestAnimationFrame(f); });"""


def testa_abertura(b):
    estado.update(atraso=0, versao='A', sw_antigo=False)
    for freio in (1, 6, 12):
        cx = b.new_context(viewport={'width': 390, 'height': 844}, locale='pt-BR', service_workers='block'); pg = cx.new_page()
        pg.add_init_script(MEDE)
        cx.new_cdp_session(pg).send('Emulation.setCPUThrottlingRate', {'rate': freio})
        pg.goto(U, wait_until='commit'); pg.wait_for_function("window.FIM", timeout=40000)
        q, fim = pg.evaluate("[Q, FIM]")
        parado = [x for x in q if x[3] == 'loading']
        assert all(abs(x[1]) < .01 and x[2] == 1 for x in parado), 'o ícone fica parado enquanto carrega'
        mexe = [x[0] for x in q if .5 < x[1] < 239.5]; dura = (mexe[-1] - mexe[0]) / 1000; pico = max(x[1] for x in q)
        print(f'  processador {freio}x mais lento: movimento de {dura:.2f} s, aro até {pico:.0f} graus, {len(mexe)} quadros, some em {fim / 1000:.1f} s')
        assert dura > .55 and 239 < pico < 241, (freio, dura, pico); cx.close()

    # Som: um bipe, no primeiro tempo, junto com o movimento onde o navegador deixa; onde não deixa, nada, nem atrasado
    espia = """window.S = []; const st = AudioBufferSourceNode.prototype.start;
      AudioBufferSourceNode.prototype.start = function (...a) { S.push([this.buffer.duration, !!document.querySelector('#opening.go')]); return st.apply(this, a); };
      const cl = AudioContext.prototype.close; window.F = 0; AudioContext.prototype.close = function () { F++; return cl.call(this); };"""
    for nome, livre, extra, espera in (('liberado', True, {}, 1), ('bloqueado', False, {}, 0), ('movimento reduzido', True, {'reduced_motion': 'reduce'}, 0)):
        n = b.browser_type.launch(args=['--autoplay-policy=' + ('no-user-gesture-required' if livre else 'document-user-activation-required')])
        pg = n.new_context(service_workers='block', **extra).new_page(); pg.add_init_script(espia); pg.goto(U); pg.wait_for_timeout(4000)
        s, f = pg.evaluate('[S, F]'); assert len(s) == espera and all(abs(x[0] - .1) < .001 and x[1] for x in s), (nome, s)
        assert f == (0 if extra else 1), (nome, 'fecha o som', f)
        if not livre: pg.mouse.click(200, 300); pg.wait_for_timeout(300); assert pg.evaluate('S.length') == 0, 'som atrasado'
        n.close()
    print('  som: toca onde pode, cala onde não pode')

    # Saídas de segurança: script que quebra, página que não termina de chegar e toque para pular
    cx = b.new_context(java_script_enabled=False, service_workers='block'); pg = cx.new_page(); pg.goto(U)
    assert pg.is_visible('#opening'); pg.wait_for_timeout(8700); assert not pg.is_visible('#opening'), 'sem script, some em 8 s'; cx.close()
    cx = b.new_context(service_workers='block'); pg = cx.new_page()
    pg.route('**/mustimer/', lambda r: r.fulfill(content_type='text/html', body=open(PASTA + '/index.html', encoding='utf-8').read().replace('function initAudio', 'quebrou( function initAudio', 1)))
    pg.goto(U); pg.wait_for_selector('#opening', state='detached', timeout=6000); cx.close()
    cx = b.new_context(service_workers='block'); pg = cx.new_page(); pg.goto(U, wait_until='commit')
    pg.wait_for_selector('#opening'); pg.mouse.click(200, 200); assert pg.locator('#opening').count() == 0; cx.close()
    print('  saídas de segurança e toque para pular: ok')


with sync_playwright() as p:
    exe = os.environ.get('CHROME') or next(filter(None, map(shutil.which, ('google-chrome', 'chromium', 'chromium-browser'))), None)
    b = p.chromium.launch(args=['--no-sandbox'], **({'executable_path': exe} if exe else {}))
    print('Internet:'); testa_internet(b)
    print('Abertura:'); testa_abertura(b)
    b.close()
print('Tudo certo.')
