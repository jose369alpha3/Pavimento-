"""
app.py - Cronograma de Pavimentação (página única).

Projeto de Cálculo Numérico - UFMT. Cálculos em modelo.py e metodos.py;
este arquivo só monta a tela.
Rodar no computador:  streamlit run app.py
"""

import datetime as dt
import io
import math

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import metodos as mt
import modelo as md
from referencias import (CHUVA_DIAS_MES, DESCRICOES, DIAS_NO_MES, ETAPAS, FONTE_CHUVA, FONTE_SICRO,
                         HORA_EXTRA_MAX_DIA, MESES, MUNICIPIOS, PREMISSAS)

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


# =============================================================================
st.title("🛣️ Cronograma de Pavimentação")
st.write("Preencha os passos **1** e **2**. O cronograma aparece logo abaixo.")

# ------------------------------------------------------------------ PASSO 1
st.header("1. Dados da obra")
nome_obra = st.text_input("Nome da obra", "Rodovia exemplo")
c1, c2 = st.columns(2)
extensao = c1.number_input("Extensão da rodovia (km)", min_value=0.25, max_value=300.0,
                           value=10.0, step=0.5)
inicio = c2.date_input("Data de início", value=proxima_segunda(dt.date.today()),
                       format="DD/MM/YYYY")
dias_txt = st.radio("Dias de trabalho", ["Segunda a sexta", "Segunda a sábado"], horizontal=True)
dias_semana = 5 if dias_txt == "Segunda a sexta" else 6
usar_chuva = st.checkbox("Descontar os dias de chuva (média de Cuiabá)", value=True,
                         help="Usa o número médio de dias de chuva de cada mês (INMET). "
                              "Obra começando na época das chuvas demora mais.")
usar_feriados = st.checkbox("Descontar feriados", value=False,
                            help="Feriados nacionais e Sexta-feira Santa, mais os do município escolhido. "
                                 "Feriado que cai em dia de trabalho vira dia parado.")
municipio, parar_carnaval = MUNICIPIOS[-1], False
if usar_feriados:
    f1, f2 = st.columns(2)
    municipio = f1.selectbox("Município da obra", MUNICIPIOS)
    parar_carnaval = f2.checkbox("Parar no Carnaval", value=True,
                                 help="Segunda e terça de Carnaval são ponto facultativo, não feriado.")
tem_prazo = st.checkbox("Tenho um prazo para terminar")
prazo = None
if tem_prazo:
    prazo = st.date_input("Terminar até", value=inicio + dt.timedelta(days=90), format="DD/MM/YYYY")

# ------------------------------------------------------------------ PASSO 2
st.header("2. Equipes de cada etapa")
st.caption("Desmarque o que a obra não tem. Use − e + para o número de equipes: as equipes de uma "
           "etapa trabalham juntas, na mesma frente.")
usar_et, n_eq = [], []
for e in ETAPAS:
    with st.container(horizontal=True, vertical_alignment="center", gap="small"):
        u = st.checkbox(e["nome"], value=True, key=f"usar_{e['chave']}", width="stretch")
        n = st.number_input(f"Equipes de {e['nome']}", min_value=1, max_value=int(e["max_frente"]),
                            value=1, step=1, key=f"eq_{e['chave']}", label_visibility="collapsed",
                            disabled=not u, width=130)
    usar_et.append(bool(u))
    n_eq.append(int(n))
st.caption("O + para no máximo de equipes que cabem juntas no mesmo trecho: 2 no CBUQ, nos ligantes "
           "e na sinalização (uma por faixa); 3 nas demais. É critério de campo do app, não norma.")
with st.expander("📋 O que cada etapa faz"):
    for e in ETAPAS:
        faz, nao, norma = DESCRICOES[e["chave"]]
        st.markdown(f"**{e['nome']}** — {faz}" + (f" {nao}" if nao else "") +
                    f"  \n*Norma:* {norma}. *SICRO:* {e['codigo']}.")

with st.expander("⚙️ Ajustes do engenheiro (opcional)"):
    st.caption("Já vem com valores típicos. Mude só se tiver os dados do projeto.")
    p = dict(PREMISSAS)
    st.markdown("**Seção da rodovia**")
    s1, s2, s3 = st.columns(3)
    p["largura"] = s1.number_input("Pista (m)", 3.0, 30.0, PREMISSAS["largura"], 0.5,
                                   help="Pista de rolamento: 2 faixas de 3,5 m = 7 m.")
    p["acostamento"] = s2.number_input("Acostamento de cada lado (m)", 0.0, 5.0, PREMISSAS["acostamento"],
                                       0.5, help="Do projeto (ex.: rodovia classe II em relevo plano: "
                                                 "2,50 m). Entra na regularização, sub-base, base e "
                                                 "imprimação, que são feitas junto com a pista "
                                                 "(DNIT 151/2010-ES).")
    p["largura_limpeza"] = s3.number_input("Largura de limpeza (m)", 0.0, 200.0, PREMISSAS["largura_limpeza"],
                                           1.0, help="Do projeto: plataforma mais taludes. "
                                                     "0 = igual à plataforma (pista + acostamentos).")
    st.markdown("**Espessuras do projeto de pavimento** (vêm do MeDiNa ou de outro método)")
    e1, e2, e3 = st.columns(3)
    p["h_subbase"] = e1.number_input("Sub-base (m)", 0.05, 1.0, PREMISSAS["h_subbase"], 0.01)
    p["h_base"] = e2.number_input("Base (m)", 0.05, 1.0, PREMISSAS["h_base"], 0.01)
    p["h_revest"] = e3.number_input("Revestimento (m)", 0.02, 0.30, PREMISSAS["h_revest"], 0.01,
                                    help="Revestimento em duas camadas: digite a espessura total. "
                                         "A usina e a equipe são as mesmas.")
    st.markdown("**Operação**")
    a1, a2 = st.columns(2)
    p["horas_dia"] = a2.number_input("Horas produtivas por dia", 1.0, 24.0, PREMISSAS["horas_dia"], 0.5,
                                     help="O SICRO supõe trabalho contínuo. Diminua para descontar "
                                          "esperas de material, ensaios e chuva.")
    p["liberacao_m"] = a1.number_input("Equipe seguinte entra após (m)", 50.0, 5000.0,
                                       PREMISSAS["liberacao_m"], 50.0,
                                       help="Distância que uma equipe libera antes da próxima começar.")
    p["aterro_por_km"] = a2.number_input("Volume de aterro (m³ por km)", 0.0, 200000.0,
                                         PREMISSAS["aterro_por_km"], 500.0)
    p["densidade"] = a1.number_input("Densidade do CBUQ (t/m³)", 1.5, 3.0, PREMISSAS["densidade"], 0.05)
    p["mobilizacao"] = a2.number_input("Mobilização (dias úteis)", 0.0, 120.0, PREMISSAS["mobilizacao"], 1.0)
    p["desmobilizacao"] = a1.number_input("Desmobilização (dias úteis)", 0.0, 120.0,
                                          PREMISSAS["desmobilizacao"], 1.0)
    st.markdown("**Produção de referência (SICRO/DNIT) e espera depois de cada etapa**")
    base_ref = pd.DataFrame({
        "Etapa": [e["nome"] for e in ETAPAS],
        "Código SICRO": [e["codigo"] for e in ETAPAS],
        "Produção por hora": [e["producao_h"] for e in ETAPAS],
        "Unidade": [e["unidade"] for e in ETAPAS],
        "Fornecimento máx. por hora": [np.nan] * len(ETAPAS),
        "Espera depois (dias)": [e["espera"] for e in ETAPAS]})
    tab_ref = st.data_editor(
        base_ref, hide_index=True, key="ref", disabled=["Etapa", "Código SICRO", "Unidade"],
        column_config={
            "Produção por hora": st.column_config.NumberColumn(min_value=0.01, format="%.2f"),
            "Fornecimento máx. por hora": st.column_config.NumberColumn(
                min_value=0.0, format="%.2f",
                help="Quanto a usina, a frota de caminhões ou a jazida consegue entregar por hora, "
                     "na mesma unidade da produção (ex.: CBUQ em t/h = capacidade da usina). "
                     "Vazio = sem limite."),
            "Espera depois (dias)": st.column_config.NumberColumn(min_value=0.0, step=0.5),
        })
    st.caption(f"Fonte: {FONTE_SICRO}. A espera de 2 dias após a imprimação é premissa "
               "(cura do ligante); confirme no projeto. Fornecimento máximo: com 2 ou mais "
               "equipes, a etapa não passa desse valor (as equipes dividem o material).")
    st.markdown("**Dias de chuva por mês** (dia com chuva = dia de trabalho perdido)")
    tab_chuva = st.data_editor(
        pd.DataFrame({"Mês": MESES, "Dias com chuva": CHUVA_DIAS_MES}).set_index("Mês").T,
        key="chuva", column_config={m: st.column_config.NumberColumn(m, min_value=0.0, max_value=28.0,
                                                                      step=0.5, format="%.1f")
                                    for m in MESES})
    st.caption(f"Fonte: {FONTE_CHUVA}. Troque pelos dados do local da obra, se tiver.")

# ------------------------------------------------------------------ CÁLCULO
etapas = []
for i, e in enumerate(ETAPAS):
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
                   "cor": CORES[i % len(CORES)]})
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
plataforma = p["largura"] + 2 * p["acostamento"]
st.caption(f"Calculado com: pista de {br(p['largura'], 1)} m e plataforma de {br(plataforma, 1)} m; "
           f"sub-base {br(100 * p['h_subbase'], 0)} cm, base {br(100 * p['h_base'], 0)} cm e "
           f"revestimento {br(100 * p['h_revest'], 0)} cm; "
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
            st.markdown(f"**Opção 1 — mais equipes:** não resolve. {sug['limitada_por']} já tem o "
                        "máximo de equipes que cabem na mesma frente: seria preciso abrir outra frente "
                        "de obra (outro trecho, com todas as etapas).")
        elif sug["limitada_por"]:
            st.markdown(f"**Opção 1 — mais equipes:** não resolve. {sug['limitada_por']} "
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
                            "a mais. Cálculo pela bisseção, explicado no fim da página.")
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
if st.checkbox("Informar um levantamento de campo"):
    padrao_lev = hoje if inicio < hoje <= fim else inicio + (fim - inicio) / 2
    dia_lev = st.date_input("Data do levantamento", value=padrao_lev, format="DD/MM/YYYY")
    t_lev = cal.tempo_ate(dia_lev)
    plan_lev = md.situacao(res, t_lev)
    st.caption("A tabela vem preenchida com o planejado para esse dia. Troque pelo que foi medido.")
    lev = st.data_editor(
        pd.DataFrame({"Etapa": plan_lev["Etapa"], "km feitos": plan_lev["km feitos"].round(2)}),
        hide_index=True, disabled=["Etapa"], key=f"lev_{dia_lev}",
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
                "etapa, o app traça a reta que melhor passa pelos pontos (quadrados mínimos) e "
                "usa a inclinação dela como ritmo real.")
    nomes = [e["nome"] for e in etapas]
    sel = st.selectbox("Etapa", nomes, index=g)
    js = nomes.index(sel)
    t_ini = math.ceil(float(res["S"][js, 0]))
    ex_t = [t_ini + k for k in (3, 6, 9)]
    exemplo = pd.DataFrame({
        "Data": [cal.data(t) for t in ex_t],
        "km feitos": [round(f * float(md.situacao(res, t).loc[js, "km feitos"]), 2)
                      for f, t in zip((0.82, 0.88, 0.84), ex_t)]})
    hist = st.data_editor(
        exemplo, num_rows="dynamic", hide_index=True, key=f"hist_{sel}",
        column_config={"Data": st.column_config.DateColumn("Data", format="DD/MM/YYYY"),
                       "km feitos": st.column_config.NumberColumn(
                           "km feitos", min_value=0.0, max_value=float(extensao), step=0.05,
                           format="%.2f")})
    st.caption("Valores de exemplo (cerca de 85% do planejado). Substitua pelos levantamentos reais.")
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
                with st.expander("Como o ritmo real é calculado (quadrados mínimos)"):
                    st.latex(r"\min_{a,b}\sum_i \left(k_i - a - b\,t_i\right)^2")
                    st.latex(r"\begin{bmatrix} n & \sum t_i \\ \sum t_i & \sum t_i^2 \end{bmatrix}"
                             r"\begin{bmatrix} a \\ b \end{bmatrix} = "
                             r"\begin{bmatrix} \sum k_i \\ \sum t_i k_i \end{bmatrix}")
                    st.caption("t = dias úteis desde o início; k = km concluídos. O sistema das "
                               "equações normais é resolvido por Eliminação de Gauss (Ruggiero & "
                               f"Lopes, caps. 3 e 6). Aqui: a = {br(q['a'], 4)}, b = {br(q['b'], 4)} "
                               f"km/dia útil.")
    usar_real = ritmo_real is not None and st.checkbox("Usar o ritmo real dessa etapa na nova previsão",
                                                       value=True)
    ritmos = [e["ritmo"] for e in etapas]
    if usar_real:
        ritmos[js] = ritmo_real / etapas[js]["equipes"]
    novo = md.reprogramar(etapas, extensao, lib, t_lev, feitos, desmob, ritmos)
    fim_novo = cal.data(novo["T"])
    du_novo = cal.dias_uteis(fim_novo)
    dif_du = du_novo - du_total
    st.metric("Nova previsão de término", dmy(fim_novo),
              f"{dif_du:+d} dias úteis em relação ao planejado" if dif_du else "igual ao planejado",
              delta_color="inverse")
    if prazo is not None:
        if novo["T"] <= prazo_t + 1e-9:
            st.success(f"Com essa previsão, a obra cabe no prazo de {dmy(prazo)}.")
        else:
            st.error(f"Com essa previsão, a obra passa do prazo de {dmy(prazo)} em "
                     f"{du_novo - prazo_du} dias úteis.")

# ------------------------------------------------------------------ EXCEL
resumo_obra = pd.DataFrame({
    "Item": ["Obra", "Extensão (km)", "Início", "Término previsto", "Duração (dias úteis)",
             "Dias de trabalho", "Etapa que segura a obra", "Equipe seguinte entra após (m)",
             "Horas produtivas por dia", "Pista (m)", "Acostamento de cada lado (m)",
             "Largura de limpeza (m)", "Espessuras sub-base / base / revestimento (m)",
             "Desconto de chuva", "Feriados", "Fonte das produções", "Fonte da chuva"],
    "Valor": [nome_obra, extensao, dmy(inicio), dmy(fim), du_total, dias_txt, eg["nome"], lib,
              p["horas_dia"], p["largura"], p["acostamento"],
              p["largura_limpeza"] if p["largura_limpeza"] > 0 else plataforma,
              f"{p['h_subbase']} / {p['h_base']} / {p['h_revest']}",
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
buf = io.BytesIO()
with pd.ExcelWriter(buf, engine="openpyxl") as xw:
    resumo_obra.to_excel(xw, sheet_name="Resumo", index=False)
    tab_etapas.to_excel(xw, sheet_name="Etapas", index=False)
    tab.to_excel(xw, sheet_name="Cronograma", index=False)
st.download_button("📥 Baixar cronograma (Excel)", buf.getvalue(),
                   f"cronograma_{nome_obra.replace(' ', '_')}.xlsx",
                   "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                   type="primary")

# ------------------------------------------------------------------ MATEMÁTICA
with st.expander("📐 Como o app calcula (modelo matemático)"):
    st.markdown("**1. Ritmo de cada equipe** — produção do SICRO por hora convertida em metros "
                "de pista por dia:")
    st.latex(r"r_j = \frac{P_j \cdot H}{q_j}\quad\left[\frac{\text{m}}{\text{dia}}\right]")
    st.caption("P = produção da equipe (SICRO, por hora); H = horas por dia; q = serviço por metro "
               "de rodovia (m², m³ ou t por m, conforme a largura da etapa, a espessura e a densidade). "
               "Largura: limpeza na largura de limpeza; regularização, sub-base, base e imprimação na "
               "plataforma (pista + acostamentos); ligante e CBUQ na pista.")
    st.dataframe(pd.DataFrame([{"Etapa": e["nome"], "Largura (m)": br(e["largura_m"], 1),
                                "P (por h)": f"{br(e['producao_h'], 2)} {e['unidade']}",
                                "q (por m)": f"{br(e['servico_por_m'], 3)} {e['unidade']}",
                                "r (m/dia)": round(e["ritmo"]),
                                "R (m/dia)": br(e["limite"], 0) if e["limite"] else "sem limite"}
                               for e in etapas]), hide_index=True)
    st.markdown("**Limite de fornecimento** — a etapa inteira não passa do que a usina, a frota ou a "
                "jazida entrega por dia (R, na mesma conta do ritmo). Com n equipes:")
    st.latex(r"P_{etapa} = \min(n_j\, r_j,\; R_j),\qquad R_j = \frac{C_j \cdot H}{q_j}")
    st.caption("C = fornecimento máximo por hora (ex.: CBUQ: capacidade da usina em t/h). Quando "
               "n r ≥ R, mais equipes não aumentam o ritmo.")

    st.markdown("**2. Cronograma em fluxo** — a rodovia é dividida em trechos de comprimento "
                f"L = {br(lib, 0)} m. A etapa j começa no trecho s quando a etapa anterior terminou "
                "esse trecho (mais a espera) **e** a própria etapa terminou o trecho anterior. As n "
                "equipes de uma etapa trabalham juntas, na mesma frente:")
    st.latex(r"S_{j,s} = \max\left(F_{j-1,s} + e_{j-1},\; F_{j,\,s-1}\right),\qquad "
             r"F_{j,s} = S_{j,s} + \frac{L_s}{\alpha\, \min(n_j\, r_j,\, R_j)}")
    st.latex(r"T(\alpha) = \max_{j,s} F_{j,s} + T_{desmob}")
    st.caption("n = número de equipes da etapa (até o máximo por frente); e = espera (cura); "
               "α = fator de horas: multiplica "
               "as horas produtivas de equipes e fornecimento (α = 1 no cronograma normal; "
               "α = (H + h_extra)/H com hora extra). Essa regra é a passagem de ida do CPM aplicada "
               "à rede etapa × trecho. Os tempos estão em dias de trabalho efetivo; o calendário "
               "converte em datas (item 4).")

    a_max = 24.0 / p["horas_dia"]
    st.markdown("**3. Bisseção — hora extra necessária para um prazo** (Ruggiero & Lopes, cap. 2)")
    st.latex(r"f(\alpha) = T(\alpha) - T_{meta} = 0,\qquad \alpha \in [1,\; 24/H]")
    st.caption("Cada caminho da rede dura c + d/α (c: mobilização, esperas; d: trechos divididos "
               "pelo ritmo). T(α) é o máximo desses termos: contínua e estritamente decrescente, "
               "então, se f(1) > 0 e f(24/H) < 0, há uma única raiz (Bolzano). A bisseção foi escrita "
               "para achar o MENOR α com f(α) ≤ 0 (mantém f(a) > 0 ≥ f(b)): continua correta mesmo "
               "se f tiver trechos planos. f não usa datas nem arredonda dias, por isso não tem saltos.")
    meta_demo = st.number_input("Prazo para a demonstração (dias de trabalho)", min_value=1,
                                value=max(1, int(round(0.8 * T))), step=1)
    f_demo = lambda a: md.calcular(etapas, extensao, lib, mob, desmob, alfa=a)["T"] - meta_demo
    bis = mt.bissecao(f_demo, 1.0, a_max, eps=1e-4)
    if bis["status"] != "ok":
        if f_demo(1.0) <= 0:
            st.write("Com α = 1 o prazo já é atendido: f(1) ≤ 0, não há raiz no intervalo.")
        else:
            st.write("f(1) e f(24/H) têm o mesmo sinal: nem com 24 h por dia o prazo é atingido.")
    else:
        fp = mt.falsa_posicao(f_demo, 1.0, a_max, eps=1e-4)
        c1, c2 = st.columns(2)
        previsto = math.ceil(math.log2((a_max - 1.0) / 1e-4))
        c1.metric("α* (bisseção)", br(bis["raiz"], 4),
                  f"= {br((bis['b_final'] - 1) * p['horas_dia'], 2)} h extras por dia",
                  delta_color="off", delta_arrow="off")
        c2.metric("Iterações da bisseção", bis["iteracoes"], f"previsto: {previsto}",
                  delta_color="off", delta_arrow="off")
        aa = np.linspace(1.0, a_max, 120)
        figa = go.Figure(go.Scatter(x=aa, y=[f_demo(a) for a in aa], mode="lines", name="f(α)"))
        figa.add_hline(y=0, line_color="#868e96")
        figa.add_trace(go.Scatter(x=[bis["raiz"]], y=[0], mode="markers", name="raiz",
                                  marker=dict(size=11, color="#c92a2a", symbol="x")))
        figa.update_layout(showlegend=False)
        figa.update_xaxes(title="α (fator de horas)")
        figa.update_yaxes(title="f(α) (dias de trabalho)")
        st.plotly_chart(estilo(figa, 300), config=SEM_BARRA)
        tb = pd.DataFrame(bis["tabela"]).round(5)
        st.dataframe(tb, hide_index=True)
        st.caption("Critério de parada: b − a < ε = 10⁻⁴. O número de iterações da bisseção é "
                   "conhecido antes de começar: k ≥ log₂((b − a)/ε).")
        if fp["status"] == "ok":
            if fp["iteracoes"] > bis["iteracoes"]:
                txt_fp = ("precisou de mais iterações: como T(α) é convexa, um dos extremos do "
                          "intervalo fica parado e a convergência fica lenta.")
            else:
                txt_fp = ("convergiu em menos iterações neste caso, mas não tem número de iterações "
                          "garantido de antemão; quando um extremo fica parado, pode ficar lenta.")
            st.markdown(f"**Comparação — Posição Falsa** (cap. 2, critério |f(x)| < 10⁻⁴ dia): "
                        f"raiz {br(fp['raiz'], 4)} em {fp['iteracoes']} iterações. Ela {txt_fp}")

    st.markdown("**4. Calendário com chuva e feriados** — feriados (se marcados) não são dias de "
                "trabalho, como o fim de semana. Cada dia de trabalho d vale w(d) = 1 − c(m)/D(m) "
                "dias efetivos, em que c(m) é o número médio de dias de chuva do mês e D(m) os dias "
                "do mês. A data de término é o primeiro dia em que o acumulado de w alcança T:")
    st.latex(r"\text{término} = \min\{\, d : \textstyle\sum_{d' \le d} w(d') \ge T \,\}")
    st.caption(f"Fonte: {FONTE_CHUVA}. Em Cuiabá, janeiro perde cerca de metade dos dias; julho, "
               "cerca de 3%. Por isso a mesma obra demora mais começando em dezembro do que em maio.")

    st.markdown("**5. Quadrados mínimos (acompanhamento)** — no passo 7, o ritmo real de uma "
                "etapa é a inclinação da reta ajustada aos levantamentos de campo (Ruggiero & Lopes, "
                "cap. 6), resolvida por eliminação de Gauss (cap. 3); a nova previsão usa esse ritmo "
                "a partir do que já foi feito.")
    st.markdown("**6. Hipóteses**")
    st.markdown("- Produções do SICRO supõem trabalho contínuo; o fornecimento só limita se for informado.\n"
                "- Com limite de fornecimento, as equipes da etapa dividem o material igualmente.\n"
                "- Chuva pela média do mês: cada dia com chuva ≥ 1 mm é um dia perdido, igual para "
                "todas as etapas. Feriados: opcionais (nacionais, Sexta-feira Santa e os de Cuiabá "
                "ou Várzea Grande; Carnaval à parte).\n"
                "- As equipes de uma etapa trabalham juntas na mesma frente, sem se atrapalhar, até o "
                "máximo por frente (critério de campo do app).\n"
                "- Larguras: camadas e imprimação na plataforma (pista + acostamentos); ligante e CBUQ "
                "na pista; limpeza na largura do projeto. Espessuras: do projeto de pavimento.\n"
                "- Hora extra rende como hora normal e vale para equipes e fornecimento (CLT: até 2 h por dia).\n"
                "- Ritmo constante ao longo da obra; trechos de mesmo comprimento.\n"
                "- Terraplenagem representada pela compactação do aterro (volume do projeto); "
                "escavação e transporte entram pelo limite de fornecimento.\n"
                "- O cronograma é o planejado; o executado entra pelo levantamento de campo (passo 7).")

st.caption(f"Produções de referência: {FONTE_SICRO}. Resultado é estimativa de planejamento, "
           "não substitui o projeto executivo.")
