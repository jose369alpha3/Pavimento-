# Cronograma de Pavimentação

Aplicativo web (Python + Streamlit) que monta o cronograma de uma obra de pavimentação
rodoviária em **produção por trechos** ("trem de pavimentação") e mostra, para qualquer dia,
onde cada equipe deve estar. Projeto da disciplina de Cálculo Numérico (UFMT).

## Como usar
0. Tipo de pavimento: flexível (asfalto) ou rígido (concreto com fôrmas deslizantes, DNIT 049/2013-ES).
1. Dados da obra: extensão, data de início, dias de trabalho, desconto de chuva, feriados (opcional)
   e, se houver, o prazo.
2. Equipes de cada etapa, com botões − e + (as equipes de uma etapa trabalham juntas, na mesma
   frente, até o máximo por frente). Em "O que cada etapa faz": o que entra, o que não entra e a
   norma DNIT vigente de cada serviço.
3. O resultado aparece abaixo: data de término (e a do cenário pessimista), etapa que segura a obra, situação num dia
   escolhido, gráfico de avanço, cronograma por etapa e planilha Excel.
4. Acompanhamento: informe o levantamento de campo e veja a nova previsão de término.
5. Baixar e salvar: planilha Excel (abre na aba Avanço, com gráfico de disco da obra e barras
   de cada etapa) e o link da obra, que guarda os dados preenchidos para abrir de novo ou mandar
   pelo WhatsApp.
6. Em "Premissas e fontes": ritmo de cada etapa, larguras, fontes e hipóteses. A dedução
   matemática e a validação ficam em `MODELAGEM.md` e `testes.py`.

## Modelo matemático
- Ritmo de cada equipe (m/dia) = produção do SICRO por hora × horas por dia ÷ serviço por metro,
  com a largura de cada etapa (pista, plataforma com acostamentos ou largura de limpeza) e as
  espessuras do projeto de pavimento.
- Cronograma: S(j,s) = max(F(j−1,s) + espera, F(j, s − 1)); F = S + comprimento/(equipes × ritmo).
- Limite de fornecimento: a etapa rende min(equipes × ritmo, fornecimento).
- Aterro: volume por km estimado pela seção (1000 × % em aterro × (plataforma × altura + talude ×
  altura²)) e corrigido por trecho, onde informado; o trecho entra como fator na duração.
- Pavimento rígido: placas em m³ de concreto, juntas em metros de corte por metro de rodovia
  (pista ÷ espaçamento + juntas longitudinais), placas só com 1 dia de sub-base pronta à frente.
- Cenário pessimista: o mesmo cálculo com o ritmo das equipes × rendimento (padrão 90%).
- Calendário com chuva: cada dia vale 1 − (dias de chuva do mês ÷ dias do mês), com as normais
  do INMET para Cuiabá. Feriados ligados por padrão (nacionais, Sexta-feira Santa, Cuiabá ou Várzea Grande,
  Carnaval), com a Páscoa calculada pelo algoritmo de Meeus/Jones/Butcher.
- Prazo: mais equipes (respeitando o fornecimento e o máximo por frente), hora extra calculada por bisseção
  (Ruggiero & Lopes, cap. 2; menor α com T(α) ≤ prazo, limite de 2 h/dia da CLT) e sábados;
  comparação com o método da Posição Falsa.
- Quadrados mínimos (cap. 6), com as equações normais resolvidas por Eliminação de Gauss
  (cap. 3), para medir o ritmo real a partir dos levantamentos de campo e refazer a previsão.

## Referência de produção
Composições do SICRO/DNIT (produção da equipe por hora). Ver `referencias.py`.

## Arquivos
- `app.py` – tela
- `modelo.py` – cálculo do cronograma, calendário e situação
- `metodos.py` – bisseção e posição falsa (independentes da obra)
- `referencias.py` – etapas, códigos e produções do SICRO, premissas
- `testes.py` – testes com resultado conhecido, incluindo antes × depois (`python testes.py`)
- `MODELAGEM.md` – modelo matemático, método numérico e validação
- `MUDANCAS.md` – o que mudou em cada versão e por quê
- `resultado_testes.txt` – saída dos testes
