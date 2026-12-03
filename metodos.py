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

    Invariante: f(a) tem sempre o sinal original de f(a), e f(b) tem o sinal
    oposto OU vale zero. Por isso, se f(x) = 0 o método não para: continua
    andando para a esquerda. Quando f é monótona, ele converge para a MENOR
    raiz, mesmo que f tenha um trecho plano em zero (raiz não única).
    'b_final' é o extremo com f(b) do lado oposto (ou zero): no prazo da obra,
    é um alfa que com certeza cumpre o prazo, a menos de eps do menor possível.
    """
    fa, fb = f(a), f(b)
    if fa == 0:
        return {"status": "ok", "raiz": a, "b_final": a, "erro_max": 0.0, "iteracoes": 0,
                "tabela": []}
    if fa * fb > 0:
        return {"status": "sem_troca_de_sinal", "fa": fa, "fb": fb, "tabela": []}
    tabela = []
    k = 0
    while (b - a) >= eps and k < max_iter:
        k += 1
        m = (a + b) / 2
        fm = f(m)
        tabela.append({"k": k, "a": a, "b": b, "x (meio)": m, "f(x)": fm, "b - a": b - a})
        if fm == 0 or fa * fm < 0:
            b, fb = m, fm
        else:
            a, fa = m, fm
    return {"status": "ok", "raiz": (a + b) / 2, "b_final": b, "erro_max": (b - a) / 2,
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


def gauss_pivoteamento(A, b):
    """Eliminação de Gauss com pivoteamento parcial (Ruggiero & Lopes, seção 3.2).
    Resolve A x = b."""
    n = len(b)
    M = [list(map(float, A[i])) + [float(b[i])] for i in range(n)]
    for k in range(n - 1):
        p = max(range(k, n), key=lambda i: abs(M[i][k]))
        if abs(M[p][k]) < 1e-14:
            raise ValueError("Sistema sem solução única (pivô nulo).")
        M[k], M[p] = M[p], M[k]
        for i in range(k + 1, n):
            m = M[i][k] / M[k][k]
            for c in range(k, n + 1):
                M[i][c] -= m * M[k][c]
    if abs(M[n - 1][n - 1]) < 1e-14:
        raise ValueError("Sistema sem solução única (pivô nulo).")
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = (M[i][n] - sum(M[i][c] * x[c] for c in range(i + 1, n))) / M[i][i]
    return x


def minimos_quadrados_reta(x, y):
    """Quadrados mínimos, caso discreto (Ruggiero & Lopes, seção 6.2): y ≈ a + b x.

    Equações normais:  [ n    Σx  ] [a]   [ Σy  ]
                       [ Σx   Σx² ] [b] = [ Σxy ]
    resolvidas por Eliminação de Gauss. Retorna a, b, R² e resíduos."""
    n = len(x)
    if n < 2:
        raise ValueError("São necessários pelo menos 2 pontos.")
    sx, sy = sum(x), sum(y)
    sxx = sum(v * v for v in x)
    sxy = sum(u * v for u, v in zip(x, y))
    a, b = gauss_pivoteamento([[n, sx], [sx, sxx]], [sy, sxy])
    media = sy / n
    sq_res = sum((yi - (a + b * xi)) ** 2 for xi, yi in zip(x, y))
    sq_tot = sum((yi - media) ** 2 for yi in y)
    r2 = 1 - sq_res / sq_tot if sq_tot > 0 else float("nan")
    return {"a": a, "b": b, "r2": r2, "A": [[n, sx], [sx, sxx]], "rhs": [sy, sxy]}
