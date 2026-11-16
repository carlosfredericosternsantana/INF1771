
import csv
from pathlib import Path
import sys

from pyswip import Prolog

ROOT = Path(__file__).resolve().parent
MAPAS = ("mapa_facil.pl", "mapa_medio.pl", "mapa_dificil.pl")
LIMITE_ACOES = 2000


def consulta(prolog, objetivo):
    return next(iter(list(prolog.query(objetivo, maxresult=1))), None)


def simula(prolog, mapa, semente):
    arquivo = (ROOT / mapa).as_posix().replace("'", "''")
    consulta(prolog, f"set_random(seed({semente})), carrega_mapa('{arquivo}')")
    acoes = 0
    while acoes < LIMITE_ACOES:
        escolha = consulta(prolog, "executa_acao(A)")
        if escolha is None:
            break
        if consulta(prolog, f"passo_jogo({escolha['A']})") is None:
            raise RuntimeError(f"Ação inválida em {mapa}: {escolha['A']}")
        acoes += 1
    estado = consulta(prolog, "pontuacao(P), total_ouro(O), energia(E)")
    return mapa, semente, estado["P"], estado["O"], estado["E"] > 0, acoes, estado["E"]


def main():
    prolog = Prolog()
    prolog.consult(str(ROOT / "main.pl"))
    saida = csv.writer(sys.stdout, lineterminator="\n")
    saida.writerow(("mapa", "semente", "pontuacao", "ouro", "sobreviveu", "acoes", "energia"))
    for mapa in MAPAS:
        for semente in range(1, 6):
            saida.writerow(simula(prolog, mapa, semente))


if __name__ == "__main__":
    main()
