:- use_module(library(assoc)).
:- use_module(library(heaps)).
:- dynamic retornando/0.
:- dynamic sensor/3, fato/3, total_ouro/1.

direcao(norte,0,1,leste,oeste).
direcao(leste,1,0,sul,norte).
direcao(sul,0,-1,oeste,leste).
direcao(oeste,-1,0,norte,sul).

frente(p(X,Y,D),p(A,B,D)) :-
    direcao(D,DX,DY,_,_),
    A is X+DX, B is Y+DY,
    map_size(W,H), between(1,W,A), between(1,H,B).
vizinho(X,Y,A,B) :- frente(p(X,Y,_),p(A,B,_)).

perigo(brisa).
perigo(passos).
perigo(palmas).

registra(F) :- (call(F) -> true ; assertz(F)).

observa :-
    posicao(X,Y,D), D \= morto,
    registra(visitado(X,Y)),
    observacoes(Sinais),
    retractall(sensor(X,Y,_)), assertz(sensor(X,Y,Sinais)),
    forall((vizinho(X,Y,A,B), perigo(S), \+ memberchk(S,Sinais)),
           registra(fato(A-B,S,nao))),
    atualiza_local(X,Y),
    deduz,
    atualiza_memoria.

% O simulador informa o efeito da entrada. Os demais perigos sao excluidos.
entrada(X,Y,Efeito) :-
    forall(perigo(S),
        ( (S == Efeito -> V = sim ; V = nao),
          registra(fato(X-Y,S,V)) )).

deducao(P,S,sim) :-
    sensor(X,Y,L), memberchk(S,L),
    findall(A-B,(vizinho(X,Y,A,B), \+ fato(A-B,S,nao)),[P]).
% Uma vizinhanca ortogonal pode conter no maximo um poco.
deducao(A-B,brisa,nao) :-
    fato(P-Q,brisa,sim), vizinho(P,Q,X,Y),
    vizinho(X,Y,A,B), A-B \= P-Q.
deducao(P,S,nao) :-
    fato(P,T,sim), perigo(S), S \= T.

deduz :-
    ( deducao(P,S,V), \+ fato(P,S,V), \+ fato(P,S,_)
    -> assertz(fato(P,S,V)), deduz
    ; true ).

segura(X-Y) :- forall(perigo(S),fato(X-Y,S,nao)).

atualiza_local(X,Y) :-
    sinais_locais(L),
    retractall(memory(X,Y,_)), assertz(memory(X,Y,L)),
    registra(certeza(X,Y)).

atualiza_memoria :-
    forall((sensor(X,Y,_), vizinho(X,Y,A,B), \+ visitado(A,B)),
      ( findall(S,(perigo(S), \+ fato(A-B,S,nao)),L),
        retractall(memory(A,B,_)), assertz(memory(A,B,L)),
        ((segura(A-B); fato(A-B,_,sim)) -> registra(certeza(A,B)); true)
      )).

explora(Acao) :-
    energia(E), E > 0, total_ouro(N), N < 3,
    posicao(X,Y,D), memory(X,Y,L),
    ( (memberchk(brilho,L); E =< 50, memberchk(reflexo,L))
    -> Acao = pegar
    ; ( rota(p(X,Y,D),seguro,Acao)
      ; rota(p(X,Y,D),risco,Acao) )
    ), !.

% Busca em largura por posicao e orientacao. Cada transicao custa uma acao.
rota(Inicio,Modo,Acao) :-
    empty_assoc(Vazio), put_assoc(Inicio,Vazio,true,Vistos),
    bfs([no(Inicio,nenhuma)],Vistos,Modo,Acao).

bfs(Fila,Vistos,Modo,Acao) :-
    Fila = [_|_],
    ( member(no(p(X,Y,_),A),Fila), A \= nenhuma, alvo(Modo,X-Y)
    -> Acao = A
    ; findall(no(Proximo,Primeira),
        ( member(no(Estado,Anterior),Fila),
          passo(Estado,Proximo,Atual,Modo),
          (Anterior == nenhuma -> Primeira = Atual ; Primeira = Anterior)
        ), Candidatos),
      novos(Candidatos,Vistos,Atualizados,ProximaFila),
      bfs(ProximaFila,Atualizados,Modo,Acao)
    ).

novos([],V,V,[]).
novos([no(P,A)|Cauda],V0,V,Fila) :-
    ( get_assoc(P,V0,_) -> novos(Cauda,V0,V,Fila)
    ; put_assoc(P,V0,true,V1), Fila = [no(P,A)|Resto],
      novos(Cauda,V1,V,Resto)
    ).

passo(p(X,Y,D),p(X,Y,E),virar_esquerda,_) :- direcao(D,_,_,_,E).
passo(p(X,Y,D),p(X,Y,E),virar_direita,_) :- direcao(D,_,_,E,_).
passo(Origem,p(X,Y,D),andar,Modo) :-
    frente(Origem,p(X,Y,D)),
    ( segura(X-Y)
    ; Modo == risco, alvo(risco,X-Y)
    ).

alvo(seguro,X-Y) :- segura(X-Y), \+ visitado(X,Y).
alvo(risco,X-Y) :-
    \+ visitado(X,Y), fato(X-Y,brisa,nao), \+ segura(X-Y),
    \+ fato(X-Y,palmas,sim),
    energia(E), (E > 80 ; fato(X-Y,passos,nao)).


executa_acao(Acao) :-
    energia(E), E > 0,
    ( \+ retornando, explora(Acao) -> true
    ; registra(retornando), retorna_origem(Acao)
    ), !.

% Cada estado inclui a orientacao porque cada giro custa uma acao.
retorna_origem(Acao) :-
    posicao(X,Y,D), X-Y \= 1-1,
    Inicio = p(X,Y,D),
    vazio_retorno(Inicio, Abertos, Custos),
    astar_retorno(Abertos,Custos,Acao).

vazio_retorno(Inicio,Fila,Custos) :-
    empty_heap(Vazia), manhattan(Inicio,H),
    add_to_heap(Vazia,H,no(Inicio,0,nenhuma),Fila),
    empty_assoc(SemCustos), put_assoc(Inicio,SemCustos,0,Custos).

manhattan(p(X,Y,_), H) :- H is abs(X-1)+abs(Y-1).

astar_retorno(Fila,Custos,Acao) :-
    get_from_heap(Fila,_,no(Estado,G,Primeira),Restante),
    get_assoc(Estado,Custos,Melhor),
    ( G > Melhor -> astar_retorno(Restante,Custos,Acao)
    ; Estado = p(1,1,_) -> Acao = Primeira
    ; findall(Proximo-A,passo(Estado,Proximo,A,seguro),Vizinhos),
      NovoG is G+1,
      adiciona_retorno(Vizinhos,NovoG,Primeira,Restante,Custos,NovaFila,NovosCustos),
      astar_retorno(NovaFila,NovosCustos,Acao)
    ).

adiciona_retorno([],_,_,Fila,Custos,Fila,Custos).
adiciona_retorno([P-A|Resto],G,Primeira,Fila0,Custos0,Fila,Custos) :-
    ( get_assoc(P,Custos0,Anterior), Anterior =< G
    -> Fila1 = Fila0, Custos1 = Custos0
    ; put_assoc(P,Custos0,G,Custos1),
      manhattan(P,H), F is G+H,
      ( Primeira == nenhuma -> Inicial = A ; Inicial = Primeira ),
      add_to_heap(Fila0,F,no(P,G,Inicial),Fila1)
    ),
    adiciona_retorno(Resto,G,Primeira,Fila1,Custos1,Fila,Custos).
