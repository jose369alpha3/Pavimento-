"""
referencias.py - Etapas da obra e produções de referência do SICRO (DNIT).

A "produção da equipe" do SICRO é dada POR HORA, na unidade de medição do
serviço (m², m³ ou t). Os valores abaixo foram transcritos das composições
do SICRO publicadas em orcamentor.com (base SP, 04/2026 e 07/2026).
Antes de uso oficial, conferir no relatório analítico do SICRO/DNIT do
estado e mês desejados.

medida -> como a produção vira metros de rodovia:
    "area"   : m² / largura
    "volume" : m³ / (largura x espessura)
    "massa"  : t  / (largura x espessura x densidade)
    "aterro" : m³ / (volume de aterro por metro de rodovia)
    "junta"  : m de junta / (metros de junta por metro de rodovia) - pavimento rígido
    "faixa"  : m² / (área de pintura por metro de rodovia)

largura -> em que largura a etapa trabalha (versão 3):
    "pista"      : só a pista (pintura de ligação, CBUQ)
    "plataforma" : pista + 2 acostamentos (regularização, sub-base, base, imprimação).
                   DNIT 151/2010-ES: as camadas do acostamento são executadas junto
                   com as camadas da pista.
    "limpeza"    : largura de limpeza do projeto (0 = igual à plataforma)

max_frente -> quantas equipes cabem juntas na mesma frente (trecho de 250 m).
    Critério de campo do app, NÃO é norma: CBUQ e ligantes = 1 equipe por faixa
    (pista de 2 faixas); demais etapas = até 3 equipes no mesmo trecho.
"""

FONTE_SICRO = ("SICRO/DNIT - composições de custo (produção da equipe por hora), "
               "base SP 04/2026 e 07/2026, consultadas em orcamentor.com")

ETAPAS = [
    {"chave": "limpeza", "nome": "Limpeza", "codigo": "5501700",
     "servico": "Desmatamento, destocamento e limpeza de área com árvores de diâmetro até 0,15 m",
     "producao_h": 1532.91, "unidade": "m²", "medida": "area", "espessura": None, "espera": 0.0,
     "largura": "limpeza", "max_frente": 3},
    {"chave": "aterro", "nome": "Aterro", "codigo": "5502978",
     "servico": "Compactação de aterros a 100% do Proctor normal",
     "producao_h": 168.20, "unidade": "m³", "medida": "aterro", "espessura": None, "espera": 0.0,
     "largura": "pista", "max_frente": 3},
    {"chave": "subleito", "nome": "Regularização", "codigo": "4011209",
     "servico": "Regularização do subleito - 100% Proctor intermediário",
     "producao_h": 672.80, "unidade": "m²", "medida": "area", "espessura": None, "espera": 0.0,
     "largura": "plataforma", "max_frente": 3},
    {"chave": "subbase", "nome": "Sub-base", "codigo": "4011227",
     "servico": "Sub-base de solo estabilizado granulometricamente sem mistura com material "
                "de jazida - 100% Proctor intermediário",
     "producao_h": 134.56, "unidade": "m³", "medida": "volume", "espessura": "h_subbase",
     "espera": 0.0,
     "largura": "plataforma", "max_frente": 3},
    {"chave": "base", "nome": "Base", "codigo": "4011276",
     "servico": "Base ou sub-base de brita graduada com brita comercial - 100% Proctor modificado",
     "producao_h": 113.18, "unidade": "m³", "medida": "volume", "espessura": "h_base",
     "espera": 0.0,
     "largura": "plataforma", "max_frente": 3},
    {"chave": "imprimacao", "nome": "Imprimação", "codigo": "4011351",
     "servico": "Imprimação com asfalto diluído",
     "producao_h": 1125.00, "unidade": "m²", "medida": "area", "espessura": None, "espera": 2.0,
     "largura": "plataforma", "max_frente": 2},
    {"chave": "ligacao", "nome": "Pintura de ligação", "codigo": "4011353",
     "servico": "Pintura de ligação",
     "producao_h": 1500.00, "unidade": "m²", "medida": "area", "espessura": None, "espera": 0.0,
     "largura": "pista", "max_frente": 2},
    {"chave": "cbuq", "nome": "Revestimento (CBUQ)", "codigo": "4011463",
     "servico": "Concreto asfáltico - faixa C-12,5 - areia e brita comerciais",
     "producao_h": 99.60, "unidade": "t", "medida": "massa", "espessura": "h_revest",
     "espera": 0.0,
     "largura": "pista", "max_frente": 2},
    {"chave": "sinalizacao", "nome": "Sinalização", "codigo": "5213400",
     "servico": "Pintura de faixa com tinta acrílica - espessura de 0,4 mm",
     "producao_h": 177.07, "unidade": "m²", "medida": "faixa", "espessura": None, "espera": 0.0,
     "largura": "pista", "max_frente": 2},
]

# Premissas de geometria e operação (valores típicos, editáveis no app)
PREMISSAS = {
    "largura": 7.0,            # m - pista simples, 2 faixas de 3,5 m
    "acostamento": 0.0,        # m de cada lado (do projeto; ex.: classe II = 2,50 m).
                               #   0 mantém os números das versões anteriores
    "largura_limpeza": 0.0,    # m - do projeto (plataforma + taludes); 0 = igual à plataforma
    "h_subbase": 0.15,         # m
    "h_base": 0.15,            # m
    "h_revest": 0.05,          # m
    "densidade": 2.4,          # t/m³ - massa específica da mistura compactada (do projeto)
    "aterro_por_km": 3000.0,   # m³/km - volume de aterro usado pelos testes e pelo modelo.
                               #   No app (versão 3.3) ele é estimado pela seção abaixo.
    "altura_aterro": 0.75,     # m - altura média do aterro (do perfil do projeto)
    "frac_aterro": 0.50,       # fração da extensão em aterro (o resto é corte ou terreno natural)
    "talude_aterro": 1.5,      # talude do aterro: 1,5 m na horizontal por 1 m na vertical
    "h_placa": 0.22,           # m - espessura da placa de concreto (valor de referência; vem do projeto)
    "esp_junta": 5.0,          # m - espaçamento das juntas transversais (referência; vem do projeto)
    "rendimento_pessimista": 90.0,  # % da produção do SICRO no cenário pessimista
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


# -----------------------------------------------------------------------------
# Feriados (versão 3). Conferidos em dez/2026.
# Nacionais: Lei 662/1949 (1/1, 21/4, 1/5, 7/9, 2/11, 15/11, 25/12),
# Lei 6.802/1980 (12/10) e Lei 14.759/2023 (20/11). A Sexta-feira Santa
# (Páscoa - 2) é feriado religioso municipal (Lei 9.093/1995), adotado em
# Cuiabá e Várzea Grande; o app a conta junto com os nacionais.
# Municipais: Cuiabá - 8/4 (fundação), Corpus Christi (Páscoa + 60) e 8/12
# (Nossa Senhora da Conceição), conforme decreto municipal de feriados de 2026;
# Várzea Grande - 15/5 (aniversário). Carnaval é ponto facultativo (opcional).
# -----------------------------------------------------------------------------
FERIADOS_NACIONAIS = [
    (1, 1, "Confraternização Universal"), (4, 21, "Tiradentes"), (5, 1, "Dia do Trabalho"),
    (9, 7, "Independência"), (10, 12, "Nossa Senhora Aparecida"), (11, 2, "Finados"),
    (11, 15, "Proclamação da República"), (11, 20, "Consciência Negra"), (12, 25, "Natal"),
]
FERIADOS_MUNICIPAIS = {
    "Cuiabá": [(4, 8), ("pascoa", 60), (12, 8)],
    "Várzea Grande": [(5, 15)],
}
MUNICIPIOS = ["Cuiabá", "Várzea Grande", "Outro (só nacionais)"]

# -----------------------------------------------------------------------------
# O que cada etapa faz (versão 3) - texto do app e normas DNIT vigentes,
# conferidas no site do IPR/DNIT em dez/2026 (edição mais recente encontrada).
# -----------------------------------------------------------------------------
DESCRICOES = {
    "limpeza": ("Desmatamento, destocamento e limpeza da faixa da obra (árvores de até 0,15 m de "
                "diâmetro). Largura: a de limpeza do projeto.",
                "Não entra: árvores maiores e bota-fora distante.",
                "DNIT 104/2009-ES (Terraplenagem – Serviços preliminares)"),
    "aterro": ("Espalhar, acertar a umidade e compactar o aterro a 100% do Proctor normal. Quantidade: "
               "volume de aterro do projeto (m³ por km).",
               "Não entra: escavação, carga e transporte do material. Eles entram pelo fornecimento "
               "máximo (ajustes do engenheiro).",
               "DNIT 108/2009-ES (Terraplenagem – Aterros; versão corrigida em 2025)"),
    "subleito": ("Acerto e compactação da camada final do subleito a 100% do Proctor intermediário. "
                 "Largura: plataforma (pista + acostamentos).",
                 "Não entra: troca de solo ou reforço do subleito.",
                 "DNIT 137/2010-ES (Regularização do subleito)"),
    "subbase": ("Camada de solo estabilizado granulometricamente, sem mistura com material de jazida, "
                "compactada a 100% do Proctor intermediário. Largura: plataforma.",
                "Não entra: escavação e transporte do solo da jazida (fornecimento máximo).",
                "DNIT 139/2010-ES (Sub-base estabilizada granulometricamente)"),
    "base": ("Camada de brita graduada com brita comercial, compactada a 100% do Proctor modificado. "
             "Largura: plataforma.",
             "Não entra: transporte da brita até a pista (fornecimento máximo).",
             "DNIT 141/2022-ES (Base estabilizada granulometricamente). Para brita graduada, confira a "
             "especificação adotada no projeto."),
    "imprimacao": ("Aplicação de asfalto diluído sobre a base pronta, para dar coesão e impermeabilizar. "
                   "Largura: plataforma. Espera padrão de 2 dias (cura) antes da camada seguinte: "
                   "premissa do app, confirme no projeto.",
                   "",
                   "DNIT 144/2014-ES (Imprimação com ligante asfáltico)"),
    "ligacao": ("Aplicação de ligante asfáltico para colar a camada asfáltica na de baixo. Usada entre "
                "camadas asfálticas ou quando o projeto pede. Largura: pista.",
                "",
                "DNIT 145/2012-ES (Pintura de ligação com ligante asfáltico)"),
    "cbuq": ("Concreto asfáltico usinado a quente, espalhado pela vibroacabadora e compactado. "
             "Largura: pista. Revestimento em duas camadas: digite a espessura total.",
             "Não entra: a usina. A capacidade dela (t/h) entra como fornecimento máximo.",
             "DNIT 031/2024-ES (Concreto asfáltico)"),
    "sinalizacao": ("Pintura das faixas de bordo e de eixo com tinta acrílica (0,4 mm).",
                    "",
                    "DNIT 100/2018-ES (Sinalização horizontal)"),
}

# Endereço público do app: só é usado se o navegador não informar o endereço da página.
URL_APP = "https://controlepavimento.streamlit.app"


# -----------------------------------------------------------------------------
# Pavimento rígido (versão 3.3): concreto simples com fôrmas deslizantes.
# DNIT 049/2013-ES. Valores de referência, a confirmar no projeto e no SICRO oficial
# do estado: composições 4011533 (124,50 m³/h) e 4011537 (41,50 m/h), base SP 2026.
# As quatro primeiras etapas são as mesmas do flexível. A sub-base fica a granular,
# como referência: o projeto pode pedir sub-base tratada com cimento ou CCR
# (DNIT 056/2013-ES).
# -----------------------------------------------------------------------------
ETAPAS_RIGIDO = [dict(e) for e in ETAPAS[:4]] + [
    {"chave": "placas", "nome": "Placas de concreto", "codigo": "4011533",
     "servico": "Pavimento de concreto com fôrmas deslizantes - areia e brita comerciais",
     "producao_h": 124.50, "unidade": "m³", "medida": "volume", "espessura": "h_placa",
     "espera": 0.0, "largura": "pista", "max_frente": 1, "folga_dia": True},
    {"chave": "juntas", "nome": "Juntas (serragem e selagem)", "codigo": "4011537",
     "servico": "Serragem de juntas em pavimento de concreto, limpeza e enchimento com selante a frio",
     "producao_h": 41.50, "unidade": "m", "medida": "junta", "espessura": None,
     "espera": 7.0, "largura": "pista", "max_frente": 8, "equipes_padrao": 5},
    dict(ETAPAS[-1]),
]
TIPOS = ["Flexível (asfalto)", "Rígido (concreto)"]

DESCRICOES.update({
    "placas": ("Concretagem das placas com vibroacabadora de fôrmas deslizantes, já com textura e "
               "cura química. Largura: pista. A vibroacabadora não pode parar, então as placas só "
               "começam com cerca de 1 dia de sub-base pronta à frente.",
               "Não entra: a usina de concreto (fornecimento máximo; a norma pede pelo menos 90 m³/h). "
               "A colocação das barras de transferência acompanha a vibroacabadora (cestos à frente ou "
               "inseridor automático) e não é contada à parte: premissa do app. Elas não estão na "
               "composição SICRO das placas.",
               "DNIT 049/2013-ES (Pavimento rígido com equipamento de fôrmas deslizantes)"),
    "juntas": ("Serragem das juntas, limpeza e enchimento com selante. O corte transversal é feito com "
               "o concreto entre 6 e 12 horas de idade e o longitudinal em até 24 horas: a serragem "
               "precisa render pelo menos o mesmo que as placas, em turno defasado.",
               "A espera depois desta etapa é a cura antes da sinalização (padrão 7 dias, premissa do "
               "app: a norma proíbe tráfego durante a cura, mas não fixa o prazo).",
               "DNIT 049/2013-ES, itens 5.3.9 a 5.3.11"),
})
