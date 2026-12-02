"""
metodos.py - Métodos numéricos independentes da obra.

Referência: RUGGIERO, M. A. G.; LOPES, V. L. R. Cálculo Numérico:
aspectos teóricos e computacionais. 2. ed. Makron Books, 1996. Cap. 2.

As funções recebem qualquer função f(x) e um intervalo [a, b]. Elas não
sabem nada de rodovias: podem ser testadas com funções conhecidas.
"""


def bissecao(f, a, b, eps=1e-4, max_iter=100):
    """Método da Bissecção (seção 2.3.2-I).

    Exige f(a) e f(b) com sinais opostos (Teorema de Bolzano).
    Para quando (b - a) < eps. Raiz = ponto médio; erro <= (b - a)/2.
    """
    fa, fb = f(a), f(b)
    if fa * fb > 0:
        return {"status": "sem_troca_de_sinal", "fa": fa, "fb": fb, "tabela": []}
    tabela = []
    k = 0
    while (b - a) >= eps and k < max_iter:
        k += 1
        m = (a + b) / 2
        fm = f(m)
        tabela.append({"k": k, "a": a, "b": b, "x (meio)": m, "f(x)": fm, "b - a": b - a})
        if fm == 0:
            a = b = m
            break
        if fa * fm < 0:
            b, fb = m, fm
        else:
            a, fa = m, fm
    return {"status": "ok", "raiz": (a + b) / 2, "erro_max": (b - a) / 2,
            "iteracoes": k, "tabela": tabela}


def falsa_posicao(f, a, b, eps=1e-4, max_iter=1000):
    """Método da Posição Falsa (seção 2.3.2-II), para comparação.

    x = (a f(b) - b f(a)) / (f(b) - f(a)). Para quando |f(x)| < eps
    (um dos extremos costuma ficar fixo, por isso b - a não serve de critério).
    """
    fa, fb = f(a), f(b)
    if fa * fb > 0:
        return {"status": "sem_troca_de_sinal", "tabela": []}
    tabela = []
    x = a
    for k in range(1, max_iter + 1):
        x = (a * fb - b * fa) / (fb - fa)
        fx = f(x)
        tabela.append({"k": k, "a": a, "b": b, "x": x, "f(x)": fx})
        if abs(fx) < eps:
            return {"status": "ok", "raiz": x, "iteracoes": k, "tabela": tabela}
        if fa * fx < 0:
            b, fb = x, fx
        else:
            a, fa = x, fx
    return {"status": "max_iter", "raiz": x, "iteracoes": max_iter, "tabela": tabela}
