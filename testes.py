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

# =============================================================================
# Versão 2: limite de fornecimento, chuva e hora extra
# =============================================================================
et0 = [dict(e, ritmo=md.ritmo_m_dia(e, PREMISSAS), equipes=1, espera=float(e["espera"] or 0))
       for e in ETAPAS]
MOB, DES, LIB = PREMISSAS["mobilizacao"], PREMISSAS["desmobilizacao"], PREMISSAS["liberacao_m"]

# 15. Antes x depois: sem limite e sem chuva, os números da versão anterior não mudam
#     (valores copiados da versão 1, rodada antes das alterações)
res0 = md.calcular(et0, 10, LIB, MOB, DES)
confere("antes x depois: prazo padrão (dias)", res0["T"], 33.953265030701175, 1e-12)
ref0 = [dict(e) for e in et0]; ref0[md.gargalo(et0)]["equipes"] += 1
confere("antes x depois: +1 equipe no gargalo", md.calcular(ref0, 10, LIB, MOB, DES)["T"],
        24.895967171010305, 1e-12)
b0 = mt.bissecao(lambda a: md.calcular(et0, 10, LIB, MOB, DES, alfa=a)["T"] - 27, 1, 10, eps=1e-4)
confere("antes x depois: bisseção em [1, 10] (alfa)", b0["raiz"], 1.4090003967285156, 1e-12)
confere("antes x depois: bisseção em [1, 10] (iterações)", b0["iteracoes"], 17, 0)
sit0 = list(md.situacao(res0, 15)["km feitos"]); sit0[1] = 3.71
confere("antes x depois: reprogramação", md.reprogramar(et0, 10, LIB, 15, sit0, DES)["T"],
        35.53915949738242, 1e-12)

# 16. Calendário sem chuva = contagem de dias úteis da versão anterior
seg = dt.date(2026, 12, 7)
cal = md.Calendario(seg, 5)
iguais = all(cal.data(t) == md.data_do_tempo(t, seg, 5) for t in [0, 0.5, 1, 1.0001, 7.3, 33.95, 60])
iguais &= all(cal.tempo_ate(seg + dt.timedelta(days=k)) == md.dias_uteis_ate(seg, seg + dt.timedelta(days=k), 5)
              for k in range(0, 90, 7))
confere("calendário sem chuva = versão anterior", float(iguais), 1.0)

# 17. Chuva: perdendo 50% dos dias em todos os meses, 10 dias efetivos viram 20 dias úteis
cal50 = md.Calendario(dt.date(2027, 3, 1), 5, [0.5] * 12)
confere("chuva 50%: 10 dias efetivos = 20 dias úteis", cal50.dias_uteis(cal50.data(10.0)), 20, 0)

# 18. Sábados: mesmo tempo de trabalho, termina antes no calendário
c5, c6 = md.Calendario(seg, 5), md.Calendario(seg, 6)
confere("sábados: mesma quantidade de dias de trabalho", c6.dias_uteis(c6.data(34.0)), 34, 0)
confere("sábados: termina antes", float(c6.data(34.0) < c5.data(34.0)), 1.0)

# 19. Limite de fornecimento acima de n r não muda nada
et_lim = [dict(e, limite=10 * e["ritmo"]) for e in et0]
confere("limite folgado não muda o prazo", md.calcular(et_lim, 10, LIB, MOB, DES)["T"], res0["T"], 1e-12)

# 20. Limite = ritmo de 1 equipe: 2 equipes rendem o mesmo que 1 (etapa isolada, nº par de trechos)
t1 = md.calcular([etapa("A", 250, 1)], 2.0, 250)["T"]
t2 = md.calcular([dict(etapa("A", 250, 2), limite=250.0)], 2.0, 250)["T"]
confere("limite = ritmo de 1 equipe: 2 equipes não ganham", t2, t1, 1e-12)
confere("capacidade da etapa = min(n r, R)", md.capacidade(dict(etapa("A", 250, 3), limite=400.0)), 400.0, 1e-12)

# 21. Gargalo travado pelo fornecimento: a sugestão de equipes para e diz qual etapa limitar
et_trava = [dict(e) for e in et0]
et_trava[1]["limite"] = et_trava[1]["ritmo"]          # aterro: fornecimento = 1 equipe
s = md.sugerir_equipes(et_trava, 10, LIB, MOB, DES, 20.0)
confere("fornecimento travado: equipes não resolvem", float(not s["cabe"] and s["limitada_por"] == "Aterro"), 1.0)

# 22. Bisseção robusta: f com trecho plano em zero (raízes em [2, 3]) -> menor raiz
plana = lambda x: 2 - x if x < 2 else (0.0 if x <= 3 else 3 - x)
bp = mt.bissecao(plana, 1.0, 4.0, eps=1e-8)
confere("bisseção com trecho plano: menor raiz", bp["b_final"], 2.0, 1e-7)
confere("bisseção com trecho plano: f(b) <= 0", float(plana(bp["b_final"]) <= 0), 1.0)

# 23. T(alfa) sem saltos, mesmo com limite de fornecimento (alfa em passos de 0,001)
et_c = [dict(e) for e in et0]; et_c[7]["limite"] = 1.05 * et_c[7]["ritmo"]; et_c[7]["equipes"] = 2
alfas = [1 + 0.001 * k for k in range(2001)]
Tc = [md.calcular(et_c, 10, LIB, MOB, DES, alfa=a)["T"] for a in alfas]
salto = max(abs(x - y) for x, y in zip(Tc, Tc[1:]))
confere("T(alfa) contínua: maior variação em passo 0,001 < 0,05 dia", float(salto < 0.05), 1.0)

# 24. Hora extra: em [1, 24/H] a bisseção acha o menor alfa e o número de iterações previsto
bh = mt.bissecao(lambda a: md.calcular(et0, 10, LIB, MOB, DES, alfa=a)["T"] - 27, 1, 3, eps=1e-4)
confere("hora extra: iterações = teto(log2(2/1e-4))", bh["iteracoes"], math.ceil(math.log2(2 / 1e-4)), 0)
confere("hora extra: b_final cumpre o prazo",
        float(md.calcular(et0, 10, LIB, MOB, DES, alfa=bh["b_final"])["T"] <= 27), 1.0)

print("\nTODOS OS TESTES PASSARAM" if falhas == 0 else f"\n{falhas} TESTE(S) FALHARAM")
