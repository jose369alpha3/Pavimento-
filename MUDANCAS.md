# Mudanças da versão 3.3

| O que mudou | Onde | Por quê |
|---|---|---|
| **Pavimento rígido:** seletor Flexível × Rígido. No rígido, as etapas são limpeza, aterro, regularização, sub-base, placas de concreto (SICRO 4011533), juntas com serragem e selagem (SICRO 4011537) e sinalização | `referencias.py: ETAPAS_RIGIDO, TIPOS`, `app.py` | Pedido do Júnior. Placa de 22 cm, juntas a cada 5 m e 7 dias de cura são **valores de referência**, editáveis; os do projeto entram em ⚙️ Ajustes |
| Avisos da DNIT 049/2013-ES: serragem que não acompanha as placas (corte entre 6 e 12 h), usina abaixo de 90 m³/h, vibroacabadora abaixo de 0,7 m/min | `app.py` | São as regras da norma que mexem com tempo. Com a referência, 1 vibroacabadora faz 647 m/dia e cada equipe de serragem 138 m/dia: o padrão já vem com 5 equipes de serragem |
| Placas só começam com 1 dia de sub-base pronta à frente | `modelo.py: folga_em_trechos` | Alimentação contínua da vibroacabadora (DNIT 049/2013-ES) |
| **Aterro estimado pela seção:** altura média, % da extensão em aterro e talude, no lugar do volume fixo de 3.000 m³/km | `modelo.py: aterro_por_km_secao`, `app.py` | O volume fixo não dizia de onde vinha. O padrão (0,75 m; 50%; 1,5:1; pista de 7 m) dá 3.047 m³/km |
| **Aterro por trecho:** tabela opcional (do km, até o km, m³ por km) | `modelo.py: fatores_por_trecho`, `app.py` | O aterro varia ao longo da rodovia; onde for diferente, o trecho corrige. Vai no link da obra |
| **Cenário pessimista:** término com as equipes rendendo 90% do SICRO (editável) | `app.py`, planilha (aba Resumo) | Dá uma faixa de prazo em vez de uma data só. O fornecimento não muda no cenário |
| Material da camada (BGS, solo-brita, etc.) **ficou fora** | — | Mudaria o app de cronograma para dimensionamento. A produção e a espera de cada etapa já são editáveis na tabela do SICRO |

**Correção do deploy (11/12):** o Streamlit Cloud atualiza os arquivos do GitHub sem reiniciar o
Python, e os módulos já importados (`referencias`, `modelo`, `metodos`) ficavam na versão antiga na
memória. Era essa a causa do `ImportError` de `URL_APP` (07:40) e de `ETAPAS_RIGIDO` (08:33): os
arquivos certos estavam no GitHub nas duas vezes. O `app.py` agora recarrega os três quando algum
arquivo muda no disco (reproduzido e testado localmente com o observador de arquivos desligado).

**Números padrão mudam pouco:** o aterro passou de 3.000 para 3.047 m³/km, o que soma 0,35 dia de
trabalho na obra de exemplo (33,95 → 34,30). Testes 35 a 41 cobrem a versão 3.3 (78 conferências).

# Mudanças da versão 3.2

| O que mudou | Onde | Por quê |
|---|---|---|
| **Link da obra:** os campos dos passos 1 e 2 e dos ajustes do engenheiro ficam no endereço da página; as tabelas de produção, fornecimento, espera e chuva entram no link quando são alteradas | `app.py` (`bind="query-params"`, `lista_do_link`), `referencias.py: URL_APP` | Antes, ao recarregar a página, tudo voltava ao padrão. Agora dá para salvar nos favoritos ou mandar pelo WhatsApp. A data de início vai sempre no link |
| **Aba "Avanço" no Excel:** tabela por etapa (peso, planejado, campo), gráfico de disco do avanço da obra e barras do avanço de cada etapa | `app.py: aba_avanco` | Pedido para o relatório. O disco mostra só concluído × a executar; as etapas vão em barras, porque os percentuais delas não somam 100% e não cabem num disco |
| Seção "8. Baixar e salvar" | `app.py` | Junta a planilha e o link |

Avanço da obra = média dos avanços das etapas, ponderada pelos dias de trabalho que cada etapa
leva para fazer a rodovia inteira (o app não tem custos). Usa o levantamento de campo, se houver;
senão, o planejado para hoje.

# Mudanças da versão 3.1

Motivo: depois da apresentação, a tela fica só com o que é aplicável na obra. A matemática
continua rodando por trás (bisseção na hora extra, quadrados mínimos no ritmo real) e documentada
em `MODELAGEM.md` e `testes.py`.

| O que mudou | Onde | Por quê |
|---|---|---|
| Saiu a demonstração da bisseção (gráfico f(α), tabela de iterações, Posição Falsa) | `app.py` | Servia à banca, não à obra |
| Saíram as equações dos quadrados mínimos no acompanhamento | `app.py` | Idem; o ritmo real continua sendo calculado |
| "Como o app calcula" virou "Premissas e fontes", sem fórmulas | `app.py` | Quem usa precisa saber de onde vêm os números, não a dedução |
| Feriados ligados por padrão (Cuiabá + Carnaval) | `app.py` | É o caso real; pode ser desligado |
| Tabela de levantamentos começa vazia | `app.py` | Os valores de exemplo podiam ser confundidos com medição |
| **Correção:** levantamento feito durante a mobilização adiantava o término | `modelo.py: reprogramar` | O resto da mobilização era ignorado; agora o reinício nunca é antes do fim dela (teste 34) |
| "Igual ao planejado" aparecia com seta vermelha | `app.py` | Ajuste visual |

# Mudanças da versão 3

Motivo: deixar o cronograma mais parecido com a obra. Na versão 2, várias equipes de uma etapa
"pulavam" umas sobre as outras, todas as etapas usavam a largura da pista, os feriados não
entravam e o número de equipes era digitado numa tabela, ruim de usar no celular.

| O que mudou | Onde | Por quê |
|---|---|---|
| Equipes de uma etapa trabalham juntas na mesma frente: S = max(F(j−1,s) + e, F(j,s−1)), F = S + ℓ/(n r) | `modelo.py: calcular, reprogramar` | Antes a equipe k fazia os trechos k, k+n…: na limpeza, ~7 saltos por dia. Com 1 equipe por etapa nada muda |
| Máximo de equipes por frente (CBUQ, ligantes e sinalização: 2; demais: 3) | `referencias.py`, `modelo.py: frente_cheia, sugerir_equipes`, `app.py` | O botão + para no limite físico; a sugestão de equipes respeita o limite e indica abrir outra frente |
| Botões − e + no passo 2 | `app.py` | Mais fácil no celular |
| "O que cada etapa faz": o que entra, o que não entra e a norma DNIT vigente | `referencias.py: DESCRICOES`, `app.py` | Evita erro de entrada (ex.: aterro = só compactação) |
| Seção da rodovia: pista, acostamento e largura de limpeza | `modelo.py: largura_da_etapa`, `app.py` | Camadas e imprimação vão na plataforma (DNIT 151/2010-ES). Sem isso o app recomendava reforçar o aterro quando, com acostamento, a regularização empata com ele |
| Espessuras "do projeto" e premissas mostradas no resultado | `app.py` | O resultado diz com quais valores foi calculado |
| Feriados opcionais (nacionais, Sexta-feira Santa, Cuiabá ou Várzea Grande, Carnaval) | `modelo.py: pascoa, feriados, Calendario`, `referencias.py` | A versão 2 avisava que não contava feriados |
| 20 testes novos (60 no total) | `testes.py` | Inclui Páscoa em anos conhecidos e uma data de término conferida à mão |

O que **não** mudou: com 1 equipe por etapa, sem acostamento e sem feriados (o padrão), o app dá
exatamente os números das versões anteriores: 34 dias de trabalho, 69 dias úteis começando em
07/12/2026 e α* = 1,409 na bisseção. Muda só o caso com 2 ou mais equipes (ex.: aterro com 2
equipes: 24,90 → 24,62 dias), por decisão de modelo.

# Mudanças da versão 2

Motivo: na versão 1, "+1 equipe" reduzia o prazo sem limite, como se sempre houvesse material,
transporte e equipamento; a chuva não entrava no calendário; e a opção de acelerar era um "+X% de
produção" sem ligação com uma decisão real da obra.

| O que mudou | Onde | Por quê |
|---|---|---|
| Limite de fornecimento por etapa: P = min(n r, R), com R = C·H/q | `modelo.py`, `app.py` (Ajustes do engenheiro) | Mais equipes não aceleram se a usina, a frota ou a jazida não acompanham |
| Gargalo e sugestão de equipes consideram o limite | `modelo.py: gargalo, sugerir_equipes` | Se o gargalo está travado pelo fornecimento, o app diz isso em vez de sugerir equipe |
| Calendário com chuva (normais do INMET, Cuiabá) | `modelo.py: Calendario`, `referencias.py` | A mesma obra leva 69 dias úteis começando em dezembro e 38 começando em maio |
| Opção 2 em horas extras, com o limite de 2 h/dia da CLT | `app.py` | Resposta prática: "1,6 h extra por dia", e não "+20% de produção" |
| Opção 3: trabalhar aos sábados | `app.py` | Alavanca real da obra, calculada direto no calendário |
| Bisseção devolve o menor α que cumpre o prazo (não para em f = 0) | `metodos.py` | Correta mesmo se f tiver trechos planos (raiz não única) |
| 18 testes novos, incluindo antes × depois | `testes.py` | Sem limite e sem chuva, os resultados da versão 1 se repetem exatamente |
| Textos: "frente de serviço" no lugar de "equipe" nas sugestões | `app.py` | Deixa claro que cada frente precisa de equipamento, material e transporte |

O que **não** mudou: o modelo do cronograma, o ritmo pelo SICRO, os quadrados mínimos e a
reprogramação pelo levantamento. Com o desconto de chuva desligado e sem limite de fornecimento,
o app dá os mesmos números da versão 1 (testes 15 e 16).
