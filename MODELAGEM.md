# Modelagem matemática — Cronograma de Pavimentação

Projeto individual de Cálculo Numérico (UFMT). Este arquivo descreve o problema, o modelo, o
método numérico e a validação. O código que implementa cada parte está indicado entre parênteses.

## 1. Problema

Uma rodovia de extensão L é pavimentada por etapas em sequência (limpeza, aterro, regularização,
sub-base, base, imprimação, pintura de ligação, revestimento e sinalização). Cada equipe começa
assim que a anterior libera um trecho, em vez de esperar a rodovia inteira ("trem de
pavimentação"). Queremos, de forma automática:

1. a data de término da obra;
2. onde cada equipe deve estar em qualquer dia;
3. a etapa que limita o prazo;
4. quanto acelerar para cumprir um prazo dado (mais equipes, hora extra ou sábados), respeitando
   o limite de fornecimento de material e o limite legal de horas extras;
5. a nova previsão a partir do levantamento de campo, com o ritmo real medido;
6. o efeito da época do ano (dias perdidos por chuva) na data de término.

## 2. Variáveis

| Símbolo | Significado | Unidade | Origem |
|---|---|---|---|
| L | Extensão da rodovia | km | entrada |
| ℓ | Comprimento de cada trecho (distância de liberação) | m | premissa (250 m) |
| P_j | Produção da equipe da etapa j por hora | m²/h, m³/h ou t/h | SICRO/DNIT |
| H | Horas produtivas por dia | h/dia | premissa (8 h) |
| q_j | Serviço por metro de pista | m², m³ ou t por m | calculado |
| r_j | Ritmo de uma equipe | m/dia | calculado |
| n_j | Número de equipes da etapa j | – | entrada |
| C_j | Fornecimento máximo por hora (usina, frota, jazida) | mesma unidade de P_j | entrada (opcional) |
| R_j | Limite de fornecimento da etapa = C_j H / q_j | m/dia | calculado |
| e_j | Espera depois da etapa j (cura, liberação) | dia de trabalho | premissa |
| S_js, F_js | Início e fim da etapa j no trecho s | dia de trabalho | calculado |
| α | Fator de horas: (H + horas extras)/H | – | bisseção |
| c_m | Dias com chuva ≥ 1 mm no mês m | dia | INMET 1991-2020 |

## 3. Ritmo de cada equipe (`modelo.py: ritmo_m_dia`)

$$r_j = \frac{P_j \, H}{q_j}$$

com q_j = B_j (área), B_j·h (volume), B_j·h·ρ (massa), V_aterro/1000 (aterro) ou a área de pintura
por metro (sinalização). h = espessura do projeto de pavimento (do MeDiNa ou de outro método: o app
não dimensiona), ρ = densidade e B_j = largura em que a etapa trabalha (versão 3):

| Etapa | Largura B_j |
|---|---|
| Limpeza | largura de limpeza do projeto (plataforma + taludes; 0 = igual à plataforma) |
| Regularização, sub-base, base, imprimação | plataforma = pista + 2 acostamentos |
| Pintura de ligação, CBUQ | pista |

As camadas do acostamento são executadas junto com as da pista (DNIT 151/2010-ES). Até a versão 2,
todas as etapas usavam a largura da pista; com acostamento 0 (padrão) os números não mudam.
Com acostamento de 2,5 m de cada lado (classe II, relevo plano, DNER 1999), a regularização cai de
769 para 449 m/dia e empata com o aterro: +1 equipe no aterro passa a ganhar só 0,3 dia de trabalho
(34,8 → 34,5), contra 9,3 dias com a largura antiga (33,95 → 24,6).

Exemplo: CBUQ com P = 99,60 t/h, H = 8 h, B = 7 m, h = 0,05 m e ρ = 2,4 t/m³ dá
r = 99,6 × 8 / (7 × 0,05 × 2,4) ≈ 949 m/dia.

**Limite de fornecimento** (`modelo.py: ritmo_equipe, capacidade`). Mais equipes só aumentam o
ritmo se houver material e transporte. Com fornecimento máximo C_j por hora (ex.: CBUQ: capacidade
da usina em t/h), o limite da etapa é R_j = C_j H / q_j e

$$P_{etapa} = \min(n_j\, r_j,\; R_j), \qquad r_{equipe} = \min(r_j,\; R_j / n_j)$$

Hipótese: as n_j equipes dividem o fornecimento igualmente. Sem C_j informado, não há limite.
Exemplo (sem chuva): +1 equipe no aterro reduz o prazo de 34 para 24,6 dias de trabalho; com
fornecimento de aterro de 200 m³/h (R = 533 m/dia), a redução é só para 30,4, e o aterro continua
sendo o gargalo, agora travado pelo fornecimento.

## 4. Modelo do cronograma (`modelo.py: calcular`)

A rodovia é dividida em trechos de comprimento ℓ. A etapa j começa no trecho s no mais tarde de
dois instantes: (a) a etapa anterior terminou esse trecho e passou a espera; (b) a própria etapa
terminou o trecho anterior. As n_j equipes da etapa trabalham **juntas, na mesma frente**, e
avançam trecho a trecho na ordem da rodovia:

$$S_{j,s} = \max\left(F_{j-1,s} + e_{j-1},\; F_{j,\,s-1}\right), \qquad F_{j,s} = S_{j,s} + \frac{\ell_s}{\alpha\, \min(n_j\, r_j,\, R_j)}$$

**Mudança da versão 3.** Até a versão 2, a equipe k fazia os trechos k, k + n, k + 2n…, ou seja,
pulava por cima das outras equipes: na limpeza (1.752 m/dia), cada equipe terminava um trecho de
250 m em cerca de 1,1 h e saltava 500 m à frente, umas 7 vezes por dia. Isso não acontece em obra.
Com as equipes juntas, o prazo praticamente não muda (o ritmo total da etapa é o mesmo, n r), e
fica até um pouco menor, porque o primeiro trecho termina mais cedo e libera a etapa seguinte antes
(aterro com 2 equipes: 24,90 → 24,62 dias). A alternativa de dividir a rodovia em lotes, uma equipe
por lote, foi simulada e descartada: com números de equipes diferentes entre as etapas ela atrasa
(29,3 dias no mesmo caso), porque a etapa seguinte fica presa no ritmo de uma só equipe na primeira
metade.

**Máximo de equipes por frente** (`referencias.py: max_frente`). O botão + para em 2 equipes no
CBUQ, nos ligantes e na sinalização (uma por faixa, pista de 2 faixas) e em 3 nas demais etapas.
É critério de campo do app, não norma. Se a etapa gargalo já está no máximo, a sugestão de equipes
para e indica abrir outra frente de obra, hora extra ou sábados.

$$T(\alpha) = \max_{j,s} F_{j,s} + T_{desmob}$$

Essa recorrência é a passagem de ida do método do caminho crítico (CPM) aplicada à rede
"etapa × trecho": cada tarefa começa quando todas as suas predecessoras terminam.

**Etapa que limita o prazo** (`modelo.py: gargalo`): a de menor capacidade min(n_j r_j, R_j). Em
obras longas, o trem anda no passo dela. Se ela já está no limite de fornecimento, o app não
sugere mais equipes: indica que é preciso aumentar o fornecimento.

**Situação num dia** (`modelo.py: situacao`): dentro de cada trecho o avanço é interpolado
linearmente entre S_js e F_js; a soma dá os km concluídos de cada etapa até aquele dia.

**Calendário com chuva** (`modelo.py: Calendario`). Os tempos S, F e T estão em dias de trabalho
efetivo. Cada dia de trabalho d do calendário vale

$$w(d) = 1 - \frac{c_{m(d)}}{D_{m(d)}}$$

dias efetivos, em que c_m é o número médio de dias com chuva ≥ 1 mm do mês e D_m o número de dias
do mês (INMET, Cuiabá, 1991-2020). Feriados (versão 3; ligados por padrão desde a 3.1) não são dias de trabalho, como o
fim de semana: nacionais (Leis 662/1949, 6.802/1980 e 14.759/2023), Sexta-feira Santa (Páscoa − 2,
feriado religioso municipal, Lei 9.093/1995), os de Cuiabá (8/4, Corpus Christi = Páscoa + 60,
8/12) ou de Várzea Grande (15/5) e, se marcado, o Carnaval (ponto facultativo). A Páscoa é
calculada pelo algoritmo de Meeus/Jones/Butcher. O dia d cobre o intervalo (A(d⁻), A(d)] do tempo efetivo, sendo
A o acumulado de w, e o término é o primeiro dia com A(d) ≥ T. Sem chuva, w = 1 e o dia útil n
cobre (n − 1, n], como na versão anterior. Exemplo: a obra padrão de 10 km leva 34 dias de
trabalho; começando em 07/12/2026 termina em 11/03/2027 (69 dias úteis); começando em 03/05/2027,
em 38 dias úteis. Com os feriados de Cuiabá e o Carnaval, o início em 07/12/2026 termina em
18/03/2027: cinco feriados caem em dia de semana no período (8/12, 25/12, 1/1 e os dois dias de
Carnaval).

**Sábados** (opção 3): o mesmo T é convertido num calendário de 6 dias por semana. Com jornada de
8 h, a semana passa a 48 h, 4 h acima das 44 h (Constituição, art. 7º, XIII), pagas como extra.

## 5. Método numérico: bisseção (`metodos.py: bissecao`)

Pergunta: quantas horas extras por dia fazem a obra terminar no prazo? Com α = (H + h)/H, a hora
extra h multiplica a produção das equipes **e** do fornecimento (a usina e os caminhões também
trabalham mais). O prazo vira T_meta = A(data do prazo), um número real: f não usa datas nem
arredonda dias, então não tem saltos artificiais.

$$f(\alpha) = T(\alpha) - T_{meta} = 0, \qquad \alpha \in [1,\; 24/H]$$

**Por que existe uma única raiz.** Cada caminho da rede tem duração da forma c + d/α, com c ≥ 0
(mobilização, esperas, desmobilização) e d > 0 (trabalho). T(α) é o máximo dessas funções, logo é
contínua e estritamente decrescente. Se f(1) > 0 (prazo não atendido no ritmo normal) e
f(b) < 0, o Teorema de Bolzano garante uma raiz em [1, b], e ela é única. Com o limite de
fornecimento por hora, o termo vira ℓ/(α min(r, R/n)): α continua dividindo tudo, e a conclusão
se mantém.

**Robustez a trechos planos.** Se f tivesse um trecho plano em zero (por exemplo, um fornecimento
que não cresce com as horas), a raiz deixaria de ser única. Por isso o problema foi definido como
o **menor** α que cumpre o prazo, α* = inf{α : f(α) ≤ 0}, que é único para f contínua e não
crescente. A bisseção mantém f(a) > 0 ≥ f(b) (quando f(m) = 0, faz b ← m em vez de parar) e
devolve b, que cumpre o prazo a menos de ε do menor valor. O teste 22 usa uma função com raízes
em todo o intervalo [2, 3] e confere que a resposta é 2.

**Existe fórmula fechada neste caso — e ela serve de validação.** Como α multiplica o ritmo de
todas as equipes (e o fornecimento), e todo caminho do início ao fim passa uma vez por cada
transição de etapa, todos os caminhos têm o mesmo termo fixo c = mobilização + Σ esperas +
desmobilização. Logo o caminho crítico não depende de α e

$$T(\alpha) = c + \frac{D}{\alpha}, \qquad D = T(1) - c \;\Rightarrow\; \alpha^* = \frac{D}{T_{meta} - c}$$

No exemplo, c = 10 e D = 23,953 dias: para T_meta = 27, α* = 23,953/17 = 1,4090, igual à bisseção.
A fórmula, porém, exige D, que sai de uma passagem pela rede (o CPM evita enumerar os cerca de
3 × 10⁸ caminhos de 9 etapas e 40 trechos), e só vale enquanto α escala todas as durações por igual.
Neste caso ela é até mais barata que a bisseção (1 avaliação de T contra 15). Se a hora
extra valer só para as equipes, com o fornecimento fixo, ou só para parte das etapas, o caminho
crítico muda com α, f ganha trechos planos e não há fórmula única. A bisseção resolve os dois casos
com a mesma função, apenas avaliando T.

**Algoritmo** (Ruggiero & Lopes, seção 2.3.2): a cada passo, m = (a + b)/2; se f(m) = 0 ou
f(a)·f(m) < 0, b ← m; senão, a ← m. Parada: b − a < ε = 10⁻⁴. Número de iterações conhecido
antes de começar (H = 8 h, intervalo [1, 3]):

$$k \ge \log_2\frac{b - a}{\varepsilon} = \log_2\frac{3 - 1}{10^{-4}} \approx 14{,}3 \;\Rightarrow\; k = 15$$

Resultado no exemplo: para 27 dias de trabalho, α* = 1,4090, ou seja, 3,3 h extras por dia, acima
do limite de 2 h da CLT (art. 59): só hora extra não resolve. Para 30 dias, α* = 1,1977: 1,6 h
extra por dia, dentro do limite.

**Comparação com a Posição Falsa** (`metodos.py: falsa_posicao`, seção 2.3.2): converge sem
número de iterações garantido. Como T(α) é convexa, um dos extremos do intervalo pode ficar
parado; no teste com a cadeia simples ela precisou de 272 iterações contra 29 da bisseção (para
tolerâncias mais apertadas). No exemplo padrão do app, ela foi mais rápida (10 contra 15, com
critério |f(x)| < 10⁻⁴). A escolha da bisseção se apoia na garantia de convergência, no número de
passos previsível e no controle do lado da raiz (b sempre cumpre o prazo).

## 6. Acompanhamento: quadrados mínimos (`metodos.py: minimos_quadrados_reta`, `modelo.py: reprogramar`)

No levantamento de campo, o encarregado informa os km concluídos de cada etapa. O app compara com
o planejado para aquela data e refaz a previsão: o que já foi feito fica pronto no instante do
levantamento t₀, e o que falta é programado pela mesma regra da seção 4, começando em t₀ (ou no
fim da mobilização, se o levantamento for feito antes dele).

Com dois ou mais levantamentos de uma etapa (pontos tᵢ, kᵢ: tempo de trabalho efetivo até a data
e km concluídos), o ritmo
real é a inclinação b da reta k ≈ a + b·t que minimiza a soma dos quadrados dos resíduos
(Ruggiero & Lopes, cap. 6). As equações normais

$$\begin{bmatrix} n & \sum t_i \\ \sum t_i & \sum t_i^2 \end{bmatrix}\begin{bmatrix} a \\ b \end{bmatrix} = \begin{bmatrix} \sum k_i \\ \sum t_i k_i \end{bmatrix}$$

são resolvidas por Eliminação de Gauss com pivoteamento parcial (cap. 3). O ritmo real, 1000·b
m/dia, pode substituir o ritmo do SICRO daquela etapa na nova previsão. O R² indica o quanto os
pontos se alinham.

**Avanço físico da obra (versão 3.2, aba Avanço do Excel).** Avanço da obra = Σ wⱼ·aⱼ, em que
aⱼ é o percentual concluído da etapa j (do levantamento ou do planejado) e wⱼ = Dⱼ/ΣD, com
Dⱼ = extensão/(ritmo da etapa) = dias de trabalho que a etapa leva para fazer a rodovia inteira.
É um peso físico, na falta de custos; com a planilha orçamentária, o usual é o peso financeiro.

## 7. Validação (`testes.py`, resultado em `resultado_testes.txt`)

| Teste | Resultado esperado |
|---|---|
| 1 etapa, 1 km a 500 m/dia, mobilização 5 e desmobilização 3 | 10 dias úteis |
| 2 etapas em sequência com espera de 2 dias | 8 dias úteis |
| 3 etapas iguais, 4 trechos (trem) | (4 + 3 − 1) × 1 = 6 dias |
| 2 equipes numa etapa isolada | metade do prazo |
| Execução em fluxo × em sequência | fluxo nunca é pior |
| Ritmo do CBUQ pelo SICRO | 948,57 m/dia |
| Bisseção em x² − 2 | √2 com erro < 10⁻⁹ |
| Bisseção no prazo de uma cadeia | igual à fórmula fechada |
| Intervalo sem troca de sinal | recusado |
| 10 dias úteis começando numa segunda | termina na sexta da semana seguinte |
| T(α) em 40 valores de α | sempre decrescente |
| Quadrados mínimos em pontos sobre uma reta | inclinação exata |
| Quadrados mínimos × numpy.polyfit | mesma reta (erro < 10⁻¹⁰) |
| Levantamento igual ao planejado | mesma data de término |
| Atraso de 1 km na etapa gargalo | previsão piora |
| **Antes × depois:** sem limite e sem chuva, prazo, bisseção [1, 10] e reprogramação | idênticos à versão 1 (erro < 10⁻¹²) |
| Antes × depois: +1 equipe no gargalo | muda por decisão de modelo (equipes juntas): 24,896 → 24,617 |
| Calendário sem chuva × contagem da versão 1 | iguais |
| Chuva de 50% em todos os meses | 10 dias de trabalho = 20 dias úteis |
| Sábados | mesmo trabalho, término antes |
| Limite de fornecimento folgado | prazo não muda |
| Limite = ritmo de 1 equipe, com 2 equipes | mesmo prazo de 1 equipe |
| Capacidade com 3 equipes e R = 400 | min(3 r, R) = 400 |
| Gargalo travado pelo fornecimento | sugestão de equipes para e indica a etapa |
| Bisseção com trecho plano (raízes em [2, 3]) | menor raiz, 2 |
| T(α) com limite, α em passos de 0,001 | sem saltos (variação < 0,05 dia) |
| Bisseção em [1, 3] | 15 iterações, como previsto; b cumpre o prazo |
| **Versão 3:** 2 equipes juntas × 1 equipe com o dobro do ritmo | mesmo prazo |
| 3 equipes em todas as etapas | cada etapa só começa um trecho depois de terminar o anterior |
| 1 equipe por etapa | mesmo prazo da versão 2 (33,953 dias) |
| Gargalo no máximo por frente | sugestão para e indica "frente" |
| Sem acostamento | ritmos idênticos aos da versão 2 |
| Acostamento 2,5 m | regularização na plataforma de 12 m; CBUQ continua em 7 m |
| Páscoa 2000, 2024, 2026 e 2027 | 23/04, 31/03, 05/04 e 28/03 |
| Sexta-feira Santa e Corpus Christi 2026; Carnaval 2027 | 03/04, 04/06; 08 e 09/02 |
| 34 dias de trabalho a partir de 07/12/2026, sem chuva | 21/01/2027 sem feriados; 25/01/2027 com Natal e Ano-Novo (conferido à mão) |
| Feriado num sábado (15/05/2027, Várzea Grande) | não muda a data |
| **Versão 3.1:** levantamento feito durante a mobilização, nada executado | mesma previsão do planejado |

## 8. Hipóteses e limitações

- As produções do SICRO supõem trabalho contínuo. O fornecimento só limita se o engenheiro
  informar a capacidade (usina, frota, jazida); as equipes dividem o fornecimento igualmente.
- As equipes de uma etapa trabalham juntas na mesma frente, sem se atrapalhar, até o máximo por
  frente (critério de campo do app). Frentes de obra separadas (lotes com todas as etapas) não
  são modeladas.
- Chuva pela **média** do mês: cada dia com chuva ≥ 1 mm é um dia perdido, para todas as etapas
  (hipótese simples: chuvas fracas que não param a obra compensam chuvas fortes que param mais de
  um dia). O SICRO (Manual de Custos, 2ª ed., vol. 04) tem um fator de dias paralisados por chuva
  por região; usá-lo no lugar da média do INMET é a melhoria natural.
- Feriados (ligados por padrão, podem ser desligados) cobrem só os nacionais, a Sexta-feira Santa e os municipais de Cuiabá e
  Várzea Grande (listas conferidas em dez/2026). Outros municípios: só os nacionais.
- Hora extra rende como hora normal, até 2 h por dia (CLT, art. 59); custa no mínimo 50% a mais
  (art. 59, § 1º).
- Ritmo constante ao longo da obra; a terraplenagem é representada pela compactação do aterro
  (escavação e transporte entram pelo limite de fornecimento).
- O cronograma é o **planejado**. O executado entra pelo levantamento de campo (seção 6), que
  refaz a previsão; o app não recebe dados automaticamente da obra.

## 9. Referências

- RUGGIERO, M. A. G.; LOPES, V. L. R. *Cálculo Numérico: aspectos teóricos e computacionais*.
  2. ed. São Paulo: Makron Books, 1996. Cap. 2 (zeros de funções), cap. 3 (sistemas lineares)
  e cap. 6 (quadrados mínimos).
- DNIT. SICRO – Sistema de Custos Referenciais de Obras: composições 5501700, 5502978, 4011209,
  4011227, 4011276, 4011351, 4011353, 4011463 e 5213400 (base SP, 04/2026 e 07/2026).
- DNIT. Especificações de serviço citadas no app (edição mais recente encontrada no IPR em dez/2026):
  104/2009 (serviços preliminares), 108/2009 (aterros; versão corrigida em 2025), 137/2010
  (regularização do subleito), 139/2010 (sub-base estabilizada granulometricamente), 141/2022 (base
  estabilizada granulometricamente), 144/2014 (imprimação), 145/2012 (pintura de ligação), 031/2024
  (concreto asfáltico), 100/2018 (sinalização horizontal) e 151/2010 (acostamentos).
- DNER. Manual de Projeto Geométrico de Rodovias Rurais. Rio de Janeiro, 1999 (largura de
  acostamento por classe).
- BRASIL. Lei 662/1949, Lei 6.802/1980, Lei 9.093/1995 e Lei 14.759/2023 (feriados). Decreto
  municipal de Cuiabá com os feriados de 2026.
- INMET. Normais Climatológicas do Brasil 1991-2020: Cuiabá, número de dias com precipitação
  ≥ 1 mm (jan 16,3; fev 15,1; mar 14,6; abr 8,1; mai 3,8; jun 1,3; jul 1,0; ago 1,8; set 4,7;
  out 9,1; nov 11,2; dez 14,2).
- BRASIL. Consolidação das Leis do Trabalho, art. 59, caput e § 1º (redação da Lei 13.467/2017).
  Constituição Federal, art. 7º, XIII.

## Ritmos resultantes com as premissas padrão (1 equipe)

| Etapa | Código SICRO | Ritmo (m/dia) |
|---|---|---|
| Limpeza | 5501700 | 1.752 |
| Aterro (3.000 m³/km) | 5502978 | 449 |
| Regularização | 4011209 | 769 |
| Sub-base (0,15 m) | 4011227 | 1.025 |
| Base (0,15 m) | 4011276 | 862 |
| Imprimação | 4011351 | 1.286 |
| Pintura de ligação | 4011353 | 1.714 |
| Revestimento CBUQ (0,05 m) | 4011463 | 949 |
| Sinalização (3 linhas de 0,10 m) | 5213400 | 4.722 |
