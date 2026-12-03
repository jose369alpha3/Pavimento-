# Cronograma de Pavimentação

Aplicativo web (Python + Streamlit) que monta o cronograma de uma obra de pavimentação
rodoviária em **produção por trechos** ("trem de pavimentação") e mostra, para qualquer dia,
onde cada equipe deve estar. Projeto da disciplina de Cálculo Numérico (UFMT).

## Como usar
1. Dados da obra: extensão, data de início, dias de trabalho, desconto de chuva e, se houver, o prazo.
2. Equipes de cada etapa.
3. O resultado aparece abaixo: data de término, etapa que segura a obra, situação num dia
   escolhido, gráfico de avanço, cronograma por etapa e planilha Excel.
4. Acompanhamento: informe o levantamento de campo e veja a nova previsão de término.

## Modelo matemático
- Ritmo de cada equipe (m/dia) = produção do SICRO por hora × horas por dia ÷ serviço por metro.
- Cronograma: S(j,s) = max(F(j−1,s) + espera, F(j, s − equipes)); F = S + comprimento/ritmo.
- Limite de fornecimento: a etapa rende min(equipes × ritmo, fornecimento).
- Calendário com chuva: cada dia vale 1 − (dias de chuva do mês ÷ dias do mês), com as normais
  do INMET para Cuiabá.
- Prazo: mais frentes (respeitando o fornecimento), hora extra calculada por bisseção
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
- `MUDANCAS.md` – o que mudou da versão 1 para a 2 e por quê
- `resultado_testes.txt` – saída dos testes
