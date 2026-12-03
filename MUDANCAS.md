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
