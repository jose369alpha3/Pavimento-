"""
app.py - Cronograma de Pavimentação (página única).

Projeto de Cálculo Numérico - UFMT. Cálculos em modelo.py e metodos.py;
este arquivo só monta a tela.
Rodar no computador:  streamlit run app.py
"""

import datetime as dt
import io
from urllib.parse import urlencode
import math

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import importlib
import os
import threading

import metodos as mt
import modelo as md
import referencias


# O Streamlit Cloud atualiza os arquivos do GitHub sem reiniciar o Python: os módulos já
# importados continuam na memória na versão antiga (causa do ImportError de URL_APP e de
# ETAPAS_RIGIDO). Se algum arquivo mudou no disco, os três são recarregados, nesta ordem
# (modelo importa de referencias). Na primeira execução recarrega uma vez, sem custo visível.
@st.cache_resource
def _trava_recarga():
    return threading.Lock()


with _trava_recarga():
    _mods = (referencias, md, mt)
    if any(getattr(m, "_mtime_carregado", None) != os.path.getmtime(m.__file__) for m in _mods):
        for _m in _mods:
            importlib.reload(_m)
            _m._mtime_carregado = os.path.getmtime(_m.__file__)
from referencias import (CHUVA_DIAS_MES, DESCRICOES, DIAS_NO_MES, ETAPAS, ETAPAS_RIGIDO, FONTE_CHUVA,
                         FONTE_SICRO, HORA_EXTRA_MAX_DIA, MESES, MUNICIPIOS, PREMISSAS, TIPOS)

st.set_page_config(page_title="Cronograma de Pavimentação", page_icon="🛣️", layout="centered")

CORES = ["#868e96", "#a0522d", "#e67700", "#c2a000", "#2b8a3e", "#1864ab", "#5f3dc4",
         "#212529", "#d6336c"]


def br(x, nd=1):
    """Número com vírgula decimal."""
    return f"{x:,.{nd}f}".replace(",", "§").replace(".", ",").replace("§", ".")


def du(n):
    """'1 dia útil' / 'N dias úteis'."""
    return f"{n} dia útil" if abs(n) == 1 else f"{n} dias úteis"


def dmy(d):
    return d.strftime("%d/%m/%Y")


def proxima_segunda(d):
    return d + dt.timedelta(days=(7 - d.weekday()) % 7)


SEM_BARRA = {"displayModeBar": False}


def estilo(fig, altura=420):
    fig.update_layout(height=altura, margin=dict(l=8, r=8, t=24, b=8),
                      legend=dict(orientation="h", yanchor="top", y=-0.18, x=0))
    return fig


def lista_do_link(nome, n):
    """Lê do link da obra uma lista de n números separados por vírgula (vazio = sem valor)."""
    txt = st.query_params.get(nome)
    if not txt:
        return None
    partes = txt.split(",")
    if len(partes) != n:
        return None
    out = []
    for x in partes:
        x = x.strip()
        try:
            out.append(np.nan if x == "" else float(x))
        except ValueError:
            return None
    return out


def num_link(v):
    """Número no formato do link: 12.5, 7, 0.15."""
    return f"{float(v):g}"


def trechos_do_link():
    """Lê do link os trechos de aterro: "0-3:5000;3-10:2000" (km inicial-km final:m³ por km)."""
    txt = st.query_params.get("trechos_aterro")
    out = []
    if not txt:
        return out
    try:
        for parte in txt.split(";"):
            kms, m3 = parte.split(":")
            a, b = kms.split("-")
            out.append((float(a), float(b), float(m3)))
    except ValueError:
        return []
    return out


# =============================================================================
st.title("🛣️ Cronograma de Pavimentação")
st.write("Escolha o tipo de pavimento e preencha os passos **1** e **2**. O cronograma aparece logo "
         "abaixo.")
tipo = st.segmented_control("Tipo de pavimento", TIPOS, default=TIPOS[0], required=True,
                            key="tipo", bind="query-params")
rigido = tipo == TIPOS[1]
ETAPAS_ATIVAS = ETAPAS_RIGIDO if rigido else ETAPAS
if rigido:
    st.caption("Pavimento rígido de concreto simples, executado com fôrmas deslizantes (DNIT 049/2013-ES). "
               "Espessura da placa, juntas e cura são valores de referência: troque pelos do projeto em "
               "⚙️ Ajustes do engenheiro.")
link_prod = lista_do_link("prod", len(ETAPAS_ATIVAS))
link_forn = lista_do_link("forn", len(ETAPAS_ATIVAS))
link_espera = lista_do_link("espera", len(ETAPAS_ATIVAS))
link_chuvas = lista_do_link("chuvas", 12)
link_trechos = trechos_do_link()

# ------------------------------------------------------------------ PASSO 1
st.header("1. Dados da obra")
nome_obra = st.text_input("Nome da obra", "Rodovia exemplo", key="obra", bind="query-params")
c1, c2 = st.columns(2)
extensao = c1.number_input("Extensão da rodovia (km)", min_value=0.25, max_value=300.0,
                           value=10.0, step=0.5, key="km", bind="query-params")
inicio = c2.date_input("Data de início", value=proxima_segunda(dt.date.today()),
                       format="DD/MM/YYYY", key="inicio", bind="query-params")
dias_txt = st.radio("Dias de trabalho", ["Segunda a sexta", "Segunda a sábado"], horizontal=True,
                    key="dias", bind="query-params")
dias_semana = 5 if dias_txt == "Segunda a sexta" else 6
usar_chuva = st.checkbox("Descontar os dias de chuva (média de Cuiabá)", value=True,
                         key="chuva", bind="query-params",
                         help="Usa o número médio de dias de chuva de cada mês (INMET). "
                              "Obra começando na época das chuvas demora mais.")
usar_feriados = st.checkbox("Descontar feriados", value=True, key="feriados", bind="query-params",
                            help="Feriados nacionais e Sexta-feira Santa, mais os do município escolhido. "
                                 "Feriado que cai em dia de trabalho vira dia parado.")
municipio, parar_carnaval = MUNICIPIOS[-1], False
if usar_feriados:
    f1, f2 = st.columns(2)
    municipio = f1.selectbox("Município da obra", MUNICIPIOS, key="municipio", bind="query-params")
    parar_carnaval = f2.checkbox("Parar no Carnaval", value=True, key="carnaval", bind="query-params",
                                 help="Segunda e terça de Carnaval são ponto facultativo, não feriado.")
tem_prazo = st.checkbox("Tenho um prazo para terminar", key="tem_prazo", bind="query-params")
prazo = None
if tem_prazo:
    prazo = st.date_input("Terminar até", value=inicio + dt.timedelta(days=90), format="DD/MM/YYYY",
                          key="prazo", bind="query-params")

# ------------------------------------------------------------------ PASSO 2
st.header("2. Equipes de cada etapa")
st.caption("Desmarque o que a obra não tem. Use − e + para o número de equipes: as equipes de uma "
           "etapa trabalham juntas, na mesma frente.")
usar_et, n_eq = [], []
for e in ETAPAS_ATIVAS:
    with st.container(horizontal=True, vertical_alignment="center", gap="small"):
        u = st.checkbox(e["nome"], value=True, key=f"usar_{e['chave']}", width="stretch",
                        bind="query-params")
        n = st.number_input(f"Equipes de {e['nome']}", min_value=1, max_value=int(e["max_frente"]),
                            value=int(e.get("equipes_padrao", 1)), step=1, key=f"eq_{e['chave']}",
                            label_visibility="collapsed",
                            disabled=not u, width=130, bind="query-params")
    usar_et.append(bool(u))
    n_eq.append(int(n))
st.caption(("O + para no máximo de equipes que cabem juntas na mesma frente: 1 vibroacabadora de "
            "concreto, até 8 equipes de serragem, 2 na sinalização e 3 nas demais. "
            if rigido else
            "O + para no máximo de equipes que cabem juntas no mesmo trecho: 2 no CBUQ, nos ligantes "
            "e na sinalização (uma por faixa); 3 nas demais. ") + "É critério de campo do app, não norma.")
with st.expander("📋 O que cada etapa faz"):
    for e in ETAPAS_ATIVAS:
        faz, nao, norma = DESCRICOES[e["chave"]]
        if rigido and e["chave"] == "subbase":
            nao = (nao + " No rígido, o projeto pode pedir sub-base tratada com cimento ou concreto "
                   "compactado com rolo (DNIT 056/2013-ES); aqui fica a granular, como referência.")
        st.markdown(f"**{e['nome']}** — {faz}" + (f" {nao}" if nao else "") +
                    f"  \n*Norma:* {norma}. *SICRO:* {e['codigo']}.")

with st.expander("⚙️ Ajustes do engenheiro (opcional)"):
    st.caption("Já vem com valores típicos. Mude só se tiver os dados do projeto.")
    p = dict(PREMISSAS)
    st.markdown("**Seção da rodovia**")
    s1, s2, s3 = st.columns(3)
    p["largura"] = s1.number_input("Pista (m)", 3.0, 30.0, PREMISSAS["largura"], 0.5,
                                   key="pista", bind="query-params", help="Pista de rolamento: 2 faixas de 3,5 m = 7 m.")
    p["acostamento"] = s2.number_input("Acostamento de cada lado (m)", 0.0, 5.0, PREMISSAS["acostamento"],
                                       0.5, key="acost", bind="query-params", help="Do projeto (ex.: rodovia classe II em relevo plano: "
                                                 "2,50 m). Entra na regularização, sub-base, base e "
                                                 "imprimação, que são feitas junto com a pista "
                                                 "(DNIT 151/2010-ES).")
    p["largura_limpeza"] = s3.number_input("Largura de limpeza (m)", 0.0, 200.0, PREMISSAS["largura_limpeza"],
                                           1.0, key="larg_limpeza", bind="query-params", help="Do projeto: plataforma mais taludes. "
                                                     "0 = igual à plataforma (pista + acostamentos).")
    st.markdown("**Aterro** (estimado pela seção média; o certo é o volume do projeto de terraplenagem)")
    t1, t2, t3 = st.columns(3)
    p["altura_aterro"] = t1.number_input("Altura média (m)", 0.0, 30.0, PREMISSAS["altura_aterro"], 0.05,
                                         key="h_aterro", bind="query-params",
                                         help="Altura média dos aterros, do perfil longitudinal do projeto.")
    pct = t2.number_input("Extensão em aterro (%)", 0.0, 100.0, 100 * PREMISSAS["frac_aterro"], 5.0,
                          key="pct_aterro", bind="query-params",
                          help="Parte da rodovia em aterro; o resto é corte ou terreno natural.")
    p["frac_aterro"] = pct / 100
    p["talude_aterro"] = t3.number_input("Talude (H por 1 V)", 0.5, 4.0, PREMISSAS["talude_aterro"], 0.25,
                                         key="talude", bind="query-params",
                                         help="1,5 = 1,5 m na horizontal para cada 1 m de altura.")
    aterro_secao = md.aterro_por_km_secao(p)
    st.caption(f"Volume estimado: **{br(aterro_secao, 0)} m³ por km** = 1000 × {br(100 * p['frac_aterro'], 0)}% × "
               f"(plataforma × altura + talude × altura²). Onde for diferente, informe por trecho:")
    trechos_df = st.data_editor(
        pd.DataFrame({"Do km": [t[0] for t in link_trechos], "Até o km": [t[1] for t in link_trechos],
                      "m³ por km": [t[2] for t in link_trechos]}, dtype="float64"),
        num_rows="dynamic", hide_index=True, key="trechos_aterro",
        column_config={"Do km": st.column_config.NumberColumn(min_value=0.0, format="%.2f"),
                       "Até o km": st.column_config.NumberColumn(min_value=0.0, format="%.2f"),
                       "m³ por km": st.column_config.NumberColumn(min_value=0.0, format="%.0f")})
    trechos_aterro = [(float(r["Do km"]), float(r["Até o km"]), float(r["m³ por km"]))
                      for _, r in trechos_df.dropna().iterrows() if r["Até o km"] > r["Do km"]]
    st.markdown("**Espessuras do projeto de pavimento** (vêm do projeto: MeDiNa, no flexível; "
                "Manual de Pavimentos Rígidos do DNIT, no rígido)")
    e1, e2, e3 = st.columns(3)
    p["h_subbase"] = e1.number_input("Sub-base (m)", 0.05, 1.0, PREMISSAS["h_subbase"], 0.01, key="h_sub", bind="query-params")
    if rigido:
        p["h_placa"] = e2.number_input("Placa de concreto (m)", 0.10, 0.50, PREMISSAS["h_placa"], 0.01,
                                       key="h_placa", bind="query-params",
                                       help="Valor de referência; a espessura vem do projeto.")
        p["esp_junta"] = e3.number_input("Juntas transversais a cada (m)", 2.0, 10.0, PREMISSAS["esp_junta"],
                                         0.5, key="esp_junta", bind="query-params",
                                         help="Valor de referência; o espaçamento vem do projeto.")
    else:
        p["h_base"] = e2.number_input("Base (m)", 0.05, 1.0, PREMISSAS["h_base"], 0.01, key="h_base", bind="query-params")
        p["h_revest"] = e3.number_input("Revestimento (m)", 0.02, 0.30, PREMISSAS["h_revest"], 0.01, key="h_rev", bind="query-params",
                                        help="Revestimento em duas camadas: digite a espessura total. "
                                             "A usina e a equipe são as mesmas.")
    st.markdown("**Operação**")
    a1, a2 = st.columns(2)
    p["horas_dia"] = a2.number_input("Horas produtivas por dia", 1.0, 24.0, PREMISSAS["horas_dia"], 0.5, key="horas", bind="query-params",
                                     help="O SICRO supõe trabalho contínuo. Diminua para descontar "
                                          "esperas de material, ensaios e chuva.")
    p["liberacao_m"] = a1.number_input("Equipe seguinte entra após (m)", 50.0, 5000.0,
                                       PREMISSAS["liberacao_m"], 50.0, key="lib", bind="query-params",
                                       help="Distância que uma equipe libera antes da próxima começar.")
    rendimento = a2.number_input("Cenário pessimista: rendimento (%)", 50.0, 100.0,
                                 PREMISSAS["rendimento_pessimista"], 5.0, key="rend", bind="query-params",
                                 help="Quanto as equipes rendem da produção do SICRO no cenário pessimista.")
    p["densidade"] = a1.number_input("Densidade do CBUQ (t/m³)", 1.5, 3.0, PREMISSAS["densidade"], 0.05, key="dens", bind="query-params")
    p["mobilizacao"] = a2.number_input("Mobilização (dias úteis)", 0.0, 120.0, PREMISSAS["mobilizacao"], 1.0, key="mob", bind="query-params")
    p["desmobilizacao"] = a1.number_input("Desmobilização (dias úteis)", 0.0, 120.0,
                                          PREMISSAS["desmobilizacao"], 1.0, key="desmob", bind="query-params")
    st.markdown("**Produção de referência (SICRO/DNIT) e espera depois de cada etapa**")
    base_ref = pd.DataFrame({
        "Etapa": [e["nome"] for e in ETAPAS_ATIVAS],
        "Código SICRO": [e["codigo"] for e in ETAPAS_ATIVAS],
        "Produção por hora": link_prod or [e["producao_h"] for e in ETAPAS_ATIVAS],
        "Unidade": [e["unidade"] for e in ETAPAS_ATIVAS],
        "Fornecimento máx. por hora": link_forn or [np.nan] * len(ETAPAS_ATIVAS),
        "Espera depois (dias)": link_espera or [e["espera"] for e in ETAPAS_ATIVAS]})
    tab_ref = st.data_editor(
        base_ref, hide_index=True, key=f"ref_{'rigido' if rigido else 'flexivel'}",
        disabled=["Etapa", "Código SICRO", "Unidade"],
        column_config={
            "Produção por hora": st.column_config.NumberColumn(min_value=0.01, format="%.2f"),
            "Fornecimento máx. por hora": st.column_config.NumberColumn(
                min_value=0.0, format="%.2f",
                help="Quanto a usina, a frota de caminhões ou a jazida consegue entregar por hora, "
                     "na mesma unidade da produção (ex.: CBUQ em t/h = capacidade da usina). "
                     "Vazio = sem limite."),
            "Espera depois (dias)": st.column_config.NumberColumn(min_value=0.0, step=0.5),
        })
    st.caption(f"Fonte: {FONTE_SICRO}. "
               + ("A espera de 7 dias depois das juntas é a cura antes da sinalização (premissa). "
                  "Placas: o fornecimento é a usina de concreto, em m³/h (a norma pede pelo menos 90). "
                  if rigido else
                  "A espera de 2 dias após a imprimação é premissa (cura do ligante); confirme no projeto. ")
               + "Fornecimento máximo: com 2 ou mais equipes, a etapa não passa desse valor (as equipes "
               "dividem o material).")
    st.markdown("**Dias de chuva por mês** (dia com chuva = dia de trabalho perdido)")
    tab_chuva = st.data_editor(
        pd.DataFrame({"Mês": MESES, "Dias com chuva": link_chuvas or CHUVA_DIAS_MES}).set_index("Mês").T,
        key="tab_chuva", column_config={m: st.column_config.NumberColumn(m, min_value=0.0, max_value=28.0,
                                                                      step=0.5, format="%.1f")
                                    for m in MESES})
    st.caption(f"Fonte: {FONTE_CHUVA}. Troque pelos dados do local da obra, se tiver.")

# ------------------------------------------------------------------ CÁLCULO
# volume de aterro: estimado pela seção, corrigido nos trechos informados
fator_aterro, p["aterro_por_km"] = md.fatores_por_trecho(extensao, p["liberacao_m"], trechos_aterro,
                                                         aterro_secao)
if p["aterro_por_km"] <= 0:          # sem aterro na obra: a etapa deve ser desmarcada
    p["aterro_por_km"] = aterro_secao if aterro_secao > 0 else 1.0
    fator_aterro = None
    if any(u and e["chave"] == "aterro" for u, e in zip(usar_et, ETAPAS_ATIVAS)):
        st.warning("O volume de aterro deu zero. Se a obra não tem aterro, desmarque a etapa **Aterro** "
                   "no passo 2.")
elif not trechos_aterro:
    fator_aterro = None
etapas = []
for i, e in enumerate(ETAPAS_ATIVAS):
    if not usar_et[i]:
        continue
    prod = tab_ref.loc[i, "Produção por hora"]
    forn = tab_ref.loc[i, "Fornecimento máx. por hora"]
    e2 = dict(e, producao_h=e["producao_h"] if pd.isna(prod) or prod <= 0 else float(prod))
    etapas.append({"nome": e["nome"], "chave": e["chave"], "codigo": e["codigo"], "unidade": e["unidade"],
                   "max_frente": e["max_frente"], "largura_m": md.largura_da_etapa(e, p),
                   "producao_h": e2["producao_h"],
                   "fornecimento_h": None if pd.isna(forn) or forn <= 0 else float(forn),
                   "limite": None if pd.isna(forn) or forn <= 0
                   else float(forn) * p["horas_dia"] / md.metros_por_unidade(e2, p),
                   "servico_por_m": md.metros_por_unidade(e2, p),
                   "ritmo": md.ritmo_m_dia(e2, p),
                   "equipes": min(max(1, n_eq[i]), int(e["max_frente"])),
                   "espera": 0.0 if pd.isna(tab_ref.loc[i, "Espera depois (dias)"]) else float(tab_ref.loc[i, "Espera depois (dias)"]),
                   "fator": fator_aterro if e["chave"] == "aterro" else None,
                   "folga_dia": bool(e.get("folga_dia")),
                   "cor": CORES[i % len(CORES)]})
for e in etapas:            # placas: 1 dia de sub-base pronta à frente (alimentação contínua)
    if e["folga_dia"]:
        e["folga_m"] = md.capacidade(e)
if not etapas:
    st.warning("Marque pelo menos uma etapa no passo 2.")
    st.stop()

mob, desmob, lib = p["mobilizacao"], p["desmobilizacao"], p["liberacao_m"]
chuva_dias = [0.0 if pd.isna(v) else float(v) for v in tab_chuva.iloc[0].tolist()]
perda = [c / d for c, d in zip(chuva_dias, DIAS_NO_MES)] if usar_chuva else None
fer = (md.feriados(range(inicio.year, inicio.year + 6), municipio, parar_carnaval)
       if usar_feriados else set())
cal = md.Calendario(inicio, dias_semana, perda, fer)
res = md.calcular(etapas, extensao, lib, mob, desmob)
T = res["T"]
fim = cal.data(T)
du_total = cal.dias_uteis(fim)
tab = md.tabela_cronograma(res, cal)
g = md.gargalo(etapas)
eg = etapas[g]
reforco = [dict(e) for e in etapas]
reforco[g]["equipes"] += 1
T_ref = md.calcular(reforco, extensao, lib, mob, desmob)["T"]
fim_ref = cal.data(T_ref)
prazo_t = cal.tempo_ate(prazo) if prazo is not None else None
prazo_du = cal.dias_uteis(prazo) if prazo is not None else None

# ------------------------------------------------------------------ RESULTADO
st.header("3. Resultado")
r1, r2 = st.columns(2)
r1.metric("A obra termina em", dmy(fim))
r2.metric("Duração", f"{du_total} dias úteis", f"cerca de {br(du_total / dias_semana, 0)} semanas",
          delta_color="off", delta_arrow="off")
if perda is not None:
    cal_seco = md.Calendario(inicio, dias_semana, None, fer)
    fim_seco = cal_seco.data(T)
    a_mais = du_total - cal_seco.dias_uteis(fim_seco)
    if a_mais > 0:
        st.caption(f"🌧️ Já inclui a chuva média de cada mês: sem chuva, terminaria em {dmy(fim_seco)} "
                   f"({du(a_mais)} a menos).")
pess = [dict(e, ritmo=e["ritmo"] * rendimento / 100) for e in etapas]
T_pess = md.calcular(pess, extensao, lib, mob, desmob)["T"]
fim_pess = cal.data(T_pess)
if rendimento < 100:
    a_mais_pess = cal.dias_uteis(fim_pess) - du_total
    st.caption(f"📉 Se as equipes renderem {br(rendimento, 0)}% da produção do SICRO: termina em "
               f"{dmy(fim_pess)} ({du(a_mais_pess)} a mais)." if a_mais_pess > 0 else
               f"📉 Se as equipes renderem {br(rendimento, 0)}% da produção do SICRO, o término não muda: "
               "quem limita a obra é o fornecimento, não as equipes.")
if md.limitada(eg):
    txt_g = (f"Ela já está no **limite de fornecimento** ({br(eg['limite'], 0)} m por dia): mais "
             "equipes nela não adiantam. Para acelerar, aumente o fornecimento (usina, caminhões, jazida).")
elif md.frente_cheia(eg):
    txt_g = (f"Ela já tem o **máximo de {eg['max_frente']} equipes** que cabem juntas na mesma frente. "
             "Para acelerar: abra outra frente de obra (outro trecho, com todas as etapas), use hora "
             "extra ou trabalhe aos sábados.")
else:
    ganho = du_total - cal.dias_uteis(fim_ref)
    txt_g = (f"Com **mais 1 equipe** nela, trabalhando junto na mesma frente, a obra terminaria em "
             f"**{dmy(fim_ref)}** ({du(ganho)} a menos), **se houver equipamento, material e "
             "transporte** para essa equipe." if ganho > 0 else
             "Mais 1 equipe nela não muda a data de término: a etapa seguinte passa a segurar a obra.")
st.info(f"**Etapa que segura a obra: {eg['nome']}** — a mais lenta, com "
        f"{br(md.capacidade(eg), 0)} m por dia. " + txt_g)
if rigido:
    ep = next((e for e in etapas if e["chave"] == "placas"), None)
    ej = next((e for e in etapas if e["chave"] == "juntas"), None)
    if ep and ej and md.capacidade(ej) < md.capacidade(ep) - 1e-9:
        precisa = math.ceil(md.capacidade(ep) / md.ritmo_equipe(dict(ej, equipes=1)) - 1e-9)
        st.error(f"⚠️ **Juntas atrasadas:** a serragem faz {br(md.capacidade(ej), 0)} m por dia e as placas "
                 f"{br(md.capacidade(ep), 0)}. O corte transversal tem de ser feito com o concreto entre 6 e "
                 "12 horas de idade (DNIT 049/2013-ES), senão a placa trinca. Use pelo menos "
                 f"**{precisa} equipes de serragem**, em turno defasado.")
    if ep:
        if ep["fornecimento_h"] is not None and ep["fornecimento_h"] < 90:
            st.warning(f"Usina de concreto com {br(ep['fornecimento_h'], 0)} m³/h: a DNIT 049/2013-ES pede "
                       "pelo menos 90 m³/h efetivos para as fôrmas deslizantes.")
        if md.capacidade(ep) / p["horas_dia"] < 0.7 * 60:
            st.warning(f"As placas andam {br(md.capacidade(ep) / p['horas_dia'] / 60, 2)} m por minuto, abaixo "
                       "do mínimo de 0,7 m/min da DNIT 049/2013-ES: a vibroacabadora não consegue andar sem "
                       "parar. Aumente o fornecimento de concreto.")
        st.caption(f"As placas só começam com {br(ep['folga_m'], 0)} m de sub-base pronta à frente (1 dia "
                   "de concretagem), para a vibroacabadora não parar.")
plataforma = p["largura"] + 2 * p["acostamento"]
st.caption(f"Calculado com: pista de {br(p['largura'], 1)} m e plataforma de {br(plataforma, 1)} m; "
           f"aterro médio de {br(p['aterro_por_km'], 0)} m³ por km; "
           + (f"sub-base {br(100 * p['h_subbase'], 0)} cm, placa {br(100 * p['h_placa'], 0)} cm e juntas a "
              f"cada {br(p['esp_junta'], 1)} m; " if rigido else
              f"sub-base {br(100 * p['h_subbase'], 0)} cm, base {br(100 * p['h_base'], 0)} cm e "
              f"revestimento {br(100 * p['h_revest'], 0)} cm; ")
           + (("feriados nacionais" if municipio == MUNICIPIOS[-1] else f"feriados nacionais e de {municipio}")
              + (", com Carnaval" if parar_carnaval else "") if usar_feriados else "sem feriados")
           + ". Mude em ⚙️ Ajustes do engenheiro.")

if prazo is not None:
    if T <= prazo_t + 1e-9:
        st.success(f"✅ **Cabe no prazo** de {dmy(prazo)}: sobram {du(prazo_du - du_total)}.")
    else:
        st.error(f"❌ **Não cabe no prazo** de {dmy(prazo)}: faltam {du(du_total - prazo_du)}.")
        sug = md.sugerir_equipes(etapas, extensao, lib, mob, desmob, prazo_t)
        if sug["cabe"] and sug["extras"]:
            txt = ", ".join(f"+{n} em {k}" for k, n in sug["extras"].items())
            st.markdown(f"**Opção 1 — mais equipes:** {txt}. Termina em "
                        f"{dmy(cal.data(sug['T']))}. Cada equipe nova precisa de equipamento, "
                        "material e transporte próprios.")
        elif sug["limitada_por"] and sug["motivo"] == "frente":
            antes = (" Mesmo com " + ", ".join(f"+{n} em {k}" for k, n in sug["extras"].items()) + ","
                     if sug["extras"] else "")
            st.markdown(f"**Opção 1 — mais equipes:** não resolve.{antes} {sug['limitada_por']} já tem o "
                        "máximo de equipes que cabem na mesma frente: seria preciso abrir outra frente "
                        "de obra (outro trecho, com todas as etapas).")
        elif sug["limitada_por"]:
            antes = (" Mesmo com " + ", ".join(f"+{n} em {k}" for k, n in sug["extras"].items()) + ","
                     if sug["extras"] else "")
            st.markdown(f"**Opção 1 — mais equipes:** não resolve.{antes} {sug['limitada_por']} "
                        "está no limite de fornecimento: é preciso aumentar o fornecimento dessa etapa.")
        else:
            st.markdown("**Opção 1 — mais equipes:** só acrescentar equipes não resolve.")
        H = p["horas_dia"]
        f_prazo = lambda a: md.calcular(etapas, extensao, lib, mob, desmob, alfa=a)["T"] - prazo_t
        b = mt.bissecao(f_prazo, 1.0, 24.0 / H, eps=1e-4)
        if b["status"] == "ok":
            h_extra = math.ceil((b["b_final"] - 1) * H * 10 - 1e-9) / 10
            if h_extra <= HORA_EXTRA_MAX_DIA + 1e-9:
                st.markdown(f"**Opção 2 — hora extra:** **{br(h_extra, 1)} h extras por dia** em todas "
                            f"as etapas (equipes e fornecimento). O limite da CLT é de "
                            f"{br(HORA_EXTRA_MAX_DIA, 0)} h por dia, e a hora extra custa no mínimo 50% "
                            "a mais.")
            else:
                st.markdown(f"**Opção 2 — hora extra:** precisaria de {br(h_extra, 1)} h extras por "
                            f"dia, acima do limite de {br(HORA_EXTRA_MAX_DIA, 0)} h por dia da CLT. "
                            "Só hora extra não resolve.")
        else:
            st.markdown("**Opção 2 — hora extra:** não resolve nem com 24 h de trabalho por dia.")
        if dias_semana == 5:
            cal_sab = md.Calendario(inicio, 6, perda, fer)
            fim_sab = cal_sab.data(T)
            cabe_sab = T <= cal_sab.tempo_ate(prazo) + 1e-9
            st.markdown(f"**Opção 3 — trabalhar aos sábados:** termina em {dmy(fim_sab)} "
                        f"({'cabe' if cabe_sab else 'ainda não cabe'} no prazo). Com jornada de 8 h, "
                        "o sábado leva a semana a 48 h: 4 h acima das 44 h da CLT, pagas como extra.")

# ------------------------------------------------------------------ SITUAÇÃO
st.header("4. Onde cada equipe deve estar")
hoje = dt.date.today()
padrao = hoje if inicio <= hoje <= fim else inicio + (fim - inicio) / 2
dia = st.date_input("Ver a situação no dia", value=padrao, format="DD/MM/YYYY")
t_dia = cal.tempo_ate(dia)
if t_dia <= mob and mob > 0:
    st.caption("Nesse dia a obra ainda está na mobilização (montagem do canteiro).")
sit = md.situacao(res, t_dia)
st.dataframe(
    sit[["Etapa", "% feito", "Onde"]], hide_index=True,
    column_config={"% feito": st.column_config.ProgressColumn("Feito", min_value=0, max_value=100,
                                                              format="%.0f%%", width="small"),
                   "Onde": st.column_config.TextColumn("Onde", width="small")})
st.caption(f"Situação planejada ao fim do dia {dmy(dia)} ({cal.dias_uteis(dia)} dias úteis desde o início).")

# ------------------------------------------------------------------ TEMPO x KM
xmax = math.ceil(max(T, prazo_t) if prazo is not None else T)
passo = max(5, int(round(xmax / 6 / 5)) * 5)
ticks = list(range(0, xmax + 1, passo))
rotulos = [cal.data(t + 1e-9).strftime("%d/%m") for t in ticks]

st.header("5. Avanço das equipes")
st.caption("Cada linha mostra quantos km a etapa já terminou. Linha mais deitada = etapa mais "
           "lenta. A linha grossa é a etapa que segura a obra.")
t_grid, curvas = md.curva_avanco(res)
fig = go.Figure()
for j, e in enumerate(etapas):
    fig.add_trace(go.Scatter(x=t_grid, y=curvas[j], mode="lines", name=e["nome"],
                             line=dict(color=e["cor"], width=4 if j == g else 2),
                             hovertemplate=e["nome"] + ": %{y:.2f} km<extra></extra>"))
fig.add_vline(x=t_dia, line_dash="dot", line_color="#495057")
fig.add_annotation(x=t_dia, y=extensao * 1.04, text=f"dia {dia.strftime('%d/%m')}", showarrow=False,
                   xanchor="left", xshift=4)
if prazo is not None:
    fig.add_vline(x=prazo_t, line_dash="dash", line_color="#c92a2a")
    fig.add_annotation(x=prazo_t, y=0, text="prazo", showarrow=False, yshift=-10,
                       font=dict(color="#c92a2a"))
fig.update_yaxes(title="km concluídos", range=[0, extensao * 1.05])
fig.update_xaxes(tickvals=ticks, ticktext=rotulos, range=[0, xmax])
st.plotly_chart(estilo(fig, 460), config=SEM_BARRA)

# ------------------------------------------------------------------ GANTT
st.header("6. Cronograma por etapa")
ini_j = [float(res["S"][j].min()) for j in range(len(etapas))]
fim_j = [float(res["F"][j].max()) for j in range(len(etapas))]
figg = go.Figure()
for j, e in enumerate(etapas):
    d0 = cal.data(ini_j[j] + 1e-9)
    d1 = cal.data(fim_j[j])
    figg.add_trace(go.Bar(y=[e["nome"]], x=[fim_j[j] - ini_j[j]], base=[ini_j[j]], orientation="h",
                          marker_color=e["cor"], text=[f"{d0.strftime('%d/%m')} a {d1.strftime('%d/%m')}"],
                          textposition="inside", insidetextanchor="middle",
                          hovertemplate=f"{e['nome']}: {dmy(d0)} a {dmy(d1)}<extra></extra>"))
figg.update_yaxes(categoryorder="array", categoryarray=[e["nome"] for e in etapas][::-1])
figg.update_xaxes(tickvals=ticks, ticktext=rotulos, range=[0, xmax])
figg.update_layout(showlegend=False, barmode="overlay")
st.plotly_chart(estilo(figg, 70 + 40 * len(etapas)), config=SEM_BARRA)
st.caption("Cada barra vai do primeiro dia ao último dia da etapa. As etapas se sobrepõem porque "
           "cada equipe começa assim que a anterior libera o primeiro trecho.")

# ------------------------------------------------------------------ ACOMPANHAMENTO
st.header("7. Acompanhamento da obra")
st.caption("Use depois que a obra começar. Informe quantos km cada etapa já concluiu no "
           "levantamento de campo: o app compara com o planejado e refaz a previsão de término.")
lev_ativo, feitos, dia_lev, t_lev = False, None, None, None
if st.checkbox("Informar um levantamento de campo"):
    lev_ativo = True
    padrao_lev = hoje if inicio < hoje <= fim else inicio + (fim - inicio) / 2
    dia_lev = st.date_input("Data do levantamento", value=padrao_lev, format="DD/MM/YYYY")
    t_lev = cal.tempo_ate(dia_lev)
    plan_lev = md.situacao(res, t_lev)
    st.caption("A tabela vem preenchida com o planejado para esse dia. Troque pelo que foi medido.")
    lev = st.data_editor(
        pd.DataFrame({"Etapa": plan_lev["Etapa"], "km feitos": plan_lev["km feitos"].round(2)}),
        hide_index=True, disabled=["Etapa"], key=f"lev_{tipo}_{dia_lev}",
        column_config={"km feitos": st.column_config.NumberColumn(
            "km feitos (campo)", min_value=0.0, max_value=float(extensao), step=0.05, format="%.2f")})
    feitos = [0.0 if pd.isna(v) else min(float(v), extensao) for v in lev["km feitos"]]

    linhas_cmp = []
    for j, e in enumerate(etapas):
        planejado = float(plan_lev.loc[j, "km feitos"])
        dif = feitos[j] - planejado
        sit_txt = ("em dia" if abs(dif) < 0.05 else
                   f"adiantada {br(dif, 2)} km" if dif > 0 else f"atrasada {br(-dif, 2)} km")
        linhas_cmp.append({"Etapa": e["nome"], "Planejado (km)": br(planejado, 2),
                           "Campo (km)": br(feitos[j], 2), "Situação": sit_txt})
    st.dataframe(pd.DataFrame(linhas_cmp), hide_index=True)
    for j in range(1, len(etapas)):
        if feitos[j] > feitos[j - 1] + 1e-6:
            st.warning(f"{etapas[j]['nome']} está à frente de {etapas[j - 1]['nome']}. "
                       "Confira o levantamento.")

    st.markdown("**Ritmo real de uma etapa (opcional).** Com 2 ou mais levantamentos da mesma "
                "etapa, o app traça a reta que melhor passa pelos pontos e usa a inclinação dela "
                "como ritmo real.")
    nomes = [e["nome"] for e in etapas]
    sel = st.selectbox("Etapa", nomes, index=g)
    js = nomes.index(sel)
    vazio = pd.DataFrame({"Data": pd.Series(dtype="datetime64[ns]"),
                          "km feitos": pd.Series(dtype="float64")})
    hist = st.data_editor(
        vazio, num_rows="dynamic", hide_index=True, key=f"hist_{sel}",
        column_config={"Data": st.column_config.DateColumn("Data", format="DD/MM/YYYY"),
                       "km feitos": st.column_config.NumberColumn(
                           "km feitos", min_value=0.0, max_value=float(extensao), step=0.05,
                           format="%.2f")})
    st.caption("Toque na linha vazia da tabela para acrescentar um levantamento (data e km feitos).")
    h = hist.dropna()
    ritmo_real = None
    if len(h) >= 2:
        tt = [cal.tempo_ate(pd.Timestamp(d).date()) for d in h["Data"]]
        kk = [float(v) for v in h["km feitos"]]
        if len(set(tt)) < 2:
            st.warning("Use pelo menos duas datas diferentes.")
        else:
            q = mt.minimos_quadrados_reta(tt, kk)
            if q["b"] <= 0:
                st.warning("Os pontos não mostram avanço. Confira as datas e os km.")
            else:
                ritmo_real = q["b"] * 1000
                plan_r = etapas[js]["ritmo"] * etapas[js]["equipes"]
                m1, m2 = st.columns(2)
                m1.metric("Ritmo real", f"{br(ritmo_real, 0)} m/dia",
                          f"planejado: {br(plan_r, 0)} m/dia", delta_color="off", delta_arrow="off")
                m2.metric("Qualidade do ajuste (R²)", br(q["r2"], 3))
                tq = np.linspace(min(tt) - 1, max(tt) + 1, 50)
                t_pl, curvas_pl = md.curva_avanco(res)
                fq = go.Figure()
                fq.add_trace(go.Scatter(x=t_pl, y=curvas_pl[js], mode="lines", name="planejado",
                                        line=dict(color="#adb5bd", dash="dash")))
                fq.add_trace(go.Scatter(x=tt, y=kk, mode="markers", name="levantamentos",
                                        marker=dict(size=10, color=etapas[js]["cor"])))
                fq.add_trace(go.Scatter(x=tq, y=q["a"] + q["b"] * tq, mode="lines", name="reta ajustada",
                                        line=dict(color=etapas[js]["cor"])))
                fq.update_xaxes(tickvals=ticks, ticktext=rotulos, range=[0, xmax])
                fq.update_yaxes(title="km concluídos", range=[0, extensao * 1.05])
                st.plotly_chart(estilo(fq, 340), config=SEM_BARRA)
    usar_real = ritmo_real is not None and st.checkbox("Usar o ritmo real dessa etapa na nova previsão",
                                                       value=True)
    ritmos = [e["ritmo"] for e in etapas]
    if usar_real:
        ritmos[js] = ritmo_real / etapas[js]["equipes"]
    novo = md.reprogramar(etapas, extensao, lib, t_lev, feitos, desmob, ritmos, mob)
    fim_novo = cal.data(novo["T"])
    du_novo = cal.dias_uteis(fim_novo)
    dif_du = du_novo - du_total
    if dif_du:
        st.metric("Nova previsão de término", dmy(fim_novo),
                  f"{dif_du:+d} dias úteis em relação ao planejado", delta_color="inverse")
    else:
        st.metric("Nova previsão de término", dmy(fim_novo), "igual ao planejado",
                  delta_color="off", delta_arrow="off")
    if prazo is not None:
        if novo["T"] <= prazo_t + 1e-9:
            st.success(f"Com essa previsão, a obra cabe no prazo de {dmy(prazo)}.")
        else:
            st.error(f"Com essa previsão, a obra passa do prazo de {dmy(prazo)} em "
                     f"{du_novo - prazo_du} dias úteis.")

# ------------------------------------------------------------------ EXCEL
st.header("8. Baixar e salvar")
resumo_obra = pd.DataFrame({
    "Item": ["Obra", "Tipo de pavimento", "Extensão (km)", "Início", "Término previsto",
             "Duração (dias úteis)", f"Término com rendimento de {br(rendimento, 0)}%",
             "Dias de trabalho", "Etapa que segura a obra", "Equipe seguinte entra após (m)",
             "Horas produtivas por dia", "Pista (m)", "Acostamento de cada lado (m)",
             "Largura de limpeza (m)", "Aterro médio (m³ por km)",
             ("Espessuras sub-base / placa (m); juntas a cada (m)" if rigido
              else "Espessuras sub-base / base / revestimento (m)"),
             "Desconto de chuva", "Feriados", "Fonte das produções", "Fonte da chuva"],
    "Valor": [nome_obra, tipo, extensao, dmy(inicio), dmy(fim), du_total, dmy(fim_pess), dias_txt,
              eg["nome"], lib, p["horas_dia"], p["largura"], p["acostamento"],
              p["largura_limpeza"] if p["largura_limpeza"] > 0 else plataforma,
              round(p["aterro_por_km"], 0),
              (f"{p['h_subbase']} / {p['h_placa']}; {p['esp_junta']}" if rigido
               else f"{p['h_subbase']} / {p['h_base']} / {p['h_revest']}"),
              "sim" if usar_chuva else "não",
              (municipio + (" + Carnaval" if parar_carnaval else "")) if usar_feriados else "não",
              FONTE_SICRO, FONTE_CHUVA if usar_chuva else "-"]})
tab_etapas = pd.DataFrame([{"Etapa": e["nome"], "Código SICRO": e["codigo"], "Largura (m)": e["largura_m"],
                            "Produção por hora": e["producao_h"], "Unidade": e["unidade"],
                            "Ritmo de 1 equipe (m/dia)": round(e["ritmo"], 1),
                            "Equipes": e["equipes"],
                            "Limite de fornecimento (m/dia)": round(e["limite"], 1) if e["limite"] else "-",
                            "Ritmo da etapa (m/dia)": round(md.capacidade(e), 1), "Espera depois (dias)": e["espera"]}
                           for e in etapas])
# Avanço físico na data de referência: do levantamento, se houver; senão, o planejado para hoje.
if lev_ativo:
    data_ref, t_ref = dia_lev, t_lev
else:
    data_ref = min(max(hoje, inicio), fim)
    t_ref = cal.tempo_ate(data_ref)
sit_ref = md.situacao(res, t_ref)
duracoes = [extensao * 1000 / md.capacidade(e) for e in etapas]     # dias de trabalho de cada etapa
pesos = [100 * d / sum(duracoes) for d in duracoes]
plan_pct = [float(x) for x in sit_ref["% feito"]]
campo_pct = [100 * f / extensao for f in feitos] if lev_ativo else None
geral_plan = sum(w * x for w, x in zip(pesos, plan_pct)) / 100
geral_campo = sum(w * x for w, x in zip(pesos, campo_pct)) / 100 if lev_ativo else None
geral = geral_campo if lev_ativo else geral_plan


def aba_avanco(wb):
    """Aba "Avanço": tabela por etapa, gráfico de disco da obra e barras por etapa."""
    from openpyxl.chart import BarChart, DoughnutChart, Reference
    from openpyxl.chart.label import DataLabelList
    from openpyxl.chart.series import DataPoint
    from openpyxl.styles import Font, PatternFill
    ws = wb.create_sheet("Avanço", 0)
    fonte = (f"levantamento de campo de {dmy(data_ref)}" if lev_ativo
             else f"planejado para {dmy(data_ref)}")
    ws["A1"] = f"Avanço físico — {nome_obra}"
    ws["A1"].font = Font(bold=True, size=14)
    ws["A2"] = f"Situação: {fonte}."
    ws["A3"] = "Peso de cada etapa = dias de trabalho que ela leva para fazer a rodovia inteira."
    ws["A4"] = "(O app não tem custos. Com a planilha orçamentária, use o peso financeiro.)"
    cab = ["Etapa", "Peso (%)", "Planejado (%)"] + (["Campo (%)"] if lev_ativo else [])
    for c, txt in enumerate(cab, 1):
        cel = ws.cell(5, c, txt)
        cel.font = Font(bold=True)
        cel.fill = PatternFill("solid", fgColor="F3F3F3")
    for i, e in enumerate(etapas):
        lin = [e["nome"], round(pesos[i], 1), round(plan_pct[i], 1)]
        if lev_ativo:
            lin.append(round(campo_pct[i], 1))
        for c, v in enumerate(lin, 1):
            ws.cell(6 + i, c, v)
    ult = 5 + len(etapas)
    tot = ["Obra inteira (ponderado)", 100.0, round(geral_plan, 1)] + ([round(geral_campo, 1)] if lev_ativo else [])
    for c, v in enumerate(tot, 1):
        ws.cell(ult + 1, c, v).font = Font(bold=True)
    for lin in ws.iter_rows(min_row=6, max_row=ult + 1, min_col=2, max_col=len(cab)):
        for cel in lin:
            cel.number_format = "0.0"
    # dados do disco
    r = ult + 3
    ws.cell(r, 1, "Gráfico de disco").font = Font(bold=True)
    ws.cell(r, 2, "%").font = Font(bold=True)
    ws.cell(r + 1, 1, "Concluído"); ws.cell(r + 1, 2, round(geral, 1))
    ws.cell(r + 2, 1, "A executar"); ws.cell(r + 2, 2, round(100 - geral, 1))
    for k in (1, 2):
        ws.cell(r + k, 2).number_format = '0.0"%"'
    ws.column_dimensions["A"].width = 26
    for col in "BCD":
        ws.column_dimensions[col].width = 14

    disco = DoughnutChart(holeSize=55)
    disco.title = f"Obra {br(geral, 1)}% concluída ({dmy(data_ref)})"
    disco.add_data(Reference(ws, min_col=2, min_row=r, max_row=r + 2), titles_from_data=True)
    disco.set_categories(Reference(ws, min_col=1, min_row=r + 1, max_row=r + 2))
    serie = disco.series[0]
    for idx, cor in enumerate(["1F63B8", "E6E6E6"]):
        pt = DataPoint(idx=idx)
        pt.graphicalProperties.solidFill = cor
        pt.graphicalProperties.line.solidFill = "FFFFFF"
        serie.dPt.append(pt)
    # sem rótulos no disco: o título traz o número e a tabela ao lado traz os dois valores
    disco.legend.position = "b"
    disco.height, disco.width = 8, 12
    ws.add_chart(disco, f"A{r + 4}")

    barras = BarChart()
    barras.type = "bar"
    barras.grouping = "clustered"
    barras.title = "Avanço por etapa (%)"
    barras.add_data(Reference(ws, min_col=3, max_col=len(cab), min_row=5, max_row=ult), titles_from_data=True)
    barras.set_categories(Reference(ws, min_col=1, min_row=6, max_row=ult))
    for s, cor in zip(barras.series, ["7FB2EC", "1F63B8"]):
        s.graphicalProperties.solidFill = cor
        s.graphicalProperties.line.noFill = True
        s.dLbls = DataLabelList()
        s.dLbls.showVal = True
        s.dLbls.showSerName = False
        s.dLbls.showCatName = False
        s.dLbls.showLegendKey = False
    barras.gapWidth = 60
    barras.x_axis.tickLblSkip = 1                    # mostra o nome de todas as etapas
    barras.x_axis.scaling.orientation = "maxMin"     # primeira etapa em cima
    barras.y_axis.scaling.min, barras.y_axis.scaling.max = 0, 100
    barras.y_axis.majorGridlines = None
    barras.x_axis.delete = False
    barras.y_axis.delete = False
    barras.y_axis.number_format = "0"
    if lev_ativo:
        barras.legend.position = "b"
    else:
        barras.legend = None
    barras.height, barras.width = 14, 16
    ws.add_chart(barras, f"A{r + 21}")


buf = io.BytesIO()
with pd.ExcelWriter(buf, engine="openpyxl") as xw:
    resumo_obra.to_excel(xw, sheet_name="Resumo", index=False)
    tab_etapas.to_excel(xw, sheet_name="Etapas", index=False)
    tab.to_excel(xw, sheet_name="Cronograma", index=False)
    aba_avanco(xw.book)
st.download_button("📥 Baixar cronograma (Excel)", buf.getvalue(),
                   f"cronograma_{nome_obra.replace(' ', '_')}.xlsx",
                   "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                   type="primary")
st.caption(f"A planilha abre na aba **Avanço**: gráfico de disco com {br(geral, 1)}% da obra concluída "
           f"({'levantamento' if lev_ativo else 'planejado'} em {dmy(data_ref)}) e barras do avanço de "
           "cada etapa.")

# ------------------------------------------------------------------ LINK DA OBRA
link = {"inicio": inicio.isoformat()}


def no_link(chave, valor, padrao):
    if valor != padrao:
        link[chave] = ("true" if valor else "false") if isinstance(valor, bool) else (
            num_link(valor) if isinstance(valor, (int, float)) else str(valor))


no_link("tipo", tipo, TIPOS[0])
no_link("obra", nome_obra, "Rodovia exemplo")
no_link("km", extensao, 10.0)
no_link("dias", dias_txt, "Segunda a sexta")
no_link("chuva", usar_chuva, True)
no_link("feriados", usar_feriados, True)
if usar_feriados:
    no_link("municipio", municipio, MUNICIPIOS[0])
    no_link("carnaval", parar_carnaval, True)
no_link("tem_prazo", tem_prazo, False)
if tem_prazo:
    link["prazo"] = prazo.isoformat()
for i, e in enumerate(ETAPAS_ATIVAS):
    no_link(f"usar_{e['chave']}", usar_et[i], True)
    no_link(f"eq_{e['chave']}", n_eq[i], int(e.get("equipes_padrao", 1)))
campos_link = [("pista", "largura"), ("acost", "acostamento"), ("larg_limpeza", "largura_limpeza"),
               ("h_aterro", "altura_aterro"), ("talude", "talude_aterro"), ("h_sub", "h_subbase"),
               ("horas", "horas_dia"), ("lib", "liberacao_m"), ("dens", "densidade"),
               ("mob", "mobilizacao"), ("desmob", "desmobilizacao")]
campos_link += ([("h_placa", "h_placa"), ("esp_junta", "esp_junta")] if rigido else
                [("h_base", "h_base"), ("h_rev", "h_revest")])
for chave, campo in campos_link:
    no_link(chave, float(p[campo]), float(PREMISSAS[campo]))
no_link("pct_aterro", float(pct), 100 * PREMISSAS["frac_aterro"])
no_link("rend", float(rendimento), PREMISSAS["rendimento_pessimista"])
if trechos_aterro:
    link["trechos_aterro"] = ";".join(f"{num_link(a)}-{num_link(b)}:{num_link(m)}" for a, b, m in trechos_aterro)
prod_atual = [float(x) for x in tab_ref["Produção por hora"]]
if any(abs(a - e["producao_h"]) > 1e-9 for a, e in zip(prod_atual, ETAPAS_ATIVAS)):
    link["prod"] = ",".join(num_link(x) for x in prod_atual)
forn_atual = list(tab_ref["Fornecimento máx. por hora"])
if any(not pd.isna(x) and x > 0 for x in forn_atual):
    link["forn"] = ",".join("" if pd.isna(x) or x <= 0 else num_link(x) for x in forn_atual)
esp_atual = [float(x) for x in tab_ref["Espera depois (dias)"]]
if any(abs(a - float(e["espera"] or 0)) > 1e-9 for a, e in zip(esp_atual, ETAPAS_ATIVAS)):
    link["espera"] = ",".join(num_link(x) for x in esp_atual)
chuva_atual = [float(tab_chuva.iloc[0][m]) for m in MESES]
if any(abs(a - b) > 1e-9 for a, b in zip(chuva_atual, CHUVA_DIAS_MES)):
    link["chuvas"] = ",".join(num_link(x) for x in chuva_atual)

# Endereço da página no navegador (sem os dados do link). No Streamlit Cloud o app roda dentro
# de uma moldura com "/~/+" no caminho: o link usa o endereço público, sem essa parte.
base_url = (st.context.url or getattr(referencias, "URL_APP", "")).split("/~/+")[0]
st.markdown("**🔗 Salvar ou mandar esta obra**")
st.code(base_url.rstrip("/") + "/?" + urlencode(link), language=None, wrap_lines=True)
st.caption("Copie o link (botão no canto da caixa) e salve nos favoritos ou mande pelo WhatsApp: "
           "quem abrir vê esta mesma obra. Os levantamentos de campo não vão no link.")

# ------------------------------------------------------------------ PREMISSAS
with st.expander("📄 Premissas e fontes"):
    st.markdown("**Ritmo de cada etapa** (1 equipe; a etapa rende o número de equipes vezes esse "
                "ritmo, até o fornecimento máximo)")
    st.dataframe(pd.DataFrame([{"Etapa": e["nome"], "SICRO": e["codigo"],
                                "Largura (m)": br(e["largura_m"], 1),
                                "Produção por hora": f"{br(e['producao_h'], 2)} {e['unidade']}",
                                "Ritmo (m/dia)": round(e["ritmo"]),
                                "Fornecimento (m/dia)": br(e["limite"], 0) if e["limite"] else "sem limite"}
                               for e in etapas]), hide_index=True)
    st.markdown(
        "- **Produções:** composições do SICRO/DNIT, que supõem trabalho contínuo. O fornecimento "
        "(usina, caminhões, jazida) só limita se for informado nos ajustes.\n"
        "- **Larguras:** limpeza na largura do projeto; regularização, sub-base, base e imprimação na "
        "plataforma (pista + acostamentos, DNIT 151/2010-ES); ligante e CBUQ na pista. Espessuras: do "
        "projeto de pavimento.\n"
        f"- **Trechos:** a equipe seguinte entra quando a anterior libera {br(lib, 0)} m. As equipes de "
        "uma etapa trabalham juntas, na mesma frente, até o máximo por frente (critério de campo do "
        "app, não norma).\n"
        "- **Chuva:** média de dias com chuva ≥ 1 mm de cada mês em Cuiabá (INMET, normais "
        "1991–2020); cada dia de chuva é um dia perdido para todas as etapas.\n"
        "- **Feriados:** nacionais, Sexta-feira Santa e os do município escolhido (Cuiabá: 8/4, "
        "Corpus Christi e 8/12; Várzea Grande: 15/5). Carnaval é opcional.\n"
        "- **Hora extra:** rende como hora normal, até 2 h por dia (CLT, art. 59), e custa no mínimo "
        "50% a mais.\n"
        "- **Terraplenagem:** representada pela compactação do aterro; escavação e transporte entram "
        "pelo fornecimento. Volume estimado pela seção média (altura, talude e % da extensão em aterro) "
        "e corrigido nos trechos informados; o certo é o volume do projeto de terraplenagem.\n"
        + ("- **Pavimento rígido:** concreto simples com fôrmas deslizantes (DNIT 049/2013-ES). Placa, "
           "juntas e cura são valores de referência. As placas só começam com 1 dia de sub-base pronta "
           "à frente (alimentação contínua); a serragem precisa render pelo menos o mesmo que as placas "
           "(corte entre 6 e 12 h); a colocação das barras de transferência acompanha a vibroacabadora e "
           "não é contada à parte (não estão na composição SICRO das placas); sub-base "
           "granular como referência.\n" if rigido else "")
        + f"- **Cenário pessimista:** as equipes rendem {br(rendimento, 0)}% da produção do SICRO; o "
        "fornecimento continua o mesmo.\n"
        "- **Ritmo constante** ao longo da obra. O cronograma é o planejado; o executado entra pelo "
        "levantamento de campo (passo 7).")
    st.caption(f"Fontes: {FONTE_SICRO}; {FONTE_CHUVA}. Modelo matemático completo e testes: "
               "MODELAGEM.md e testes.py no repositório.")

st.caption(f"Produções de referência: {FONTE_SICRO}. Resultado é estimativa de planejamento, "
           "não substitui o projeto executivo.")
