"""Aba Evolução: lista, relatório do item, gráfico, apagar sessão, compartilhar e o metrônomo guardado na sessão.
Os dados são inventados e ficam só no navegador do teste. MUSTIMER_FOTOS=pasta guarda fotos."""
import functools, http.server, json, os, pathlib, threading
from playwright.sync_api import sync_playwright

RAIZ = pathlib.Path(__file__).resolve().parent.parent
FOTOS = os.environ.get('MUSTIMER_FOTOS')
falhas = []


def ok(nome, certo, extra=''):
    print('ok   ' if certo else 'FALHA', nome, extra if not certo else '')
    if not certo:
        falhas.append(nome)


class Quieto(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quieto, directory=str(RAIZ)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
U = f'http://localhost:{srv.server_port}/'

ITENS = [{'id': 'bach', 'name': 'Bach: Prelúdio em Sol'}, {'id': 'esc', 'name': 'Escala de Lá maior'}, {'id': 'novo', 'name': 'Leitura'}]
FINAIS = [62, 66, 72, 72, 80, 84, 88, 92]
DIAS = ['2026-12-12', '2026-12-15', '2026-12-18', '2026-12-21', '2026-12-24', '2026-12-27', '2026-12-29', '2027-01-01']
MIN = [25, 26, 27, 28, 29, 30, 31, 32]           # 3 h 48 min
ESC = [14, 14, 15, 15, 15, 15, 15, 15]           # 1 h 58 min
Q = ['hard'] * 29 + ['medium'] * 25 + ['easy'] * 30


def sessao(i):
    fim = FINAIS[i]
    reps = [dict(role='main', itemId='bach', itemName='x', quality=q, bpm=fim - 8 + (n % 9 if n else 0), elapsedSec=n)
            for n, q in enumerate(Q[i::8])]
    # avaliação desconhecida na escala: só o total é mostrado
    reps += [dict(role='challenge', itemId='esc', itemName='y', quality=None, bpm=None, elapsedSec=90 + n) for n in range(4)]
    return dict(id=f's{i}', dateISO=DIAS[i] + 'T15:00:00.000Z', durationSec=(MIN[i] + ESC[i]) * 60, mainSec=MIN[i] * 60,
                challengeSec=ESC[i] * 60, mainItemId='bach', mainItemName='x', challengeItemId='esc', challengeItemName='y',
                challengesDone=2, totalChallenges=2, practiceMode='turns', turnsDone=4, repLog=reps,
                metro={'main': {'start': fim - 8, 'end': fim, 'beats': 4}, **({'challenge': {'start': 114, 'end': 114, 'beats': 3}} if i == 7 else {})})


BASE = [sessao(i) for i in range(8)][::-1]
V = '#historyView '

with sync_playwright() as p:
    nav = p.chromium.launch()
    erros = []

    def novo(sessoes=BASE, itens=ITENS, lang='pt', w=390, h=844, aba=True):
        c = nav.new_context(viewport={'width': w, 'height': h}, locale='pt-BR', timezone_id='America/Bahia', service_workers='block',
                            permissions=['clipboard-read', 'clipboard-write'])
        g = c.new_page()
        g.on('pageerror', lambda v: erros.append(str(v)))
        g.clock.set_fixed_time('2027-01-01T20:00:00Z')
        g.goto(U)
        g.evaluate("""([s, i, l]) => { localStorage.clear(); localStorage.mustimer_quickstart_off_v1 = '1'; localStorage.mustimer_install_banner_off_v1 = '1';
          localStorage.mustimer_lang = l; localStorage.mustimer_lang_auto_v1 = '1'; localStorage.mustimer_sessions_v1 = JSON.stringify(s); localStorage.mustimer_items_v1 = JSON.stringify(i) }""", [sessoes, itens, lang])
        abre(g, aba)
        return g

    def abre(g, aba=True):
        g.reload()
        g.evaluate("document.getElementById('opening') && document.getElementById('opening').remove()")
        if aba:
            g.click('.nav-tab[data-tab=history]')

    def foto(g, nome):
        if FOTOS:
            g.screenshot(path=os.path.join(FOTOS, nome + '.png'), full_page=True)

    txt = lambda g, s: ' '.join(g.inner_text(V + s).replace('\xa0', ' ').split())
    guardado = lambda g: g.evaluate("JSON.parse(localStorage.mustimer_sessions_v1).length")

    g = novo()
    foto(g, 'evo-lista')
    itens = [' '.join(x.replace('\xa0', ' ').split()) for x in g.locator(V + '.evo-item').all_inner_texts()]
    ok('lista: Bach', all(x in itens[0] for x in ('Bach: Prelúdio em Sol', '3 h 48 min · 8 sessões', '29', '25', '30', '92')), itens)
    ok('lista: Escala só com o total', all(x in itens[1] for x in ('1 h 58 min · 8 sessões', '32 repetições', '114')) and 'Difícil' not in itens[1], itens)
    ok('lista: item sem prática no período', 'Sem prática' in itens[2] and '—' in itens[2], itens)

    g.set_viewport_size({'width': 390, 'height': 420}); g.evaluate('scrollTo(0, 260)'); y0 = g.evaluate('scrollY')
    g.click(V + '.evo-item >> nth=0')
    ok('relatório: título', txt(g, '.evo-title') == 'Bach: Prelúdio em Sol')
    g.click(V + '.evo-back'); g.wait_for_timeout(150)
    ok('voltar devolve a posição da lista', abs(g.evaluate('scrollY') - y0) < 2 and g.locator(V + '.evo-items').count() == 1, [y0, g.evaluate('scrollY')])
    g.click(V + '.evo-item >> nth=0'); g.go_back(); g.wait_for_timeout(150)
    ok('o "voltar" do celular também volta à lista', g.locator(V + '.evo-items').count() == 1 and g.url == U)
    g.click(V + '.evo-item >> nth=0'); g.click('.nav-tab[data-tab=library]'); g.wait_for_timeout(100); g.click('.nav-tab[data-tab=history]')
    ok('trocar de aba recomeça pela lista', g.locator(V + '.evo-items').count() == 1)
    g.set_viewport_size({'width': 390, 'height': 844})

    g.click(V + '.evo-item >> nth=0')
    foto(g, 'evo-item')
    ok('cartão: 92 BPM e +30 BPM', txt(g, '.evo-big') == '92 BPM +30 BPM', txt(g, '.evo-big'))
    ok('rodapé com os tempos', txt(g, '.evo-foot >> nth=0') == '3 h 48 min · 8 sessões · 4 tempos', txt(g, '.evo-foot >> nth=0'))
    c = [(float(a.get_attribute('cx')), float(a.get_attribute('cy'))) for a in g.locator('#evoSvg circle').all()]
    passo = [b[0] - a[0] for a, b in zip(c, c[1:])]
    escala = [(c[0][1] - y) / (v - 62) for (_, y), v in zip(c, FINAIS) if v > 62]
    ok('gráfico: 8 pontos, mesmo espaço, patamar e escala fiel', len(c) == 8 and max(passo) - min(passo) < .3 and c[2][1] == c[3][1]
       and max(escala) - min(escala) < .05, c)
    ok('gráfico: primeiro e último valores', g.locator('#evoSvg text').all_text_contents() == ['62', '92'])
    b = g.locator('#evoSvg').bounding_box(); g.mouse.click(b['x'] + c[1][0] + 6, b['y'] + 100)
    ok('tocar num ponto mostra data e BPM', g.locator('#evoSvg text').last.text_content() == '15 dez · 66 BPM', g.locator('#evoSvg text').last.text_content())
    foto(g, 'evo-ponto')
    g.focus('#evoSvg'); g.keyboard.press('End')
    ok('teclado também', g.locator('#evoSvg text').last.text_content() == '1 jan · 92 BPM')
    ok('repetições', txt(g, '.evo-three') == '29 Difícil 25 Médio 30 Fácil', txt(g, '.evo-three'))
    ok('"Por andamento" começa fechado', g.locator(V + '.evo-ranges').count() == 0)
    g.click(V + '.evo-tempo')
    faixas = g.evaluate("""() => { const o = {}; for (const r of getItemReport('bach').reps) { const k = Math.floor(r.bpm / 10) * 10; o[k] = (o[k] || 0) + 1 } return o }""")
    lidas = {}
    for li in g.locator(V + '.evo-ranges li').all():
        k = li.locator('strong').inner_text()
        lidas[k.split('–')[0]] = sum(int(''.join(ch for ch in s if ch.isdigit())) for s in li.locator('.evo-item-q > span').all_inner_texts())
    ok('faixas de 10 BPM pelas repetições reais', lidas == faixas and sum(lidas.values()) == 84, [lidas, faixas])
    ok('sessões: só a última', g.locator(V + '.evo-sess').count() == 1 and txt(g, '.evo-sess-row') == '1 jan 32 min 84 → 92 BPM', txt(g, '.evo-sess-row'))
    g.click(V + '.evo-sess-row'); foto(g, 'evo-aberto')
    ok('abrir a linha mostra o detalhe', 'de 84 a 92 bpm' in txt(g, '.evo-sess-info').lower() and '4 tempos' in txt(g, '.evo-sess-info') and 'repetições' in txt(g, '.evo-sess-info'), txt(g, '.evo-sess-info'))
    g.click(V + '[data-act=all]')
    ok('ver todas: 8, da mais recente para a mais antiga', g.locator(V + '.evo-sess').count() == 8 and g.locator(V + '.evo-sess-row strong').first.inner_text() == '1 jan'
       and g.locator(V + '.evo-sess-row strong').last.inner_text() == '12 dez')

    # Apagar
    g.click(V + '.evo-more >> nth=0'); g.click(V + '[data-act=ask]'); foto(g, 'evo-apagar')
    ok('confirmação: o foco vai para Cancelar', g.evaluate("document.activeElement.dataset.act") == 'cancel')
    g.keyboard.press('Enter')
    ok('cancelar preserva tudo', guardado(g) == 8 and g.locator(V + '.evo-sess').count() == 8 and not g.locator(V + '.evo-sess-menu').count())
    g.click(V + '.evo-more >> nth=0'); g.click(V + '[data-act=ask]'); g.click(V + '[data-act=delete]')
    ok('apagar a última: relatório atualizado', guardado(g) == 7 and txt(g, '.evo-big') == '88 BPM +26 BPM' and g.locator('#evoSvg circle').count() == 7)
    ok('  texto compartilhado também', '88 BPM (+26 BPM)' in g.evaluate('buildPeriodReportText()') and '92' not in g.evaluate('buildPeriodReportText()').split('BPM final')[1].split('\n')[0])
    g.click(V + '.evo-back')
    ok('  e a lista', '88' in g.locator(V + '.evo-item').first.inner_text() and '7 sessões' in g.locator(V + '.evo-item').first.inner_text())
    abre(g)
    ok('  continua apagada ao reabrir', guardado(g) == 7 and '88' in g.locator(V + '.evo-item').first.inner_text())
    g.click(V + '.evo-item >> nth=0'); g.click(V + '.evo-more'); g.click(V + '[data-act=ask]')
    g.evaluate("Storage.prototype.setItem = () => { throw new Error('cheio') }; 0"); g.click(V + '[data-act=delete]')
    ok('se não der para gravar, avisa e mantém', 'Não foi possível' in txt(g, '#evoDeleteError') and g.evaluate('sessionHistory.length') == 7)

    # Período
    g = novo(); g.click(V + '[data-v="7"]')
    ok('7 dias: recalcula', '3 sessões' in txt(g, '.evo-item >> nth=0'), txt(g, '.evo-item >> nth=0'))
    g.click(V + '.evo-item >> nth=0')
    ok('  o período acompanha o relatório', txt(g, '.evo-big') == '92 BPM +8 BPM' and g.get_attribute(V + '[data-v="7"]', 'aria-pressed') == 'true', txt(g, '.evo-big'))
    g.click(V + '[data-v=all]'); g.click(V + '.evo-back')
    ok('  e volta junto', g.get_attribute(V + '[data-v=all]', 'aria-pressed') == 'true')
    ok('  sem mexer no modo da tela inicial', g.locator('[data-mode=random].active').count() == 1)

    # Compartilhar
    g = novo(); g.click(V + '.evo-share'); g.wait_for_selector('#mts-overlay.mts-open'); g.wait_for_timeout(400)
    g.click('#copyPeriodReportBtn'); t1 = g.evaluate('navigator.clipboard.readText()')
    ok('lista: compartilha o resumo do período', 'Bach' in t1 and 'Escala' in t1 and '114 BPM' in t1, t1)

    def imagem(g, nome):
        src = g.get_attribute('#mts-preview-img', 'src')
        if FOTOS and src.startswith('data'):
            import base64
            open(os.path.join(FOTOS, nome + '.png'), 'wb').write(base64.b64decode(src.split(',')[1]))
        return len(src)

    ok('  com imagem', imagem(g, 'evo-img-lista') > 20000)
    g.click('#mts-close-btn')
    ok('  fechar devolve o foco', g.evaluate("document.activeElement.dataset.act") == 'share')
    g.click(V + '.evo-item >> nth=0'); g.click(V + '.evo-share'); g.wait_for_timeout(400); g.click('#copyPeriodReportBtn')
    t2 = g.evaluate('navigator.clipboard.readText()').replace('\xa0', ' ')
    ok('item: só ele, com o metrônomo', 'Escala' not in t2 and '92 BPM (+30 BPM) · 4 tempos' in t2 and '84 → 92 BPM' in t2, t2)
    ok('  com imagem', imagem(g, 'evo-img-item') > 20000)

    # Casos de borda
    def variante(finais, **mais):
        out = []
        for i, v in enumerate(finais):
            s = sessao(i); s['repLog'] = []; s['metro'] = {'main': {'start': v, 'end': v, 'beats': 4}} if v else {}
            s.update(mais); out.insert(0, s)
        return out

    def item(ss, **k):
        g = novo(ss, **k); g.click(V + '.evo-item >> nth=0'); return g

    g = item(variante([90, 84, 80])); ok('BPM caindo', txt(g, '.evo-big') == '80 BPM −10 BPM', txt(g, '.evo-big'))
    ok('  zero repetições não inventa avaliação', not g.locator(V + '.evo-three').count() and not g.locator(V + '.evo-tempo').count())
    g = item(variante([80, 80, 80])); ys = {a.get_attribute('cy') for a in g.locator('#evoSvg circle').all()}
    ok('BPM constante: linha reta', len(ys) == 1 and txt(g, '.evo-big') == '80 BPM ±0 BPM', txt(g, '.evo-big'))
    g = item(variante([80])); ok('uma sessão: um ponto, sem variação', g.locator('#evoSvg circle').count() == 1 and txt(g, '.evo-big') == '80 BPM' and not g.locator(V + '[data-act=all]').count())
    g = item(variante([70, None, 80, 84])); d = g.get_attribute('#evoSvg path', 'd')
    ok('sessão sem BPM: vazio na linha', d.count('M') == 2 and g.locator('#evoSvg circle').count() == 3, d)
    foto(g, 'evo-lacuna')
    g = item(variante([None, None])); ok('sem BPM nenhum', 'Sem BPM registrado' in txt(g, '.evo-card >> nth=0') and not g.locator('#evoSvg').count())
    ss = variante([70, 80]); ss[0]['metro']['main']['beats'] = 3; g = item(ss); ok('compassos variados', 'Compassos variados' in txt(g, '.evo-foot >> nth=0'))
    antigas = [dict(x) for x in BASE]
    for x in antigas: x.pop('metro')
    g = item(antigas); ok('histórico antigo: BPM pelas repetições, sem inventar compasso', 'tempos' not in txt(g, '.evo-foot >> nth=0') and ' BPM' in txt(g, '.evo-big'), txt(g, '.evo-foot >> nth=0'))
    mesmo = variante([80]); mesmo[0].update(challengeItemId='bach', metro={'main': {'start': 70, 'end': 74, 'beats': 4}, 'challenge': {'start': 76, 'end': 80, 'beats': 4}})
    g = item(mesmo); ok('mesmo item nos dois assuntos', txt(g, '.evo-sess-row').endswith('70 → 80 BPM') and '39 min' in txt(g, '.evo-sess-row'), txt(g, '.evo-sess-row'))
    g = novo([]); ok('período vazio', 'Nenhuma sessão' in txt(g, '.evo-empty') and g.locator(V + '.evo-item').count() == 3 and not g.locator(V + '.evo-share').count())
    g = novo([], []); foto(g, 'evo-vazio')
    g = novo(itens=[dict(ITENS[0]), {'id': 'z', 'name': ITENS[0]['name']}])
    ok('títulos iguais: itens separados, e o apagado da biblioteca continua', g.locator(V + '.evo-item').count() == 3)
    muitas = []
    for i in range(60):
        s = sessao(7); s['id'] = f'm{i}'; s['dateISO'] = f'2026-{10 + i // 25:02d}-{1 + i % 25:02d}T12:00:00Z'; s['metro'] = {'main': {'start': 60, 'end': 60 + i % 30, 'beats': 4}}; muitas.insert(0, s)
    g = novo(muitas); g.click(V + '[data-v=all]'); g.click(V + '.evo-item >> nth=0'); foto(g, 'evo-60')
    ok('60 sessões: só dois rótulos', g.locator('#evoSvg circle').count() == 60 and g.locator('#evoSvg text').count() == 2)
    g = novo([dict(BASE[0], mainItemName='<img src=x onerror=erro()>', mainItemId='<b>"x"')]); ok('nome com símbolos não vira código', g.locator(V + 'img').count() == 0)

    # Larguras e idiomas
    MEDE = """() => { const out = []; if (document.documentElement.scrollWidth > innerWidth) out.push('rola de lado');
      for (const e of document.querySelectorAll('#historyView *')) { if (e.closest('svg') || e.closest('.evo-sr')) continue; const r = e.getBoundingClientRect(); if (!r.width) continue;
        if (r.right > innerWidth + 1 || r.left < -1) out.push('fora: ' + e.className);
        if (e.tagName === 'BUTTON' && r.height < 44) out.push('toque pequeno: ' + e.className + e.dataset.act + r.height);
        if (e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display !== 'inline') out.push('vaza: ' + e.className + e.tagName);
        if (e.children.length === 0 && e.textContent.trim() && parseFloat(getComputedStyle(e).fontSize) < 13) out.push('letra: ' + e.textContent) } return [...new Set(out)] }"""
    longo = [dict(ITENS[0], name='Donaudampfschifffahrtsgesellschaft: Präludium und Fuge Nr. 24 in h-Moll, zweiter Teil, Takte 40–72'), *ITENS[1:]]
    for larg in (320, 390, 430, 820):
        for l in ('pt', 'en', 'es', 'de', 'fr', 'it'):
            g = novo(itens=longo, lang=l, w=larg); m = g.evaluate(MEDE)
            if larg == 320 and l == 'de': foto(g, 'evo-lista-de-320')
            g.click(V + '.evo-item >> nth=0'); g.click(V + '.evo-tempo'); g.click(V + '[data-act=all]'); g.click(V + '.evo-sess-row >> nth=0'); g.click(V + '.evo-more >> nth=0')
            m += g.evaluate(MEDE); g.click(V + '[data-act=ask]'); m += g.evaluate(MEDE)
            if larg == 320 and l in ('de', 'fr'): foto(g, f'evo-item-{l}-320')
            t = g.inner_text(V); ok(f'{l}, {larg} px', not m and 'undefined' not in t and '{' not in t and 'evo' not in t.split(), m[:5])
            g.context.close()

    # O metrônomo usado entra no histórico, mesmo sem repetições
    g = novo([], aba=False)
    r = g.evaluate("""() => { setPracticeMode('turns'); startSession(); const anda = n => { for (let i = 0; i < n; i++) advanceOneSecond() };
      anda(8); state.metroOnMain = true; state.metroBpmMain = 60; anda(3); state.metroBpmMain = 70; anda(6); state.metroBpmMain = 75; anda(2); state.metroBpmMain = 82; anda(7);
      endTurn(); anda(20); beginTurn(); anda(10); endTurn(); beginTurn(); anda(3); finishSession(true); return sessionHistory[0].metro }""")
    ok('sessão guarda o BPM inicial e o final, sem os de passagem', r == {'main': {'start': 70, 'end': 82, 'beats': 4}}, r)
    r = g.evaluate("""() => { state.running = false; startSession(); state.metroOnMain = true; state.metroBpmMain = 91; logRep('easy'); for (let i = 0; i < 12; i++) advanceOneSecond(); finishSession(true); return [sessionHistory[0].metro.main, sessionHistory.length] }""")
    ok('  marcar repetição vale na hora', r[0]['start'] == 91 and r[1] == 2, r)
    g = novo([], aba=False); b = g.evaluate("""() => { startSession(); for (let i = 0; i < 12; i++) advanceOneSecond(); saveActiveSession(); finishSession(true); return sessionHistory[0].metro }""")
    ok('  sem metrônomo, fica vazio', b == {}, b)

    ok('sem erros na página', not erros, erros)
    nav.close()

print('Tudo certo.' if not falhas else f'{len(falhas)} falha(s): {falhas}')
raise SystemExit(bool(falhas))
