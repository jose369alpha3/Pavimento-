"""
modelo.py - Cálculo do cronograma de pavimentação (sem interface).

Ideia central (produção em fluxo, "trem de pavimentação"):
a rodovia é dividida em trechos do tamanho da distância de liberação.
Cada etapa j começa no trecho s no mais tarde destes dois momentos:
  (a) a etapa anterior terminou esse trecho e passou a espera (cura);
  (b) a equipe da própria etapa ficou livre (terminou o trecho que ela
      fazia antes).
    S[j][s] = max( F[j-1][s] + espera[j-1] ,  F[j][s - n_j] )
    F[j][s] = S[j][s] + comprimento[s] / ritmo[j]
n_j = número de equipes da etapa j (a equipe k faz os trechos k, k+n, k+2n...).
Os tempos são contados em dias úteis (número real) a partir do início.
"""

import datetime as dt
import math

import numpy as np
import pandas as pd

from referencias import ETAPAS, PREMISSAS


# -----------------------------------------------------------------------------
# 1. Ritmo de cada equipe (metros de pista por dia)
# -----------------------------------------------------------------------------
def metros_por_unidade(etapa, p):
    """Quanto de serviço (m², m³ ou t) existe em 1 metro de pista."""
    medida = etapa["medida"]
    if medida == "area":
        return p["largura"]
    if medida == "volume":
        return p["largura"] * p[etapa["espessura"]]
    if medida == "massa":
        return p["largura"] * p[etapa["espessura"]] * p["densidade"]
    if medida == "aterro":
        return p["aterro_por_km"] / 1000.0
    if medida == "faixa":
        return p["faixa_m2_por_m"]
    raise ValueError(f"Medida desconhecida: {medida}")


def ritmo_m_dia(etapa, p):
    """ritmo (m/dia) = produção por hora x horas por dia / serviço por metro."""
    q = metros_por_unidade(etapa, p)
    if q <= 0:
        raise ValueError(f"{etapa['nome']}: largura/espessura/volume deve ser maior que zero.")
    return etapa["producao_h"] * p["horas_dia"] / q


# -----------------------------------------------------------------------------
# 2. Trechos e cronograma
# -----------------------------------------------------------------------------
def dividir_trechos(extensao_km, liberacao_m):
    total = extensao_km * 1000.0
    n = max(1, math.ceil(total / liberacao_m - 1e-9))
    comp = np.full(n, float(liberacao_m))
    comp[-1] = total - liberacao_m * (n - 1)
    inicio_km = np.concatenate([[0.0], np.cumsum(comp)[:-1]]) / 1000.0
    return comp, inicio_km, inicio_km + comp / 1000.0


def calcular(etapas, extensao_km, liberacao_m, mobilizacao=0.0, desmobilizacao=0.0, alfa=1.0):
    """etapas: lista de dicts com nome, ritmo (m/dia), equipes, espera (dias).

    alfa multiplica o ritmo de todas as equipes (usado pela bisseção).
    Retorna S, F (dias úteis), trechos e prazo total T (dias úteis)."""
    if not etapas:
        raise ValueError("Escolha pelo menos uma etapa.")
    comp, km0, km1 = dividir_trechos(extensao_km, liberacao_m)
    J, n_tr = len(etapas), len(comp)
    S = np.zeros((J, n_tr))
    F = np.zeros((J, n_tr))
    for j, e in enumerate(etapas):
        r = e["ritmo"] * alfa
        n = max(1, int(e["equipes"]))
        for s in range(n_tr):
            a = F[j - 1, s] + etapas[j - 1]["espera"] if j > 0 else mobilizacao
            b = F[j, s - n] if s >= n else mobilizacao
            S[j, s] = max(a, b)
            F[j, s] = S[j, s] + comp[s] / r
    T = float(F.max()) + desmobilizacao
    return {"S": S, "F": F, "T": T, "comp": comp, "km0": km0, "km1": km1, "etapas": etapas,
            "mobilizacao": mobilizacao, "desmobilizacao": desmobilizacao}


def gargalo(etapas):
    """Etapa com a menor capacidade (ritmo x equipes): ela dita o passo do trem."""
    cap = [e["ritmo"] * e["equipes"] for e in etapas]
    return int(np.argmin(cap))


def sugerir_equipes(etapas, extensao_km, liberacao_m, mob, desmob, prazo_du, max_extra=10):
    """Acrescenta 1 equipe por vez na etapa gargalo até caber no prazo."""
    atual = [dict(e) for e in etapas]
    extras = {}
    for _ in range(max_extra + 1):
        T = calcular(atual, extensao_km, liberacao_m, mob, desmob)["T"]
        if math.ceil(T - 1e-9) <= prazo_du:
            return {"cabe": True, "extras": extras, "T": T}
        g = gargalo(atual)
        atual[g]["equipes"] += 1
        extras[atual[g]["nome"]] = extras.get(atual[g]["nome"], 0) + 1
    T = calcular(atual, extensao_km, liberacao_m, mob, desmob)["T"]
    return {"cabe": math.ceil(T - 1e-9) <= prazo_du, "extras": extras, "T": T}


# -----------------------------------------------------------------------------
# 3. Calendário (dias úteis -> datas)
# -----------------------------------------------------------------------------
def e_dia_util(d, dias_semana):
    return d.weekday() < dias_semana      # 0 = segunda ... 5 = sábado


def lista_dias_uteis(inicio, dias_semana, n):
    """Os n primeiros dias úteis a partir de 'inicio' (inclusive)."""
    out, d = [], inicio
    while len(out) < n:
        if e_dia_util(d, dias_semana):
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def data_do_tempo(t, inicio, dias_semana, dias=None):
    """Data em que termina algo que acaba no instante t (dias úteis).
    O dia útil número n cobre o intervalo (n-1, n]."""
    n = max(1, math.ceil(t - 1e-9))
    dias = dias or lista_dias_uteis(inicio, dias_semana, n)
    return dias[n - 1]


def instante_para_datetime(t, dias):
    """Converte instante t (dias úteis) em data e hora, para gráficos."""
    k = int(math.floor(t + 1e-9))
    k = min(k, len(dias) - 1)
    frac = t - k
    base = dt.datetime.combine(dias[k], dt.time())
    return base + dt.timedelta(hours=24 * frac)


def dias_uteis_ate(inicio, fim, dias_semana):
    """Quantos dias úteis existem de 'inicio' até 'fim', incluindo os dois."""
    if fim < inicio:
        return 0
    total = 0
    d = inicio
    while d <= fim:
        total += e_dia_util(d, dias_semana)
        d += dt.timedelta(days=1)
    return total


# -----------------------------------------------------------------------------
# 4. Situação da obra numa data (consulta do encarregado)
# -----------------------------------------------------------------------------
def situacao(res, t):
    """km concluídos de cada etapa no instante t (dias úteis)."""
    S, F, comp = res["S"], res["F"], res["comp"]
    linhas = []
    total_km = comp.sum() / 1000
    for j, e in enumerate(res["etapas"]):
        frac = np.clip((t - S[j]) / np.maximum(F[j] - S[j], 1e-12), 0, 1)
        feito = float((frac * comp).sum() / 1000)
        andamento = [(res["km0"][s], res["km1"][s]) for s in range(len(comp)) if 0 < frac[s] < 1]
        if feito >= total_km - 1e-9:
            txt = "concluída"
        elif andamento:
            txt = f"no km {max(a for a, _ in andamento):.2f}".replace(".", ",")
        elif feito > 0:
            txt = "esperando"
        else:
            txt = "não começou"
        linhas.append({"Etapa": e["nome"], "km feitos": feito, "% feito": 100 * feito / total_km,
                       "Onde": txt})
    return pd.DataFrame(linhas)


def tabela_cronograma(res, inicio, dias_semana):
    """Uma linha por etapa e trecho, com datas, para Excel e Gantt."""
    T = res["T"]
    dias = lista_dias_uteis(inicio, dias_semana, max(1, math.ceil(T) + 2))
    linhas = []
    for j, e in enumerate(res["etapas"]):
        n = max(1, int(e["equipes"]))
        for s in range(len(res["comp"])):
            ini_t, fim_t = res["S"][j, s], res["F"][j, s]
            linhas.append({
                "Etapa": e["nome"], "Equipe": s % n + 1,
                "km início": round(res["km0"][s], 3), "km fim": round(res["km1"][s], 3),
                "Início (dia útil)": round(ini_t, 2), "Fim (dia útil)": round(fim_t, 2),
                "Data início": data_do_tempo(ini_t + 1e-9, inicio, dias_semana, dias),
                "Data fim": data_do_tempo(fim_t, inicio, dias_semana, dias),
                "_ini": instante_para_datetime(ini_t, dias),
                "_fim": instante_para_datetime(fim_t, dias),
            })
    return pd.DataFrame(linhas), dias


def curva_avanco(res, n_pontos=300):
    """km concluídos de cada etapa ao longo do tempo (para o gráfico)."""
    S, F, comp = res["S"], res["F"], res["comp"]
    t = np.linspace(0, res["T"], n_pontos)
    curvas = []
    for j in range(len(res["etapas"])):
        frac = np.clip((t[:, None] - S[j]) / np.maximum(F[j] - S[j], 1e-12), 0, 1)
        curvas.append((frac * comp).sum(axis=1) / 1000)
    return t, curvas


# -----------------------------------------------------------------------------
# 5. Acompanhamento: refazer a previsão a partir do levantamento de campo
# -----------------------------------------------------------------------------
def reprogramar(etapas, extensao_km, liberacao_m, t0, feitos_km, desmobilizacao=0.0, ritmos=None):
    """Nova previsão a partir do levantamento feito no instante t0 (dias úteis).

    feitos_km[j] = km já concluídos pela etapa j. O que falta é programado pela
    mesma regra do cronograma, começando em t0. ritmos[j] substitui o ritmo
    de uma equipe (por exemplo, o ritmo real medido)."""
    comp, km0, _ = dividir_trechos(extensao_km, liberacao_m)
    J, n_tr = len(etapas), len(comp)
    F = np.zeros((J, n_tr))
    pronto = np.zeros((J, n_tr), dtype=bool)
    for j, e in enumerate(etapas):
        r = ritmos[j] if ritmos is not None else e["ritmo"]
        n = max(1, int(e["equipes"]))
        for s in range(n_tr):
            feito_m = min(max(feitos_km[j] * 1000 - km0[s] * 1000, 0.0), comp[s])
            falta = comp[s] - feito_m
            if falta <= 1e-9:
                F[j, s], pronto[j, s] = t0, True
                continue
            if j == 0 or pronto[j - 1, s]:
                a = t0
            else:
                a = F[j - 1, s] + etapas[j - 1]["espera"]
            b = F[j, s - n] if s >= n else t0
            F[j, s] = max(a, b, t0) + falta / r
    return {"T": float(F.max()) + desmobilizacao, "F": F}
