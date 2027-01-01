# Mustimer: memória do projeto

App de estudo musical (timer com sorteios, pausas, metrônomo, registro de repetições).
No ar em https://12tons.github.io/mustimer/ (GitHub Pages, branch `main`).

Antes de responder sobre a 12tons, a divulgação ou os planos, leia o documento privado "12tons: estado atual"
(https://claude.ai/artifact/SGryPNHBKV5KQccZYfH4hY). Se ele contradisser uma conversa antiga, vale o documento.
Este arquivo é público: não copiar para cá planos, datas nem assuntos pessoais.

## Combinados com o dono
- Ele é músico e não programa: explicar em português claro, sem jargão nem bajulação.
- Ele decide o que o app faz; a IA cuida do código e recomenda uma opção quando houver escolha.
- Uma mudança por vez, testada no celular antes da próxima.
- Nada é publicado sem o ok dele. Dizer com sinceridade o que foi testado e o que não foi.

## Arquivos
- `index.html`: o app inteiro.
- `sw.js`: abre na hora com a cópia guardada e busca a versão nova por trás, que aparece na **abertura
  seguinte**. Ao conferir uma publicação no celular, abrir duas vezes. Só mudar a versão do cache ao
  mudar o próprio `sw.js` ou a lista de arquivos, não a cada alteração do `index.html`.
- `testes/teste_arranque.py`: internet lenta, sem internet, celular lento e vinda da versão antiga.
  Rodar ao mexer no `sw.js` ou na abertura.
- `testes/teste_tablet.py`: tela da sessão no tablet e no celular, em pé e deitado, nos 6 idiomas.
  Rodar ao mexer na tela da sessão. `MUSTIMER_FOTOS=pasta` guarda fotos.
- `testes/teste_instalar.py`: link `#instalar`, idioma pelo link e logo do rodapé. Rodar ao mexer na
  instalação, no guia ou no idioma.
- `testes/teste_metronomo.py`: ligar e desligar o metrônomo no meio da sessão. Rodar ao mexer no quadro dele.
- `testes/teste_evolucao.py`: aba Evolução e o metrônomo guardado em cada sessão. Rodar ao mexer nela, no
  histórico ou no compartilhamento.
- `manifest.json` e ícones: app instalado.

## Cuidados
- Há alunos usando. O histórico fica no localStorage de cada aparelho: não mudar as chaves
  `mustimer_*` nem o formato dos dados sem migração, e não mudar o endereço do app.
- Os blocos no fim do `index.html` substituem funções do começo (`window.startSession`,
  `adjustBpm`, `syncMetronome` etc.). Antes de editar uma função, procurar `window.nomeDela`.
- Todo texto novo precisa dos 6 idiomas: pt, en, es, de, fr, it.

## Decisões
- 2026-12-25: o cronômetro conta pelo relógio real. O tempo com a tela bloqueada conta como
  estudo; o tempo em pausa, não. Um sorteio que cairia nesse período espera o aluno voltar.
- 2026-12-25: a sessão em andamento é salva a cada 5 s (`mustimer_active_session_v1`). Se o app
  fechar, ele oferece continuar ou salvar. O tempo com o app fechado não conta.
- 2026-12-25: assinatura 12tons (marca do dono) no rodapé do app e na imagem do relatório. Desde
  2026-12-27, a do rodapé leva a https://12tons.github.io (página da marca), em outra aba.
- 2026-12-25: não usar "bloco" no app: lembra prática blocada, o oposto da proposta. O preset de
  50 min virou "Longa" (sessão longa).
- 2026-12-25: clicar fora do cartão não fecha o guia rápido (fechava sem querer no computador e
  não abria mais sozinho). Fecha só no Pular, no X, no fim ou com Esc.
- 2026-12-25: tela inicial: cada assunto tem o próprio metrônomo, recolhido dentro da sua caixa.
  Pausas e sons (alarmes, clique e volume) valem para a sessão toda e ficam recolhidos no fim.
  Fechadas, as gavetas mostram um resumo. "Iniciar Sessão" fica sempre à vista.
- 2026-12-25: o guia abre sempre que o app abre, até a pessoa tocar em "Não abrir mais ao iniciar"
  (`mustimer_quickstart_off_v1`); aí um destaque mostra o "?". Não abre se houver sessão interrompida.
- A pausa é única da sessão e nunca interrompe o Assunto 2: espera o "Terminei".
- 2026-12-25: o Assunto 2 tem dois modos (`practiceMode`): "Sorteio surpresa" (`random`, padrão) e
  "Turnos alternados" (`turns`). O app lembra o último modo e os minutos (`mustimer_practice_mode_v1`).
  Nos turnos:
  - minutos separados por assunto; no fim, toca o aviso e espera o toque (estado `wait`);
  - na espera, o relógio da sessão continua (a troca de partitura faz parte do estudo) e o metrônomo
    silencia; o turno seguinte só conta a partir do toque; se a sessão acabar na espera, ela termina;
  - a espera entra no tempo total da sessão, mas não no tempo de nenhum assunto; repetições marcadas
    nela vão para o assunto que acabou de terminar;
  - a pausa programada só entra na troca de turno e, depois dela, o app espera o toque.
- 2026-12-25: o título do app é "Mustimer" em todos os idiomas. Em português, não usar "timer":
  é "temporizador" no subtítulo e "Sessão" na aba (em espanhol, "Sesión").
- 2026-12-25: o nome no topo é um desenho vetorial (fonte Outfit), azul clarinho `#cde3fe` com o "i"
  laranja `#f59e0b`: as cores do Assunto 1 e do Assunto 2. O dono prefere visual minimalista.
- 2026-12-25: a primeira caixa da tela inicial é a da sessão: presets, duração total e "Como intercalar
  os assuntos". Nos turnos, os dois assuntos têm o mesmo peso e cada caixa tem a duração do seu turno;
  no sorteio, são "Foco Principal" e "Sorteio Surpresa".
- 2026-12-25: presets personalizados (`mustimer_presets_v1`): guardam duração, modo, tempos e pausas; não
  guardam itens de estudo. Uma caixinha, desmarcada por padrão, guarda também o metrônomo dos dois
  assuntos e o som do clique (sem o volume); sem ela, o preset não mexe no metrônomo da tela. Salvar com o mesmo nome atualiza. Os três de fábrica não se
  apagam. Vão no backup; backups antigos, sem presets, continuam válidos.
- 2026-12-25: usar os símbolos "h", "min" e "s" com espaço ("1 h 15 min"), nunca "m" para minutos.
- 2027-01-01: Evolução em duas telas: a lista de itens com o último BPM e, ao tocar, o relatório do item, com o
  gráfico do BPM final por sessão. Sem cartões na lista, medalhas, metas ou uma linha por BPM: as repetições são
  agrupadas em faixas de 10 BPM, pelo BPM de cada uma. Não interpolar nem inventar o que falta.
- 2027-01-01: cada sessão guarda `metro` (`{ main: { start, end, beats }, challenge }`), campo opcional. Um andamento
  só conta depois de 5 s, ou ao marcar uma repetição. Sessões antigas usam o BPM das repetições e ficam sem compasso.
- 2026-12-25: na Evolução, os assuntos se chamam "Assunto 1" e "Assunto 2", não "Foco" e "Desafio".
- 2026-12-25: ritmos do usuário (`mustimer_rhythms_v1`): grupo "Meus ritmos" na lista do metrônomo, comum
  aos dois assuntos. Guardam tempos, subdivisão e acentos, sem o andamento, como os ritmos de fábrica.
  Salvar com o mesmo nome atualiza. Vão no backup.
- 2026-12-26: cada item de estudo lembra o último metrônomo usado (`mustimer_item_metro_v1`): andamento,
  ritmo, acentos e se estava ligado. Vale o último andamento da sessão, não o mais rápido, em qualquer um
  dos dois assuntos. Item novo começa do zero, a não ser que a pessoa já tenha ajustado à mão. Vai no
  backup, que só completa o que falta no aparelho. Sons e volume também são lembrados
  (`mustimer_last_sounds_v1`), fora do backup.
- 2026-12-26: campos fora do limite são corrigidos ao iniciar a sessão (máximo de 240 min).
- 2026-12-30: ícone novo, do dono: cronômetro com aro em três partes (uma laranja, duas azuis) e uma colcheia. É
  vetorial: o desenho está no SVG da abertura, no começo do `index.html`. A abertura, também dele, é um
  compasso de 3/4 em 1,2 s, sem som (o dono testou com bipe e tirou): o aro avança um terço de volta no segundo e
  no terceiro tempo. Um toque pula. O ícone fica parado até o app
  carregar, e só então a classe `go` solta o movimento, para não encurtar em celular lento. Se nenhum script
  rodar, ela some em 8 s.
- 2026-12-30: ao mudar o ícone, dar nome novo aos arquivos (hoje, `icon3-*`): o Chrome 144 em diante não percebe
  imagem trocada com o mesmo nome. `icon3-maskable-512.png` tem margem maior, para o recorte do Android, e
  `icon3-apple-180.png` não tem cantos transparentes, para o iPhone. `icon-192.png` e `icon-512.png` ficam, com o
  desenho novo, para quem os usa de fora.
- 2026-12-26: o `sw.js` só apaga caches antigos que começam com `mustimer-`, a cada abertura, porque o
  SorTom do dono fica no mesmo endereço (12tons.github.io).
- 2026-12-26: o `sw.js` não usa `skipWaiting` nem `clients.claim`, de propósito: uma versão nova dele assume
  ao fechar e abrir o app. Trocar com o app aberto travava, raramente, uma página recarregada naquele
  instante (nos testes, 0 em 90 sem eles; 10 em 110 no modelo do SorTom).
- 2026-12-26: convite para instalar no topo, entre o título e as abas, nas três abas. Some durante a sessão
  e no resumo dela, no app instalado, depois de instalar e para quem toca no X
  (`mustimer_install_banner_off_v1`). Se o convite do navegador (`beforeinstallprompt`) chegar com a
  janela de instruções aberta, aparece nela o botão "Instalar agora". A frase de aguardar meio minuto só
  aparece no Chrome e no Edge do computador e do Android.
- 2026-12-26: revisão geral feita.
- 2026-12-26: ajuda para instalar no Firefox, com os mesmos textos do SorTom (repositório `12tons/12tons`).
  No Linux e no Mac, ele não instala apps: a janela avisa, oferece "Copiar link" e a faixa do topo diz
  "Como instalar". No Windows, instala pela barra de endereço (Firefox 143 ou mais novo).
- 2026-12-26: tablet e computador (a partir de 700 x 600 px): só a sessão em andamento cresce, para ler da
  estante (classe `in-session` no `body`; estilos no bloco TABLET, no fim do `index.html`). Deitado, a
  partir de 900 px: tempo e assunto à esquerda; metrônomo, repetições e Pausar/Encerrar à direita, sem
  rolar. "Terminei" e "Começar Assunto" ficam sob o relógio. A tela inicial e o resumo continuam na
  coluna de 480 px. No celular, nada muda. O app instalado pode girar (`orientation: any`).
- 2026-12-26: o tamanho pequeno é argumento de divulgação: não incluir arquivos pesados.
- 2026-12-26: licença GPL versão 3, em nome de Pedro Azevedo Sollero, 2026: texto oficial no `LICENSE` (não editar) e
  aviso no começo do `index.html`. Só incluir código, sons ou imagens de terceiros compatíveis com ela.
- 2026-12-27: endereço terminado em `#instalar` (usado na página da marca) abre direto a janela de instalação,
  sem abertura nem guia. O app instalado ignora, e uma sessão em andamento não é interrompida. O `#instalar`
  sai do endereço logo depois: ao recarregar, tudo volta ao normal, inclusive o guia.
- 2026-12-27: dentro do Instagram, Facebook, TikTok e outros aplicativos com navegador próprio, a janela de
  instalação explica como abrir no Chrome ou no Safari e oferece "Copiar link" (já com `#instalar`). O nome da
  opção no menu varia com a versão do aplicativo, por isso o texto não promete um nome exato. Só nesse caso o
  `#instalar` fica no endereço, para a janela reaparecer no navegador de verdade.
- 2026-12-27: idioma pelo link, no formato do SorTom: `?lang=es#instalar` (`?lang` antes do `#`; não mudar).
  Ordem: escolhido no app, link, aparelho. O do link fica guardado como escolha (`mustimer_lang_chosen_v1`), e
  outro link depois não o troca. `mustimer_lang` é gravado a cada abertura, mesmo sem escolha: não serve de prova.
- 2026-12-30: na sessão, o quadro do metrônomo mostra só o assunto da vez, com a cor dele e uma chave de liga e
  desliga. Mostrar os dois assuntos juntos confundia. Desligado, o quadro é uma linha só. Na espera e na pausa dos
  turnos, ele vale para o próximo assunto (`getMetroTopic`); as repetições continuam no que terminou.
- 2026-12-31: a cópia da sessão em andamento só é apagada depois que o histórico foi mesmo gravado. Se a gravação
  falhar, "Salvo no histórico" não aparece, e o app oferece a sessão de novo ao reabrir. `persistFinishedSession`
  devolve `false` só nesse caso.
- 2027-01-01: o aparelho pode cortar o áudio no meio da sessão (ligação, outro aplicativo) e o metrônomo ficava
  "Ligado" sem som. Agora `checkAudio` confere a cada segundo se o relógio do som anda e, se parar, cria um áudio
  novo (`resetAudio`). Ligar a chave na sessão e sair da pausa também criam um.

## Ideias para depois
- Organizar o código, juntando os blocos que se sobrepõem.
