"""
modelo.py - Cálculo do cronograma de pavimentação (sem interface).

Ideia central (produção em fluxo, "trem de pavimentação"):
a rodovia é dividida em trechos do tamanho da distância de liberação.
Cada etapa j começa no trecho s no mais tarde destes dois momentos:
  (a) a etapa anterior terminou esse trecho e passou a espera (cura);
  (b) a própria etapa terminou o trecho anterior (s - 1).
    S[j][s] = max( F[j-1][s] + espera[j-1] ,  F[j][s - 1] )
    F[j][s] = S[j][s] + comprimento[s] / (n_j x ritmo_equipe[j])
n_j = número de equipes da etapa j. Desde a versão 3, as n_j equipes trabalham
JUNTAS na mesma frente (lado a lado, no mesmo trecho), avançando trecho a
trecho na ordem da rodovia. Na versão 2 a equipe k fazia os trechos k, k+n,
k+2n... e "pulava" por cima das outras, o que não acontece em obra.

Limite de fornecimento (usina, frota, jazida): a etapa inteira não passa de
R_j metros por dia, então cada uma das n_j equipes rende min(r_j, R_j / n_j)
e a etapa rende min(n_j r_j, R_j).

Largura de cada etapa (versão 3): limpeza na largura de limpeza do projeto;
regularização, sub-base, base e imprimação na plataforma (pista + acostamentos,
DNIT 151/2010-ES: as camadas do acostamento são executadas junto com as da
pista); pintura de ligação e CBUQ só na pista.

Os tempos são contados em dias de trabalho efetivo (número real) a partir do
início. A classe Calendario converte esses tempos em datas, pulando os dias
sem trabalho (fim de semana e, se pedido, feriados) e descontando a fração
média de dias perdidos por chuva em cada mês.
"""

import bisect
import datetime as dt
import math

import numpy as np
import pandas as pd

from referencias import ETAPAS, PREMISSAS


# -----------------------------------------------------------------------------
# 1. Ritmo de cada equipe (metros de pista por dia)
# -----------------------------------------------------------------------------
def largura_da_etapa(etapa, p):
    """Largura (m) em que a etapa trabalha.

    "pista"      : só a pista (pintura de ligação e CBUQ);
    "plataforma" : pista + 2 acostamentos (regularização, sub-base, base, imprimação);
    "limpeza"    : largura de limpeza do projeto (0 = igual à plataforma)."""
    pista = p["largura"]
    plataforma = pista + 2 * p.get("acostamento", 0.0)
    tipo = etapa.get("largura", "pista")
    if tipo == "plataforma":
        return plataforma
    if tipo == "limpeza":
        lim = p.get("largura_limpeza", 0.0) or 0.0
        return lim if lim > 0 else plataforma
    return pista


def metros_de_junta_por_m(p):
    """Metros de junta serrada por metro de rodovia (pavimento rígido).

    Transversais: a largura da pista a cada espaçamento de juntas. Longitudinais:
    uma entre cada par de faixas de 3,5 m (pista de 7 m = 1 junta longitudinal)."""
    pista = p["largura"]
    faixas = max(1, round(pista / 3.5))
    return pista / p["esp_junta"] + (faixas - 1)


def aterro_por_km_secao(p):
    """Volume de aterro (m³ por km) estimado pela seção trapezoidal média.

    V = 1000 x f x (B h + n h²): B = plataforma (pista + 2 acostamentos), h = altura
    média do aterro, n = talude (horizontal por 1 vertical), f = fração da extensão
    em aterro. É estimativa; o certo é o volume do projeto de terraplenagem."""
    B = p["largura"] + 2 * p.get("acostamento", 0.0)
    h, n, f = p["altura_aterro"], p["talude_aterro"], p["frac_aterro"]
    return 1000.0 * f * (B * h + n * h * h)


def fatores_por_trecho(extensao_km, liberacao_m, trechos, padrao_m3_km):
    """Volume de aterro variando ao longo da rodovia.

    trechos = lista de (km inicial, km final, m³ por km) informados pelo usuário;
    onde não houver trecho informado vale padrao_m3_km. Retorna (fator de cada
    trecho de cálculo, volume médio em m³/km). O fator multiplica a duração do
    trecho; o volume médio entra no ritmo, então a média dos fatores é 1."""
    comp, km0, km1 = dividir_trechos(extensao_km, liberacao_m)
    q = np.full(len(comp), float(padrao_m3_km))
    for s, (a, b) in enumerate(zip(km0, km1)):
        meio = (a + b) / 2
        for ini, fim, m3 in trechos:
            if ini <= meio < fim:
                q[s] = float(m3)
    media = float((q * comp).sum() / comp.sum())
    if media <= 0:
        return np.ones(len(comp)), 0.0
    return q / media, media


def metros_por_unidade(etapa, p):
    """Quanto de serviço (m², m³ ou t) existe em 1 metro de rodovia."""
    medida = etapa["medida"]
    if medida == "area":
        return largura_da_etapa(etapa, p)
    if medida == "volume":
        return largura_da_etapa(etapa, p) * p[etapa["espessura"]]
    if medida == "massa":
        return largura_da_etapa(etapa, p) * p[etapa["espessura"]] * p["densidade"]
    if medida == "junta":
        return metros_de_junta_por_m(p)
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


def ritmo_equipe(e, alfa=1.0):
    """Ritmo de UMA equipe (m/dia), respeitando o limite de fornecimento da etapa.

    alfa multiplica as horas produtivas: vale para a equipe e para o fornecimento
    (a usina e os caminhões também trabalham as horas a mais)."""
    n = max(1, int(e["equipes"]))
    r = e["ritmo"]
    lim = e.get("limite")
    if lim is not None and lim > 0:
        r = min(r, lim / n)
    return r * alfa


def capacidade(e):
    """Ritmo da etapa inteira (m/dia) = min(n r, R)."""
    return ritmo_equipe(e) * max(1, int(e["equipes"]))


def limitada(e):
    """True se o fornecimento já trava a etapa (mais equipes não aumentam o ritmo)."""
    lim = e.get("limite")
    return lim is not None and lim > 0 and e["ritmo"] * max(1, int(e["equipes"])) >= lim - 1e-9


def calcular(etapas, extensao_km, liberacao_m, mobilizacao=0.0, desmobilizacao=0.0, alfa=1.0):
    """etapas: lista de dicts com nome, ritmo (m/dia), equipes, espera (dias) e,
    opcionalmente, limite (m/dia de fornecimento para a etapa inteira).

    alfa multiplica as horas produtivas (usado pela bisseção).
    Retorna S, F (dias de trabalho), trechos e prazo total T (dias de trabalho)."""
    if not etapas:
        raise ValueError("Escolha pelo menos uma etapa.")
    comp, km0, km1 = dividir_trechos(extensao_km, liberacao_m)
    J, n_tr = len(etapas), len(comp)
    S = np.zeros((J, n_tr))
    F = np.zeros((J, n_tr))
    for j, e in enumerate(etapas):
        v = ritmo_equipe(e, alfa) * max(1, int(e["equipes"]))   # n equipes juntas
        fator = e.get("fator")                                   # volume variável por trecho
        k = folga_em_trechos(e, liberacao_m)                     # folga mínima à frente
        for s in range(n_tr):
            a = F[j - 1, min(s + k, n_tr - 1)] + etapas[j - 1]["espera"] if j > 0 else mobilizacao
            b = F[j, s - 1] if s >= 1 else mobilizacao
            S[j, s] = max(a, b)
            F[j, s] = S[j, s] + comp[s] * (1.0 if fator is None else fator[s]) / v
    T = float(F.max()) + desmobilizacao
    return {"S": S, "F": F, "T": T, "comp": comp, "km0": km0, "km1": km1, "etapas": etapas,
            "mobilizacao": mobilizacao, "desmobilizacao": desmobilizacao}


def folga_em_trechos(e, liberacao_m):
    """Quantos trechos a etapa anterior precisa estar à frente (além do trecho atual).

    Ex.: as placas de concreto só começam com cerca de 1 dia de sub-base pronta,
    para a vibroacabadora não parar (DNIT 049/2013-ES: alimentação contínua)."""
    folga = e.get("folga_m") or 0.0
    return int(math.ceil(folga / liberacao_m - 1e-9)) if folga > 0 else 0


def gargalo(etapas):
    """Etapa com a menor capacidade min(n r, R): ela dita o passo do trem."""
    cap = [capacidade(e) for e in etapas]
    return int(np.argmin(cap))


def frente_cheia(e):
    """True se a etapa já tem o máximo de equipes que cabem juntas na mesma frente."""
    mx = e.get("max_frente")
    return mx is not None and int(e["equipes"]) >= int(mx)


def sugerir_equipes(etapas, extensao_km, liberacao_m, mob, desmob, prazo_t, max_extra=10):
    """Acrescenta 1 equipe por vez na etapa gargalo até caber no prazo.

    prazo_t = tempo de trabalho disponível até a data do prazo (número real).
    Para se o gargalo estiver travado pelo fornecimento ("fornecimento") ou se
    a frente já tiver o máximo de equipes ("frente"): aí mais equipes não
    adiantam e a resposta diz qual etapa e por quê."""
    atual = [dict(e) for e in etapas]
    extras = {}
    for _ in range(max_extra + 1):
        T = calcular(atual, extensao_km, liberacao_m, mob, desmob)["T"]
        if T <= prazo_t + 1e-9:
            return {"cabe": True, "extras": extras, "T": T, "limitada_por": None, "motivo": None}
        g = gargalo(atual)
        if limitada(atual[g]):
            return {"cabe": False, "extras": extras, "T": T, "limitada_por": atual[g]["nome"],
                    "motivo": "fornecimento"}
        if frente_cheia(atual[g]):
            return {"cabe": False, "extras": extras, "T": T, "limitada_por": atual[g]["nome"],
                    "motivo": "frente"}
        atual[g]["equipes"] += 1
        extras[atual[g]["nome"]] = extras.get(atual[g]["nome"], 0) + 1
    T = calcular(atual, extensao_km, liberacao_m, mob, desmob)["T"]
    return {"cabe": T <= prazo_t + 1e-9, "extras": extras, "T": T, "limitada_por": None,
            "motivo": None}


# -----------------------------------------------------------------------------
# 3. Calendário (dias úteis -> datas)
# -----------------------------------------------------------------------------
def e_dia_util(d, dias_semana, feriados=None):
    """0 = segunda ... 5 = sábado; feriados = conjunto de datas sem trabalho."""
    return d.weekday() < dias_semana and not (feriados and d in feriados)


def pascoa(ano):
    """Domingo de Páscoa (calendário gregoriano), algoritmo de Meeus/Jones/Butcher."""
    a, b, c = ano % 19, ano // 100, ano % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes = (h + l - 7 * m + 114) // 31
    dia = (h + l - 7 * m + 114) % 31 + 1
    return dt.date(ano, mes, dia)


def feriados(anos, municipio=None, carnaval=False):
    """Conjunto de datas de feriado nos anos dados.

    Nacionais (lei federal) + Sexta-feira Santa; municipais de Cuiabá ou de
    Várzea Grande, se pedido; Carnaval (segunda e terça, ponto facultativo), se pedido."""
    from referencias import FERIADOS_NACIONAIS, FERIADOS_MUNICIPAIS
    out = set()
    for ano in anos:
        p = pascoa(ano)
        out |= {dt.date(ano, m, d) for m, d, _ in FERIADOS_NACIONAIS}
        out.add(p - dt.timedelta(days=2))                       # Sexta-feira Santa
        for regra in FERIADOS_MUNICIPAIS.get(municipio, []):
            if regra[0] == "pascoa":
                out.add(p + dt.timedelta(days=regra[1]))        # ex.: Corpus Christi = +60
            else:
                out.add(dt.date(ano, regra[0], regra[1]))
        if carnaval:
            out |= {p - dt.timedelta(days=48), p - dt.timedelta(days=47)}
    return out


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


class Calendario:
    """Converte tempo de trabalho efetivo (dias, número real) em datas e vice-versa.

    Feriados (se informados) não são dias de trabalho, como o fim de semana.
    Cada dia de trabalho d vale w(d) = 1 - perda[mês de d] dias efetivos, em que
    perda é a fração média de dias perdidos por chuva naquele mês (None = 0).
    O dia de trabalho i cobre o intervalo (A[i-1], A[i]] do tempo efetivo, sendo
    A o acumulado de w. Sem chuva, w = 1 e tudo volta à contagem de dias úteis.
    """

    def __init__(self, inicio, dias_semana, perda=None, feriados=None):
        self.inicio, self.dias_semana = inicio, dias_semana
        self.feriados = set(feriados) if feriados else set()
        self.perda = None if perda is None else [min(max(float(x), 0.0), 0.95) for x in perda]
        self.dias, self.acum, self.pesos = [], [], []
        self._prox = inicio

    def peso(self, d):
        return 1.0 if self.perda is None else 1.0 - self.perda[d.month - 1]

    def _um_dia(self):
        d = self._prox
        while not e_dia_util(d, self.dias_semana, self.feriados):
            d += dt.timedelta(days=1)
        w = self.peso(d)
        self.dias.append(d)
        self.pesos.append(w)
        self.acum.append((self.acum[-1] if self.acum else 0.0) + w)
        self._prox = d + dt.timedelta(days=1)

    def _ate_tempo(self, t):
        while not self.acum or self.acum[-1] < t + 1e-9:
            self._um_dia()

    def _ate_data(self, d):
        while not self.dias or self.dias[-1] < d:
            self._um_dia()

    def data(self, t):
        """Data em que termina algo que acaba no instante t."""
        self._ate_tempo(t)
        return self.dias[bisect.bisect_left(self.acum, t - 1e-9)]

    def instante(self, t):
        """Data e hora (para gráficos) do instante t."""
        self._ate_tempo(t + 1)
        i = bisect.bisect_right(self.acum, t)
        antes = self.acum[i - 1] if i > 0 else 0.0
        frac = min(max((t - antes) / self.pesos[i], 0.0), 1.0)
        return dt.datetime.combine(self.dias[i], dt.time()) + dt.timedelta(hours=24 * frac)

    def tempo_ate(self, fim):
        """Tempo de trabalho efetivo do início até o fim do dia 'fim' (inclusive)."""
        if fim < self.inicio:
            return 0.0
        self._ate_data(fim)
        i = bisect.bisect_right(self.dias, fim)
        return self.acum[i - 1] if i > 0 else 0.0

    def dias_uteis(self, fim):
        """Quantos dias de trabalho do calendário (sem descontar chuva) até 'fim'."""
        if fim < self.inicio:
            return 0
        self._ate_data(fim)
        return bisect.bisect_right(self.dias, fim)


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


def tabela_cronograma(res, cal):
    """Uma linha por etapa e trecho, com datas, para Excel e Gantt."""
    linhas = []
    for j, e in enumerate(res["etapas"]):
        n = max(1, int(e["equipes"]))
        for s in range(len(res["comp"])):
            ini_t, fim_t = res["S"][j, s], res["F"][j, s]
            linhas.append({
                "Etapa": e["nome"], "Equipes juntas": n,
                "km início": round(res["km0"][s], 3), "km fim": round(res["km1"][s], 3),
                "Início (dia de trabalho)": round(ini_t, 2), "Fim (dia de trabalho)": round(fim_t, 2),
                "Data início": cal.data(ini_t + 1e-9),
                "Data fim": cal.data(fim_t),
            })
    return pd.DataFrame(linhas)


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
def reprogramar(etapas, extensao_km, liberacao_m, t0, feitos_km, desmobilizacao=0.0, ritmos=None,
                mobilizacao=0.0):
    """Nova previsão a partir do levantamento feito no instante t0 (dias úteis).

    feitos_km[j] = km já concluídos pela etapa j. O que falta é programado pela
    mesma regra do cronograma, começando em t0, mas nunca antes do fim da
    mobilização (levantamento feito durante a montagem do canteiro). ritmos[j]
    substitui o ritmo de uma equipe (por exemplo, o ritmo real medido); o limite
    de fornecimento continua valendo."""
    t_ini = max(t0, mobilizacao)
    comp, km0, _ = dividir_trechos(extensao_km, liberacao_m)
    J, n_tr = len(etapas), len(comp)
    F = np.zeros((J, n_tr))
    pronto = np.zeros((J, n_tr), dtype=bool)
    for j, e in enumerate(etapas):
        n = max(1, int(e["equipes"]))
        v = n * (ritmo_equipe(e) if ritmos is None else ritmo_equipe(dict(e, ritmo=ritmos[j])))
        fator = e.get("fator")
        k = folga_em_trechos(e, liberacao_m)
        for s in range(n_tr):
            feito_m = min(max(feitos_km[j] * 1000 - km0[s] * 1000, 0.0), comp[s])
            falta = comp[s] - feito_m
            if falta <= 1e-9:
                F[j, s], pronto[j, s] = t0, True
                continue
            s_lib = min(s + k, n_tr - 1)
            if j == 0 or pronto[j - 1, s_lib]:
                a = t_ini
            else:
                a = F[j - 1, s_lib] + etapas[j - 1]["espera"]
            b = F[j, s - 1] if s >= 1 else t_ini
            F[j, s] = max(a, b, t_ini) + falta * (1.0 if fator is None else fator[s]) / v
    return {"T": float(F.max()) + desmobilizacao, "F": F}
