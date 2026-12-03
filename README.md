# Cronograma de Pavimentação

Aplicativo web (Python + Streamlit) que monta o cronograma de uma obra de pavimentação
rodoviária em **produção por trechos** ("trem de pavimentação") e mostra, para qualquer dia,
onde cada equipe deve estar. Projeto da disciplina de Cálculo Numérico (UFMT).

## Como usar
1. Dados da obra: extensão, data de início, dias de trabalho e, se houver, o prazo.
2. Equipes de cada etapa.
3. O resultado aparece abaixo: data de término, etapa que segura a obra, situação num dia
   escolhido, gráfico de avanço, cronograma por etapa e planilha Excel.
4. Acompanhamento: informe o levantamento de campo e veja a nova previsão de término.

## Modelo matemático
- Ritmo de cada equipe (m/dia) = produção do SICRO por hora × horas por dia ÷ serviço por metro.
- Cronograma: S(j,s) = max(F(j−1,s) + espera, F(j, s − equipes)); F = S + comprimento/ritmo.
- Bisseção (Ruggiero & Lopes, cap. 2) para achar o fator de produtividade α tal que
  T(α) = prazo; comparação com o método da Posição Falsa.
- Quadrados mínimos (cap. 6), com as equações normais resolvidas por Eliminação de Gauss
  (cap. 3), para medir o ritmo real a partir dos levantamentos de campo e refazer a previsão.

## Referência de produção
Composições do SICRO/DNIT (produção da equipe por hora). Ver `referencias.py`.

## Arquivos
- `app.py` – tela
- `modelo.py` – cálculo do cronograma, calendário e situação
- `metodos.py` – bisseção e posição falsa (independentes da obra)
- `referencias.py` – etapas, códigos e produções do SICRO, premissas
- `testes.py` – testes com resultado conhecido (`python testes.py`)
- `MODELAGEM.md` – modelo matemático, método numérico e validação
- `resultado_testes.txt` – saída dos testes
