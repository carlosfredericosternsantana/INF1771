<h1 style="border : none">Trabalho 1 - INF1771</h1>
<h3 style="">Trabalho feito por : </h3><ul>
    <li>Carlos Frederico Stern Sant'ana - 2511920</li>
    <li>Luis Felipe Gadelha - 2210308</li>
    <li>Felipe Peixoto - 2211750</li>
</ul><h2 style="border : none">A proposta</h2>Optamos por seguir uma abordagem diferente , o fato é que seguir de maneira conflituosa no mapa é estritamente dificil
porque eu teria que garantir ou um último tiro ou atacar ele múltiplas vezes para talvez sequer conseguir uma eliminação
por isso pensamos em fazer um bot que foca mais nos tesouros do mapa .
Fizemos ele seguir percursos em L e em S para que sua trajetória fosse difícil de acertar com projéteis e para que ele possa explorar o mapa e cobrir novas áreas

implementamos também uma memória dentro do bot para ele funcionar de maneira análoga ao agnte lógico do trabalho 2 , que ele vai sempre optar por priorizar casas seguras não exploradas e depois reaver
outras possibilidades . 

Ele também tem uma mecânica de fugir ao encontrar jogadores tentando se manter vivo a qualquer custo , por isso o nome Ligeirinho .
<h2>Como o agente funciona</h2><p>O agente mant?m uma memoria das casas visitadas, bloqueadas, dos itens encontrados e dos riscos inferidos por brisa. Como o mapa completo nao e fornecido, essas informacoes sao acumuladas durante a partida.</p><h3>Movimentacao</h3><ul>
    <li><strong>L de exploracao:</strong> avanca duas casas, vira 90 graus e avanca uma casa na perpendicular.</li>
    <li><strong>S compacto:</strong> atravessa duas casas, desloca-se lateralmente uma casa, retorna por duas, desloca-se novamente e avanca mais duas. O percurso cobre uma area 3 x 3.</li>
    <li>O bot avalia os padroes L e S em diferentes orientacoes e escolhe o trecho que melhor combina casas novas e seguranca.</li>
    <li>Um trecho e interrompido ao detectar bloqueio, brisa ou jogador; o bot atualiza a memoria e planeja novamente.</li>
</ul><h3>Memoria e seguranca</h3><ul>
    <li>Ao receber <code>blocked</code>, o destino da ultima tentativa de movimento e registrado como bloqueado.</li>
    <li><code>breeze</code> indica que ha um poco ou obstaculo adjacente, mas nao revela qual casa. Se restar apenas um candidato apos excluir casas visitadas e bloqueadas, ele e tratado como risco confirmado; os demais candidatos ficam como incertos.</li>
    <li>O bot prefere percursos sem casas incertas. Se nenhum percurso seguro descobrir casas novas, pode considerar uma casa incerta com penalidade alta.</li>
    <li>Ao receber <code>blueLight</code>, <code>redLight</code> ou <code>weakLight</code> na posicao atual, tenta pegar o item imediatamente. <code>greenLight</code> e registrado como veneno e nao e coletado.</li>
</ul><h3>Escolha do percurso</h3><p>Para cada trecho candidato, o bot usa uma pontuacao local:</p><pre>10 x casas novas seguras - 2 x revisitas - viradas + bonus de alternancia</pre><p>O bonus de alternancia vale 1 quando o padrao muda entre L e S. Casas incertas recebem uma penalidade adicional de 12 pontos. A escolha e gulosa: otimiza o proximo trecho, mas nao garante a cobertura global maxima do labirinto.</p><h3>Encontros com jogadores</h3><ul>
    <li><code>enemy#N</code> indica um inimigo a frente; o bot tenta um L evasivo, com duas casas na perpendicular e uma para longe do inimigo.</li>
    <li><code>steps</code> indica um inimigo proximo, sem informar a direcao. O bot gira para procurar o inimigo; se nao conseguir localiza-lo, tenta uma evasao lateral em relacao a sua propria orientacao.</li>
    <li>Como <code>steps</code> nao fornece a posicao exata, nao e possivel garantir que a evasao seja perpendicular a um inimigo cuja direcao nao foi detectada.</li>
</ul><h2>Execucao</h2><p>Na pasta do projeto, execute <code>run.bat</code> ou <code>python Program.py</code> com uma versao de Python compativel com o DevKit. O cliente conecta ao servidor <code>atari.icad.puc-rio.br</code> na porta <code>8888</code>. O nome <code>LigeirinhosBR</code> e configurado em <code>Bot.py</code>.</p>