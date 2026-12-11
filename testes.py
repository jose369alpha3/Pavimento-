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
# Versão 2 (equipes pulando trechos): 24.895967171010305. Versão 3 (equipes juntas na
# mesma frente): o valor muda por decisão de modelo; o teste 25 confere a regra nova.
confere("antes x depois: +1 equipe no gargalo (versão 3)", md.calcular(ref0, 10, LIB, MOB, DES)["T"],
        24.61728108301982, 1e-12)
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

# =============================================================================
# Versão 3: equipes juntas, máximo por frente, larguras por etapa e feriados
# =============================================================================
# 25. n equipes juntas = 1 equipe com n vezes o ritmo
et2 = [dict(e) for e in et0]; et2[1]["equipes"] = 2
et2b = [dict(e) for e in et0]; et2b[1]["ritmo"] = 2 * et0[1]["ritmo"]
confere("2 equipes juntas = 1 equipe com o dobro do ritmo",
        md.calcular(et2, 10, LIB, MOB, DES)["T"], md.calcular(et2b, 10, LIB, MOB, DES)["T"], 1e-12)

# 26. Ninguém pula trecho: cada etapa só começa um trecho depois de terminar o anterior
r3 = md.calcular([dict(e, equipes=3) for e in et0], 10, LIB, MOB, DES)
em_ordem = all(r3["S"][j, s] >= r3["F"][j, s - 1] - 1e-12
               for j in range(len(et0)) for s in range(1, len(r3["comp"])))
confere("equipes avançam trecho a trecho, sem pular", float(em_ordem), 1.0)

# 27. Com 1 equipe por etapa, a versão 3 dá o mesmo prazo da versão 2 (equipes iguais)
confere("1 equipe por etapa: prazo igual ao da versão 2", res0["T"], 33.953265030701175, 1e-12)

# 28. Máximo por frente: gargalo cheio -> sugestão para e diz "frente"
et_cheia = [dict(e, max_frente=2) for e in et0]
s2 = md.sugerir_equipes(et_cheia, 10, LIB, MOB, DES, 15.0)
confere("frente cheia: sugestão para no máximo",
        float(not s2["cabe"] and s2["motivo"] == "frente" and s2["limitada_por"] == "Aterro"), 1.0)
confere("frente cheia: aterro ficou com 2 equipes (1 + 1 extra)", s2["extras"].get("Aterro", 0), 1, 0)

# 29. Larguras: sem acostamento e sem largura de limpeza, ritmos iguais aos da versão 2
iguais = all(abs(md.ritmo_m_dia(e, PREMISSAS) - md.ritmo_m_dia(dict(e, largura="pista"), PREMISSAS)) < 1e-12
             for e in ETAPAS)
confere("sem acostamento: ritmos iguais aos da versão 2", float(iguais), 1.0)

# 30. Acostamento de 2,5 m: camadas na plataforma (12 m), CBUQ na pista (7 m)
pa = dict(PREMISSAS, acostamento=2.5)
reg = next(e for e in ETAPAS if e["chave"] == "subleito")
confere("regularização na plataforma de 12 m", md.ritmo_m_dia(reg, pa), 672.80 * 8 / 12, 1e-9)
confere("CBUQ continua na pista de 7 m", md.ritmo_m_dia(cbuq, pa), md.ritmo_m_dia(cbuq, PREMISSAS), 1e-12)
lim = next(e for e in ETAPAS if e["chave"] == "limpeza")
confere("limpeza 0 = igual à plataforma", md.ritmo_m_dia(lim, pa), 1532.91 * 8 / 12, 1e-9)
confere("limpeza com largura do projeto (20 m)", md.ritmo_m_dia(lim, dict(pa, largura_limpeza=20.0)),
        1532.91 * 8 / 20, 1e-9)

# 31. Páscoa (datas conhecidas) e feriados móveis
confere("Páscoa 2000 = 23/04", float(md.pascoa(2000) == dt.date(2000, 4, 23)), 1.0)
confere("Páscoa 2024 = 31/03", float(md.pascoa(2024) == dt.date(2024, 3, 31)), 1.0)
confere("Páscoa 2026 = 05/04", float(md.pascoa(2026) == dt.date(2026, 4, 5)), 1.0)
confere("Páscoa 2027 = 28/03", float(md.pascoa(2027) == dt.date(2027, 3, 28)), 1.0)
fc = md.feriados([2026, 2027], "Cuiabá", carnaval=True)
confere("Sexta-feira Santa 2026 = 03/04", float(dt.date(2026, 4, 3) in fc), 1.0)
confere("Corpus Christi 2026 = 04/06 (Cuiabá)", float(dt.date(2026, 6, 4) in fc), 1.0)
confere("Carnaval 2027 = 08 e 09/02", float({dt.date(2027, 2, 8), dt.date(2027, 2, 9)} <= fc), 1.0)
confere("Consciência Negra é nacional", float(dt.date(2027, 11, 20) in md.feriados([2027])), 1.0)

# 32. Calendário com feriados: 34 dias de trabalho a partir de 07/12/2026 (seg a sex)
#     sem feriados termina em 21/01/2027; Natal (sex 25/12) e Ano-Novo (sex 01/01) empurram
#     2 dias úteis: 25/01/2027 (conferido à mão no calendário)
c_sem = md.Calendario(dt.date(2026, 12, 7), 5)
c_fer = md.Calendario(dt.date(2026, 12, 7), 5, None, md.feriados([2026, 2027]))
confere("34 dias sem feriados -> 21/01/2027", float(c_sem.data(34.0) == dt.date(2027, 1, 21)), 1.0)
confere("34 dias com feriados -> 25/01/2027", float(c_fer.data(34.0) == dt.date(2027, 1, 25)), 1.0)

# 33. Feriado no fim de semana não muda nada (15/05/2027, aniversário de Várzea Grande, é sábado)
c_n = md.Calendario(dt.date(2027, 5, 3), 5, None, md.feriados([2027]))
c_vg = md.Calendario(dt.date(2027, 5, 3), 5, None, md.feriados([2027], "Várzea Grande"))
confere("feriado no sábado não muda a data", float(c_n.data(20.0) == c_vg.data(20.0)), 1.0)

# 34. Levantamento durante a mobilização (nada feito ainda) = mesma previsão do planejado
#     (correção da versão 3.1: antes o app ignorava o resto da mobilização e adiantava o término)
et_m = [dict(e, espera=0.0) for e in et0]
plano_m = md.calcular(et_m, 10, LIB, MOB, DES)
confere("levantamento na mobilização = planejado",
        md.reprogramar(et_m, 10, LIB, 2.0, [0.0] * len(et_m), DES, None, MOB)["T"], plano_m["T"], 1e-9)

# ============================ versão 3.3 ============================
from referencias import ETAPAS_RIGIDO

# 35. Aterro estimado pela seção: V = 1000 × f × (B·h + n·h²)
#     B = 7 m, h = 0,75 m, n = 1,5, f = 50% -> 1000 × 0,5 × (5,25 + 0,84375) = 3046,875 m³/km
confere("aterro pela seção (valores de referência)", md.aterro_por_km_secao(PREMISSAS), 3046.875, 1e-9)
confere("aterro com acostamento de 2,5 m (B = 12 m)",
        md.aterro_por_km_secao(dict(PREMISSAS, acostamento=2.5)), 1000 * 0.5 * (12 * 0.75 + 1.5 * 0.5625), 1e-9)

# 36. Aterro por trecho: 10 km, trechos de 250 m; km 0-3 com 9000 e km 3-5 com 0, resto 3000
#     média = (3×9000 + 2×0 + 5×3000)/10 = 4200 m³/km; a média dos fatores (pesada) é 1
fat, med = md.fatores_por_trecho(10, 250, [(0, 3, 9000), (3, 5, 0)], 3000)
confere("aterro médio com trechos", med, 4200.0, 1e-9)
confere("média dos fatores = 1", float(np.mean(fat)), 1.0, 1e-12)
confere("fator no km 1 = 9000/4200", float(fat[4]), 9000 / 4200, 1e-12)

# 37. Fator 1 em todos os trechos dá o mesmo resultado de antes (nada muda sem trechos)
et_f = [dict(e) for e in et0]
et_f[1] = dict(et_f[1], fator=np.ones(40))
confere("fator 1 = resultado da versão 3.2", md.calcular(et_f, 10, LIB, MOB, DES)["T"],
        md.calcular(et0, 10, LIB, MOB, DES)["T"], 1e-9)

# 38. Aterro concentrado no fim demora mais que espalhado: o mesmo volume total, mas as
#     etapas seguintes ficam esperando no fim (o fator muda a ordem em que o volume aparece)
fim_pesado = md.fatores_por_trecho(10, 250, [(5, 10, 6000), (0, 5, 0)], 3000)[0]
et_fp = [dict(e) for e in et0]
et_fp[1] = dict(et_fp[1], fator=fim_pesado)
confere("aterro concentrado no fim não termina antes", float(
    md.calcular(et_fp, 10, LIB, MOB, DES)["T"] >= md.calcular(et0, 10, LIB, MOB, DES)["T"] - 1e-9), 1.0)

# 39. Pavimento rígido: ritmos de referência (SICRO 4011533 e 4011537, pista de 7 m, placa de 22 cm,
#     juntas a cada 5 m): placas 124,50 × 8 / (7 × 0,22) = 646,75 m/dia; metros de junta por metro de
#     rodovia = 7/5 + (2 − 1) = 2,4; juntas 41,50 × 8 / 2,4 = 138,33 m/dia por equipe
pr = dict(PREMISSAS)
placas = next(e for e in ETAPAS_RIGIDO if e["chave"] == "placas")
juntas = next(e for e in ETAPAS_RIGIDO if e["chave"] == "juntas")
confere("placas: 646,75 m/dia", md.ritmo_m_dia(placas, pr), 124.50 * 8 / (7 * 0.22), 1e-9)
confere("metros de junta por metro de rodovia", md.metros_de_junta_por_m(pr), 2.4, 1e-12)
confere("juntas: 138,33 m/dia por equipe", md.ritmo_m_dia(juntas, pr), 41.50 * 8 / 2.4, 1e-9)
confere("5 equipes de serragem acompanham as placas",
        float(5 * md.ritmo_m_dia(juntas, pr) >= md.ritmo_m_dia(placas, pr)), 1.0)
confere("4 equipes não acompanham", float(4 * md.ritmo_m_dia(juntas, pr) < md.ritmo_m_dia(placas, pr)), 1.0)

# 40. Folga mínima (placas só começam com 1 dia de sub-base pronta à frente):
#     2 etapas, ritmo 500 m/dia cada, 10 km, trechos de 250 m, folga 500 m = 2 trechos.
#     Sem folga, a 2ª começa quando a 1ª termina o trecho 1 (0,5 dia);
#     com folga, quando termina o trecho 3 (1,5 dia). O término sobe 1 dia.
a2 = [etapa("A", 500), etapa("B", 500)]
b2 = [etapa("A", 500), dict(etapa("B", 500), folga_m=500.0)]
r_a, r_b = md.calcular(a2, 10, 250, 0, 0), md.calcular(b2, 10, 250, 0, 0)
confere("folga: início da 2ª etapa sem folga", float(r_a["S"][1, 0]), 0.5, 1e-9)
confere("folga: início da 2ª etapa com folga de 500 m", float(r_b["S"][1, 0]), 1.5, 1e-9)
confere("folga: término 1 dia depois", r_b["T"] - r_a["T"], 1.0, 1e-9)
confere("folga no último trecho não passa do fim da rodovia",
        float(r_b["S"][1, -1] >= r_b["F"][0, -1] - 1e-9), 1.0)

# 41. Cenário pessimista (90% do SICRO): sem limite de fornecimento, a parte das etapas cresce
#     como 1/0,9 (forma fechada T(α) = c + D/α, MODELAGEM.md); conferido contra o cálculo completo
#     c e D saem de duas avaliações: T(1) = c + D e T(0,5) = c + 2D
T1, Tm = md.calcular(et0, 10, LIB, MOB, DES)["T"], md.calcular(et0, 10, LIB, MOB, DES, alfa=0.5)["T"]
D_f, c_f = Tm - T1, 2 * T1 - Tm
pess = [dict(e, ritmo=e["ritmo"] * 0.9) for e in et0]
confere("pessimista 90% = c + D/0,9", md.calcular(pess, 10, LIB, MOB, DES)["T"], c_f + D_f / 0.9, 1e-9)

print("\nTODOS OS TESTES PASSARAM" if falhas == 0 else f"\n{falhas} TESTE(S) FALHARAM")
