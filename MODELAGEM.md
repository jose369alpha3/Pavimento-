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
4. quanto a produtividade precisa aumentar para cumprir um prazo dado;
5. a nova previsão a partir do levantamento de campo, com o ritmo real medido.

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
| e_j | Espera depois da etapa j (cura, liberação) | dia útil | premissa |
| S_js, F_js | Início e fim da etapa j no trecho s | dia útil | calculado |
| α | Fator multiplicador da produtividade | – | bisseção |

## 3. Ritmo de cada equipe (`modelo.py: ritmo_m_dia`)

$$r_j = \frac{P_j \, H}{q_j}$$

com q_j = B (área), B·h (volume), B·h·ρ (massa), V_aterro/1000 (aterro) ou a área de pintura por
metro (sinalização). B = largura da pista, h = espessura, ρ = densidade.

Exemplo: CBUQ com P = 99,60 t/h, H = 8 h, B = 7 m, h = 0,05 m e ρ = 2,4 t/m³ dá
r = 99,6 × 8 / (7 × 0,05 × 2,4) ≈ 949 m/dia.

## 4. Modelo do cronograma (`modelo.py: calcular`)

A rodovia é dividida em trechos de comprimento ℓ. A etapa j começa no trecho s no mais tarde de
dois instantes: (a) a etapa anterior terminou esse trecho e passou a espera; (b) a própria equipe
ficou livre. Com n_j equipes, a equipe que faz o trecho s é a mesma que fez o trecho s − n_j.

$$S_{j,s} = \max\left(F_{j-1,s} + e_{j-1},\; F_{j,\,s-n_j}\right), \qquad F_{j,s} = S_{j,s} + \frac{\ell_s}{\alpha\, r_j}$$

$$T(\alpha) = \max_{j,s} F_{j,s} + T_{desmob}$$

Essa recorrência é a passagem de ida do método do caminho crítico (CPM) aplicada à rede
"etapa × trecho": cada tarefa começa quando todas as suas predecessoras terminam.

**Etapa que limita o prazo** (`modelo.py: gargalo`): a de menor capacidade r_j · n_j. Em obras
longas, o trem anda no passo dela.

**Situação num dia** (`modelo.py: situacao`): dentro de cada trecho o avanço é interpolado
linearmente entre S_js e F_js; a soma dá os km concluídos de cada etapa até aquele dia.

**Calendário** (`modelo.py: data_do_tempo`): o dia útil n cobre o intervalo (n − 1, n]; os dias
de folga (domingo, ou sábado e domingo) são pulados.

## 5. Método numérico: bisseção (`metodos.py: bissecao`)

Pergunta: qual fator α de produtividade faz a obra terminar exatamente no prazo T_meta?

$$f(\alpha) = T(\alpha) - T_{meta} = 0$$

**Por que existe uma única raiz.** Cada caminho da rede tem duração da forma c + d/α, com c ≥ 0
(mobilização, esperas, desmobilização) e d > 0 (trabalho). T(α) é o máximo dessas funções, logo é
contínua e estritamente decrescente. Se f(1) > 0 (prazo não atendido no ritmo normal) e
f(b) < 0, o Teorema de Bolzano garante uma raiz em [1, b], e ela é única.

**Por que usar um método numérico.** Em uma cadeia simples, T(α) = c + d/α tem solução fechada
α* = d/(T_meta − c). Na rede completa, o caminho que define o máximo muda conforme α, e não há
fórmula única: seria preciso enumerar os caminhos.

**Algoritmo** (Ruggiero & Lopes, seção 2.3.2): a cada passo, m = (a + b)/2; se f(a)·f(m) < 0,
b ← m; senão, a ← m. Parada: b − a < ε = 10⁻⁴. Número de iterações conhecido antes de começar:

$$k \ge \log_2\frac{b - a}{\varepsilon} = \log_2\frac{10 - 1}{10^{-4}} \approx 16{,}5 \;\Rightarrow\; k = 17$$

**Comparação com a Posição Falsa** (`metodos.py: falsa_posicao`, seção 2.3.2): converge sem
número de iterações garantido. Como T(α) é convexa, um dos extremos do intervalo pode ficar
parado; no teste com a cadeia simples ela precisou de 272 iterações contra 29 da bisseção (para
tolerâncias mais apertadas). No exemplo padrão do app, ela foi mais rápida (12 contra 17). A
escolha da bisseção se apoia na garantia de convergência e no número de passos previsível.

## 6. Acompanhamento: quadrados mínimos (`metodos.py: minimos_quadrados_reta`, `modelo.py: reprogramar`)

No levantamento de campo, o encarregado informa os km concluídos de cada etapa. O app compara com
o planejado para aquela data e refaz a previsão: o que já foi feito fica pronto no instante do
levantamento t₀, e o que falta é programado pela mesma regra da seção 4, começando em t₀.

Com dois ou mais levantamentos de uma etapa (pontos tᵢ, kᵢ: dia útil e km concluídos), o ritmo
real é a inclinação b da reta k ≈ a + b·t que minimiza a soma dos quadrados dos resíduos
(Ruggiero & Lopes, cap. 6). As equações normais

$$\begin{bmatrix} n & \sum t_i \\ \sum t_i & \sum t_i^2 \end{bmatrix}\begin{bmatrix} a \\ b \end{bmatrix} = \begin{bmatrix} \sum k_i \\ \sum t_i k_i \end{bmatrix}$$

são resolvidas por Eliminação de Gauss com pivoteamento parcial (cap. 3). O ritmo real, 1000·b
m/dia, pode substituir o ritmo do SICRO daquela etapa na nova previsão. O R² indica o quanto os
pontos se alinham.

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

## 8. Hipóteses e limitações

- As produções do SICRO supõem trabalho contínuo, com material sempre disponível. O ajuste
  "horas produtivas por dia" desconta esperas reais.
- Feriados e chuva não entram no calendário.
- Ritmo constante ao longo da obra; a terraplenagem é representada pela compactação do aterro.
- O cronograma é o **planejado**. O executado entra pelo levantamento de campo (seção 6), que
  refaz a previsão; o app não recebe dados automaticamente da obra.

## 9. Referências

- RUGGIERO, M. A. G.; LOPES, V. L. R. *Cálculo Numérico: aspectos teóricos e computacionais*.
  2. ed. São Paulo: Makron Books, 1996. Cap. 2 (zeros de funções), cap. 3 (sistemas lineares)
  e cap. 6 (quadrados mínimos).
- DNIT. SICRO – Sistema de Custos Referenciais de Obras: composições 5501700, 5502978, 4011209,
  4011227, 4011276, 4011351, 4011353, 4011463 e 5213400 (base SP, 04/2026 e 07/2026).
- DNIT 144/2014-ES. Pavimentação – Imprimação com ligante asfáltico – Especificação de serviço.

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
