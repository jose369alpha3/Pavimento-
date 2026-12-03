"""
referencias.py - Etapas da obra e produções de referência do SICRO (DNIT).

A "produção da equipe" do SICRO é dada POR HORA, na unidade de medição do
serviço (m², m³ ou t). Os valores abaixo foram transcritos das composições
do SICRO publicadas em orcamentor.com (base SP, 04/2026 e 07/2026).
Antes de uso oficial, conferir no relatório analítico do SICRO/DNIT do
estado e mês desejados.

medida -> como a produção vira metros de pista:
    "area"   : m² / largura da pista
    "volume" : m³ / (largura x espessura)
    "massa"  : t  / (largura x espessura x densidade)
    "aterro" : m³ / (volume de aterro por metro de pista)
    "faixa"  : m² / (área de pintura por metro de pista)
"""

FONTE_SICRO = ("SICRO/DNIT - composições de custo (produção da equipe por hora), "
               "base SP 04/2026 e 07/2026, consultadas em orcamentor.com")

ETAPAS = [
    {"chave": "limpeza", "nome": "Limpeza", "codigo": "5501700",
     "servico": "Desmatamento, destocamento e limpeza de área com árvores de diâmetro até 0,15 m",
     "producao_h": 1532.91, "unidade": "m²", "medida": "area", "espessura": None, "espera": 0.0},
    {"chave": "aterro", "nome": "Aterro", "codigo": "5502978",
     "servico": "Compactação de aterros a 100% do Proctor normal",
     "producao_h": 168.20, "unidade": "m³", "medida": "aterro", "espessura": None, "espera": 0.0},
    {"chave": "subleito", "nome": "Regularização", "codigo": "4011209",
     "servico": "Regularização do subleito - 100% Proctor intermediário",
     "producao_h": 672.80, "unidade": "m²", "medida": "area", "espessura": None, "espera": 0.0},
    {"chave": "subbase", "nome": "Sub-base", "codigo": "4011227",
     "servico": "Sub-base de solo estabilizado granulometricamente sem mistura com material "
                "de jazida - 100% Proctor intermediário",
     "producao_h": 134.56, "unidade": "m³", "medida": "volume", "espessura": "h_subbase",
     "espera": 0.0},
    {"chave": "base", "nome": "Base", "codigo": "4011276",
     "servico": "Base ou sub-base de brita graduada com brita comercial - 100% Proctor modificado",
     "producao_h": 113.18, "unidade": "m³", "medida": "volume", "espessura": "h_base",
     "espera": 0.0},
    {"chave": "imprimacao", "nome": "Imprimação", "codigo": "4011351",
     "servico": "Imprimação com asfalto diluído",
     "producao_h": 1125.00, "unidade": "m²", "medida": "area", "espessura": None, "espera": 2.0},
    {"chave": "ligacao", "nome": "Pintura de ligação", "codigo": "4011353",
     "servico": "Pintura de ligação",
     "producao_h": 1500.00, "unidade": "m²", "medida": "area", "espessura": None, "espera": 0.0},
    {"chave": "cbuq", "nome": "Revestimento (CBUQ)", "codigo": "4011463",
     "servico": "Concreto asfáltico - faixa C-12,5 - areia e brita comerciais",
     "producao_h": 99.60, "unidade": "t", "medida": "massa", "espessura": "h_revest",
     "espera": 0.0},
    {"chave": "sinalizacao", "nome": "Sinalização", "codigo": "5213400",
     "servico": "Pintura de faixa com tinta acrílica - espessura de 0,4 mm",
     "producao_h": 177.07, "unidade": "m²", "medida": "faixa", "espessura": None, "espera": 0.0},
]

# Premissas de geometria e operação (valores típicos, editáveis no app)
PREMISSAS = {
    "largura": 7.0,            # m - pista simples, 2 faixas de 3,5 m
    "h_subbase": 0.15,         # m
    "h_base": 0.15,            # m
    "h_revest": 0.05,          # m
    "densidade": 2.4,          # t/m³ - massa específica da mistura compactada (do projeto)
    "aterro_por_km": 3000.0,   # m³/km - volume de aterro (do projeto de terraplenagem)
    "faixa_m2_por_m": 0.30,    # m²/m - 3 linhas de 0,10 m (bordos e eixo)
    "horas_dia": 8.0,          # h produtivas por dia
    "liberacao_m": 250.0,      # m liberados antes da equipe seguinte entrar
    "mobilizacao": 5.0,        # dias úteis
    "desmobilizacao": 3.0,     # dias úteis
}

# Chuva: número médio de dias com precipitação >= 1 mm em cada mês (jan a dez),
# Cuiabá, Normais Climatológicas do INMET 1991-2020. Hipótese do app: cada um
# desses dias é um dia de trabalho perdido (editável em "Ajustes do engenheiro").
CHUVA_DIAS_MES = [16.3, 15.1, 14.6, 8.1, 3.8, 1.3, 1.0, 1.8, 4.7, 9.1, 11.2, 14.2]
DIAS_NO_MES = [31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
FONTE_CHUVA = ("INMET - Normais Climatológicas do Brasil 1991-2020, Cuiabá: número médio de "
               "dias com precipitação >= 1 mm por mês")

# Hora extra: CLT, art. 59, caput - no máximo 2 horas extras por dia; § 1º - pelo menos 50% a mais
# (redação da Lei 13.467/2017). Constituição Federal, art. 7º, XIII - 8 h/dia e 44 h/semana.
HORA_EXTRA_MAX_DIA = 2.0
