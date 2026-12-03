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
from referencias import ETAPAS, FONTE_SICRO, PREMISSAS

st.set_page_config(page_title="Cronograma de Pavimentação", page_icon="🛣️", layout="centered")

CORES = ["#868e96", "#a0522d", "#e67700", "#c2a000", "#2b8a3e", "#1864ab", "#5f3dc4",
         "#212529", "#d6336c"]


def br(x, nd=1):
    """Número com vírgula decimal."""
    return f"{x:,.{nd}f}".replace(",", "§").replace(".", ",").replace("§", ".")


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
tem_prazo = st.checkbox("Tenho um prazo para terminar")
prazo = None
if tem_prazo:
    prazo = st.date_input("Terminar até", value=inicio + dt.timedelta(days=90), format="DD/MM/YYYY")

# ------------------------------------------------------------------ PASSO 2
st.header("2. Equipes de cada etapa")
st.caption("Desmarque o que a obra não tem. Mude o número de equipes se for o caso.")
base_equipes = pd.DataFrame({"Usar": [True] * len(ETAPAS),
                             "Etapa": [e["nome"] for e in ETAPAS],
                             "Equipes": [1] * len(ETAPAS)})
tab_equipes = st.data_editor(
    base_equipes, hide_index=True, key="equipes", disabled=["Etapa"],
    column_config={
        "Usar": st.column_config.CheckboxColumn("Usar"),
        "Etapa": st.column_config.TextColumn("Etapa"),
        "Equipes": st.column_config.NumberColumn("Equipes", min_value=1, max_value=10, step=1),
    })

with st.expander("⚙️ Ajustes do engenheiro (opcional)"):
    st.caption("Já vem com valores típicos. Mude só se tiver os dados do projeto.")
    p = dict(PREMISSAS)
    a1, a2 = st.columns(2)
    p["largura"] = a1.number_input("Largura da pista (m)", 3.0, 30.0, PREMISSAS["largura"], 0.5)
    p["horas_dia"] = a2.number_input("Horas produtivas por dia", 1.0, 24.0, PREMISSAS["horas_dia"], 0.5,
                                     help="O SICRO supõe trabalho contínuo. Diminua para descontar "
                                          "esperas de material, ensaios e chuva.")
    p["liberacao_m"] = a1.number_input("Equipe seguinte entra após (m)", 50.0, 5000.0,
                                       PREMISSAS["liberacao_m"], 50.0,
                                       help="Distância que uma equipe libera antes da próxima começar.")
    p["aterro_por_km"] = a2.number_input("Volume de aterro (m³ por km)", 0.0, 200000.0,
                                         PREMISSAS["aterro_por_km"], 500.0)
    p["h_subbase"] = a1.number_input("Espessura da sub-base (m)", 0.05, 1.0, PREMISSAS["h_subbase"], 0.01)
    p["h_base"] = a2.number_input("Espessura da base (m)", 0.05, 1.0, PREMISSAS["h_base"], 0.01)
    p["h_revest"] = a1.number_input("Espessura do revestimento (m)", 0.02, 0.30, PREMISSAS["h_revest"], 0.01)
    p["densidade"] = a2.number_input("Densidade do CBUQ (t/m³)", 1.5, 3.0, PREMISSAS["densidade"], 0.05)
    p["mobilizacao"] = a1.number_input("Mobilização (dias úteis)", 0.0, 120.0, PREMISSAS["mobilizacao"], 1.0)
    p["desmobilizacao"] = a2.number_input("Desmobilização (dias úteis)", 0.0, 120.0,
                                          PREMISSAS["desmobilizacao"], 1.0)
    st.markdown("**Produção de referência (SICRO/DNIT) e espera depois de cada etapa**")
    base_ref = pd.DataFrame({
        "Etapa": [e["nome"] for e in ETAPAS],
        "Código SICRO": [e["codigo"] for e in ETAPAS],
        "Produção por hora": [e["producao_h"] for e in ETAPAS],
        "Unidade": [e["unidade"] for e in ETAPAS],
        "Espera depois (dias)": [e["espera"] for e in ETAPAS]})
    tab_ref = st.data_editor(
        base_ref, hide_index=True, key="ref", disabled=["Etapa", "Código SICRO", "Unidade"],
        column_config={
            "Produção por hora": st.column_config.NumberColumn(min_value=0.01, format="%.2f"),
            "Espera depois (dias)": st.column_config.NumberColumn(min_value=0.0, step=0.5),
        })
    st.caption(f"Fonte: {FONTE_SICRO}. A espera de 2 dias após a imprimação é premissa "
               "(cura do ligante); confirme no projeto.")

# ------------------------------------------------------------------ CÁLCULO
etapas = []
for i, e in enumerate(ETAPAS):
    if not bool(tab_equipes.loc[i, "Usar"]):
        continue
    prod = tab_ref.loc[i, "Produção por hora"]
    e2 = dict(e, producao_h=e["producao_h"] if pd.isna(prod) or prod <= 0 else float(prod))
    etapas.append({"nome": e["nome"], "codigo": e["codigo"], "unidade": e["unidade"],
                   "producao_h": e2["producao_h"],
                   "servico_por_m": md.metros_por_unidade(e2, p),
                   "ritmo": md.ritmo_m_dia(e2, p),
                   "equipes": 1 if pd.isna(tab_equipes.loc[i, "Equipes"]) else max(1, int(tab_equipes.loc[i, "Equipes"])),
                   "espera": 0.0 if pd.isna(tab_ref.loc[i, "Espera depois (dias)"]) else float(tab_ref.loc[i, "Espera depois (dias)"]),
                   "cor": CORES[i % len(CORES)]})
if not etapas:
    st.warning("Marque pelo menos uma etapa no passo 2.")
    st.stop()

mob, desmob, lib = p["mobilizacao"], p["desmobilizacao"], p["liberacao_m"]
res = md.calcular(etapas, extensao, lib, mob, desmob)
T = res["T"]
du_total = math.ceil(T - 1e-9)
tab, dias = md.tabela_cronograma(res, inicio, dias_semana)
fim = md.data_do_tempo(T, inicio, dias_semana, dias)
g = md.gargalo(etapas)
reforco = [dict(e) for e in etapas]
reforco[g]["equipes"] += 1
T_ref = md.calcular(reforco, extensao, lib, mob, desmob)["T"]
fim_ref = md.data_do_tempo(T_ref, inicio, dias_semana)

# ------------------------------------------------------------------ RESULTADO
st.header("3. Resultado")
r1, r2 = st.columns(2)
r1.metric("A obra termina em", dmy(fim))
r2.metric("Duração", f"{du_total} dias úteis", f"cerca de {br(du_total / dias_semana, 0)} semanas",
          delta_color="off", delta_arrow="off")
eg = etapas[g]
ganho = du_total - math.ceil(T_ref - 1e-9)
txt_ganho = (f"Com **mais 1 equipe** nela, a obra terminaria em **{dmy(fim_ref)}** "
             f"({ganho} dias úteis a menos)." if ganho > 0 else
             "Como a obra é curta, mais 1 equipe nela não muda a data de término.")
st.info(f"**Etapa que segura a obra: {eg['nome']}** — a mais lenta, com "
        f"{br(eg['ritmo'] * eg['equipes'], 0)} m por dia. " + txt_ganho)

if prazo is not None:
    prazo_du = md.dias_uteis_ate(inicio, prazo, dias_semana)
    if du_total <= prazo_du:
        st.success(f"✅ **Cabe no prazo** de {dmy(prazo)}: sobram {prazo_du - du_total} dias úteis.")
    else:
        st.error(f"❌ **Não cabe no prazo** de {dmy(prazo)}: faltam {du_total - prazo_du} dias úteis.")
        sug = md.sugerir_equipes(etapas, extensao, lib, mob, desmob, prazo_du)
        if sug["cabe"] and sug["extras"]:
            txt = ", ".join(f"+{n} em {k}" for k, n in sug["extras"].items())
            st.markdown(f"**Opção 1 — mais equipes:** {txt}. Termina em "
                        f"{dmy(md.data_do_tempo(sug['T'], inicio, dias_semana))}.")
        else:
            st.markdown("**Opção 1 — mais equipes:** só acrescentar equipes não resolve.")
        f_prazo = lambda a: md.calcular(etapas, extensao, lib, mob, desmob, alfa=a)["T"] - prazo_du
        b = mt.bissecao(f_prazo, 1.0, 10.0, eps=1e-4)
        if b["status"] == "ok":
            pct = math.ceil((b["raiz"] - 1) * 100)
            st.markdown(f"**Opção 2 — mais produção:** todas as equipes precisariam render "
                        f"**{pct}% a mais** (mais horas por dia ou equipes maiores). "
                        f"Cálculo pela bisseção, explicado no fim da página.")
        else:
            piso = math.ceil(md.calcular(etapas, extensao, lib, mob, desmob, alfa=1e6)["T"] - 1e-9)
            st.markdown(f"**Opção 2 — mais produção:** não resolve. Mesmo com produção 10 vezes "
                        f"maior, o mínimo é de cerca de {piso} dias úteis (mobilização, esperas "
                        f"e desmobilização).")

# ------------------------------------------------------------------ SITUAÇÃO
st.header("4. Onde cada equipe deve estar")
hoje = dt.date.today()
padrao = hoje if inicio <= hoje <= fim else inicio + (fim - inicio) / 2
dia = st.date_input("Ver a situação no dia", value=padrao, format="DD/MM/YYYY")
t_dia = md.dias_uteis_ate(inicio, dia, dias_semana)
if t_dia <= mob and mob > 0:
    st.caption("Nesse dia a obra ainda está na mobilização (montagem do canteiro).")
sit = md.situacao(res, t_dia)
st.dataframe(
    sit[["Etapa", "% feito", "Onde"]], hide_index=True,
    column_config={"% feito": st.column_config.ProgressColumn("Feito", min_value=0, max_value=100,
                                                              format="%.0f%%", width="small"),
                   "Onde": st.column_config.TextColumn("Onde", width="small")})
st.caption(f"Situação planejada ao fim do dia {dmy(dia)} ({t_dia} dias úteis desde o início).")

# ------------------------------------------------------------------ TEMPO x KM
xmax = max(du_total, prazo_du) if prazo is not None else du_total
passo = max(5, int(round(xmax / 6 / 5)) * 5)
ticks = list(range(0, xmax + 1, passo))
dias_eixo = md.lista_dias_uteis(inicio, dias_semana, xmax + 2)
rotulos = [md.data_do_tempo(t + 1e-9, inicio, dias_semana, dias_eixo).strftime("%d/%m") for t in ticks]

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
    fig.add_vline(x=prazo_du, line_dash="dash", line_color="#c92a2a")
    fig.add_annotation(x=prazo_du, y=0, text="prazo", showarrow=False, yshift=-10,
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
    d0 = md.data_do_tempo(ini_j[j] + 1e-9, inicio, dias_semana, dias)
    d1 = md.data_do_tempo(fim_j[j], inicio, dias_semana, dias)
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
    t_lev = md.dias_uteis_ate(inicio, dia_lev, dias_semana)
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
    dias_ex = md.lista_dias_uteis(inicio, dias_semana, max(ex_t) + 2)
    exemplo = pd.DataFrame({
        "Data": [md.data_do_tempo(t, inicio, dias_semana, dias_ex) for t in ex_t],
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
        tt = [md.dias_uteis_ate(inicio, pd.Timestamp(d).date(), dias_semana) for d in h["Data"]]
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
    du_novo = math.ceil(novo["T"] - 1e-9)
    fim_novo = md.data_do_tempo(novo["T"], inicio, dias_semana)
    dif_du = du_novo - du_total
    st.metric("Nova previsão de término", dmy(fim_novo),
              f"{dif_du:+d} dias úteis em relação ao planejado" if dif_du else "igual ao planejado",
              delta_color="inverse")
    if prazo is not None:
        if du_novo <= prazo_du:
            st.success(f"Com essa previsão, a obra cabe no prazo de {dmy(prazo)}.")
        else:
            st.error(f"Com essa previsão, a obra passa do prazo de {dmy(prazo)} em "
                     f"{du_novo - prazo_du} dias úteis.")

# ------------------------------------------------------------------ EXCEL
resumo_obra = pd.DataFrame({
    "Item": ["Obra", "Extensão (km)", "Início", "Término previsto", "Duração (dias úteis)",
             "Dias de trabalho", "Etapa que segura a obra", "Equipe seguinte entra após (m)",
             "Horas produtivas por dia", "Fonte das produções"],
    "Valor": [nome_obra, extensao, dmy(inicio), dmy(fim), du_total, dias_txt, eg["nome"], lib,
              p["horas_dia"], FONTE_SICRO]})
tab_etapas = pd.DataFrame([{"Etapa": e["nome"], "Código SICRO": e["codigo"],
                            "Produção por hora": e["producao_h"], "Unidade": e["unidade"],
                            "Ritmo de 1 equipe (m/dia)": round(e["ritmo"], 1),
                            "Equipes": e["equipes"], "Espera depois (dias)": e["espera"]}
                           for e in etapas])
buf = io.BytesIO()
with pd.ExcelWriter(buf, engine="openpyxl") as xw:
    resumo_obra.to_excel(xw, sheet_name="Resumo", index=False)
    tab_etapas.to_excel(xw, sheet_name="Etapas", index=False)
    tab.drop(columns=["_ini", "_fim"]).to_excel(xw, sheet_name="Cronograma", index=False)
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
               "de pista (m², m³ ou t por m, conforme largura, espessura e densidade).")
    st.dataframe(pd.DataFrame([{"Etapa": e["nome"], "P (por h)": f"{br(e['producao_h'], 2)} {e['unidade']}",
                                "q (por m)": f"{br(e['servico_por_m'], 3)} {e['unidade']}",
                                "r (m/dia)": round(e["ritmo"])} for e in etapas]), hide_index=True)

    st.markdown("**2. Cronograma em fluxo** — a rodovia é dividida em trechos de comprimento "
                f"L = {br(lib, 0)} m. A etapa j começa no trecho s quando a etapa anterior terminou "
                "esse trecho (mais a espera) **e** a própria equipe ficou livre:")
    st.latex(r"S_{j,s} = \max\left(F_{j-1,s} + e_{j-1},\; F_{j,\,s-n_j}\right),\qquad "
             r"F_{j,s} = S_{j,s} + \frac{L_s}{\alpha\, r_j}")
    st.latex(r"T(\alpha) = \max_{j,s} F_{j,s} + T_{desmob}")
    st.caption("n = número de equipes da etapa; e = espera (cura); α = fator de produtividade "
               "(1 no cronograma normal). Essa regra é a passagem de ida do CPM aplicada à rede "
               "etapa × trecho.")

    st.markdown("**3. Bisseção — produtividade necessária para um prazo** (Ruggiero & Lopes, cap. 2)")
    st.latex(r"f(\alpha) = T(\alpha) - T_{meta} = 0")
    st.caption("T(α) é contínua e decrescente (cada caminho da rede é uma soma de termos "
               "constantes e termos L/(αr)). Se f(1) > 0 e f(b) < 0, o Teorema de Bolzano garante "
               "uma raiz única em [1, b], e a bisseção converge para ela.")
    meta_demo = st.number_input("Prazo para a demonstração (dias úteis)", min_value=1,
                                value=max(1, int(round(0.8 * T))), step=1)
    f_demo = lambda a: md.calcular(etapas, extensao, lib, mob, desmob, alfa=a)["T"] - meta_demo
    bis = mt.bissecao(f_demo, 1.0, 10.0, eps=1e-4)
    if bis["status"] != "ok":
        if f_demo(1.0) <= 0:
            st.write("Com α = 1 o prazo já é atendido: f(1) ≤ 0, não há raiz em [1, 10].")
        else:
            st.write("f(1) e f(10) têm o mesmo sinal: o prazo não é atingível nesse intervalo.")
    else:
        fp = mt.falsa_posicao(f_demo, 1.0, 10.0, eps=1e-4)
        c1, c2 = st.columns(2)
        previsto = math.ceil(math.log2((10.0 - 1.0) / 1e-4))
        c1.metric("α* (bisseção)", br(bis["raiz"], 4), f"erro ≤ {br(bis['erro_max'], 5)}",
                  delta_color="off", delta_arrow="off")
        c2.metric("Iterações da bisseção", bis["iteracoes"], f"previsto: {previsto}",
                  delta_color="off", delta_arrow="off")
        aa = np.linspace(1.0, 10.0, 120)
        figa = go.Figure(go.Scatter(x=aa, y=[f_demo(a) for a in aa], mode="lines", name="f(α)"))
        figa.add_hline(y=0, line_color="#868e96")
        figa.add_trace(go.Scatter(x=[bis["raiz"]], y=[0], mode="markers", name="raiz",
                                  marker=dict(size=11, color="#c92a2a", symbol="x")))
        figa.update_layout(showlegend=False)
        figa.update_xaxes(title="α (fator de produtividade)")
        figa.update_yaxes(title="f(α) (dias úteis)")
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

    st.markdown("**4. Quadrados mínimos (acompanhamento)** — no passo 7, o ritmo real de uma "
                "etapa é a inclinação da reta ajustada aos levantamentos de campo (Ruggiero & Lopes, "
                "cap. 6); a nova previsão usa esse ritmo a partir do que já foi feito.")
    st.markdown("**5. Hipóteses**")
    st.markdown("- Produções do SICRO supõem trabalho contínuo e material sempre disponível.\n"
                "- Não conta feriados nem dias de chuva (use as horas produtivas por dia para descontar).\n"
                "- Ritmo constante ao longo da obra; trechos de mesmo comprimento.\n"
                "- Terraplenagem representada pela compactação do aterro (volume do projeto).\n"
                "- O cronograma é o planejado; o executado entra pelo levantamento de campo (passo 7).")

st.caption(f"Produções de referência: {FONTE_SICRO}. Resultado é estimativa de planejamento, "
           "não substitui o projeto executivo.")
