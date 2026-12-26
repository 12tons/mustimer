# Mustimer: memória do projeto

App de estudo musical (timer com sorteios, pausas, metrônomo, registro de repetições).
No ar em https://12tons.github.io/mustimer/ (GitHub Pages, branch `main`).

## Combinados com o dono
- Ele é músico e não programa: explicar em português claro, sem jargão nem bajulação.
- Ele decide o que o app faz; a IA cuida do código e recomenda uma opção quando houver escolha.
- Uma mudança por vez, testada no celular antes da próxima.
- Nada é publicado sem o ok dele. Dizer com sinceridade o que foi testado e o que não foi.

## Arquivos
- `index.html`: o app inteiro.
- `sw.js`: uso offline. Busca na internet primeiro, então não precisa mudar a versão do cache
  a cada alteração do `index.html`; só quando mudar o próprio `sw.js` ou a lista de arquivos.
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
- 2026-12-25: assinatura 12tons (marca do dono) no rodapé do app e na imagem do relatório, sem link.
- 2026-12-25: não usar "bloco" no app: lembra prática blocada, o oposto da proposta. O preset de
  50 min virou "Longa" (sessão longa).

## Ideias para depois
- Modo "Turnos alternados" para o Assunto 2, ao lado do "Sorteio surpresa": tempos separados por
  assunto e espera pelo toque do músico a cada troca. Detalhes ainda em conversa com o dono.
- Presets personalizados, incluídos no backup.
- Simplificar a tela inicial (um aluno ficou perdido no começo; o dono vai perguntar com o quê).
- Organizar o código, juntando os blocos que se sobrepõem.
