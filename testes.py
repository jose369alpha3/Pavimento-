"""
testes.py - Testes com resultado conhecido de antemão.
Rodar:  python testes.py   (todos devem mostrar OK)
"""

import datetime as dt
import math

import metodos as mt
import modelo as md
from referencias import ETAPAS, PREMISSAS

falhas = 0


def confere(nome, obtido, esperado, tol=1e-6):
    global falhas
    ok = abs(obtido - esperado) <= tol
    falhas += not ok
    print(f"{'OK   ' if ok else 'FALHA'} {nome}: obtido {obtido:.6g}, esperado {esperado:.6g}")


def etapa(nome, ritmo, equipes=1, espera=0.0):
    return {"nome": nome, "ritmo": ritmo, "equipes": equipes, "espera": espera}


# 1. Uma etapa, um trecho: T = mob + L/r + desmob
r = md.calcular([etapa("A", 500)], 1.0, 1000, mobilizacao=5, desmobilizacao=3)
confere("1 etapa, 1 km a 500 m/dia", r["T"], 5 + 2 + 3)

# 2. Duas etapas sem sobreposição (trecho = extensão): soma das durações + espera
r = md.calcular([etapa("A", 500, espera=2), etapa("B", 250)], 1.0, 1000)
confere("2 etapas em sequência", r["T"], 2 + 2 + 4)

# 3. Trem com ritmos iguais: T = (n_trechos + n_etapas - 1) x duração de um trecho
r = md.calcular([etapa("A", 250), etapa("B", 250), etapa("C", 250)], 1.0, 250)
confere("trem 3 etapas x 4 trechos", r["T"], (4 + 3 - 1) * 1.0)

# 4. Duas equipes numa etapa isolada dividem o prazo por 2 (nº par de trechos)
r1 = md.calcular([etapa("A", 250, 1)], 2.0, 250)["T"]
r2 = md.calcular([etapa("A", 250, 2)], 2.0, 250)["T"]
confere("2 equipes = metade do prazo", r2, r1 / 2)

# 5. Fluxo nunca é pior que sequencial
et = [etapa("A", 400), etapa("B", 200), etapa("C", 600, espera=1)]
t_fluxo = md.calcular(et, 5.0, 250)["T"]
t_seq = md.calcular(et, 5.0, 5000)["T"]
confere("fluxo <= sequencial (diferença >= 0)", min(0.0, t_seq - t_fluxo), 0.0)

# 6. Ritmo a partir do SICRO: CBUQ 99,6 t/h, 8 h, 7 m x 0,05 m x 2,4 t/m³
cbuq = next(e for e in ETAPAS if e["chave"] == "cbuq")
confere("ritmo CBUQ (m/dia)", md.ritmo_m_dia(cbuq, PREMISSAS), 99.6 * 8 / (7 * 0.05 * 2.4))

# 7. Bisseção em x² - 2 (raiz = raiz de 2)
b = mt.bissecao(lambda x: x * x - 2, 1, 2, eps=1e-10)
confere("bisseção raiz de 2", b["raiz"], math.sqrt(2), 1e-9)
confere("bisseção nº de iterações", b["iteracoes"], math.ceil(math.log2(1 / 1e-10)), 0)

# 8. Bisseção no prazo: cadeia de 1 trecho tem fórmula fechada
#    T(a) = T_fixo + T_var / a  ->  a* = T_var / (T_meta - T_fixo)
et = [etapa("A", 500, espera=2), etapa("B", 250)]
T_fixo, T_var, T_meta = 5 + 2 + 3, 2 + 4, 12.0
g = lambda a: md.calcular(et, 1.0, 1000, 5, 3, alfa=a)["T"] - T_meta
b = mt.bissecao(g, 0.2, 5.0, eps=1e-8)
confere("bisseção x fórmula fechada", b["raiz"], T_var / (T_meta - T_fixo), 1e-7)
fp = mt.falsa_posicao(g, 0.2, 5.0, eps=1e-8, max_iter=5000)
confere("falsa posição x fórmula fechada", fp["raiz"], T_var / (T_meta - T_fixo), 1e-6)
print(f"      (bisseção: {b['iteracoes']} iterações; falsa posição: {fp['iteracoes']} - "
      f"T(alfa) é convexa e um extremo fica parado)")

# 9. Intervalo sem troca de sinal é recusado
confere("sem troca de sinal detectado",
        float(mt.bissecao(lambda x: x * x + 1, -1, 1)["status"] == "sem_troca_de_sinal"), 1.0)

# 10. Calendário: 10 dias úteis, seg a sex, começando numa segunda -> sexta da semana seguinte
seg = dt.date(2027, 3, 1)  # segunda-feira
fim = md.data_do_tempo(10.0, seg, 5)
confere("calendário: termina na sexta seguinte", (fim - seg).days, 11, 0)
confere("dias úteis entre as datas", md.dias_uteis_ate(seg, fim, 5), 10, 0)

# 11. T(alfa) não cresce quando alfa cresce (necessário para a bisseção)
et = [dict(e, ritmo=md.ritmo_m_dia(e, PREMISSAS), equipes=1) for e in ETAPAS]
Ts = [md.calcular(et, 10, 250, 5, 3, alfa=a)["T"] for a in [0.3 + 0.1 * i for i in range(40)]]
confere("T(alfa) monotônica decrescente", float(all(x >= y - 1e-12 for x, y in zip(Ts, Ts[1:]))), 1.0)

# 12. Quadrados mínimos: reta exata e comparação com numpy.polyfit
q = mt.minimos_quadrados_reta([0, 1, 2, 3], [1, 3, 5, 7])
confere("quadrados mínimos: reta exata (b = 2)", q["b"], 2.0, 1e-12)
import numpy as np
rng = np.random.default_rng(1)
xs = list(np.linspace(0, 30, 12)); ys = [0.45 * v - 1 + rng.normal(0, 0.2) for v in xs]
q = mt.minimos_quadrados_reta(xs, ys)
pf = np.polyfit(xs, ys, 1)
confere("quadrados mínimos x numpy.polyfit (inclinação)", q["b"], pf[0], 1e-10)
confere("quadrados mínimos x numpy.polyfit (intercepto)", q["a"], pf[1], 1e-10)

# 13. Levantamento igual ao planejado -> mesma data de término (sem esperas)
et = [dict(e, ritmo=md.ritmo_m_dia(e, PREMISSAS), equipes=1, espera=0.0) for e in ETAPAS]
plano = md.calcular(et, 10, 250, 5, 3)
for t0 in [12.0, 20.5, 27.0]:
    feitos = list(md.situacao(plano, t0)["km feitos"])
    novo = md.reprogramar(et, 10, 250, t0, feitos, 3)["T"]
    confere(f"levantamento = planejado em t={t0}", novo, plano["T"], 1e-6)

# 14. Etapa gargalo atrasada -> previsão piora
feitos = list(md.situacao(plano, 20.0)["km feitos"])
feitos[1] -= 1.0
confere("atraso de 1 km no aterro aumenta o prazo", float(md.reprogramar(et, 10, 250, 20.0, feitos, 3)["T"] > plano["T"]), 1.0)

print("\nTODOS OS TESTES PASSARAM" if falhas == 0 else f"\n{falhas} TESTE(S) FALHARAM")
