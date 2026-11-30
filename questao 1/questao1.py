#!/usr/bin/env python3
# Sistema da Questao 1 - Logica Proposicional
# Notacao: ~, &, v, ->, <->, variaveis A..Z e constantes 0/1.

import re
from itertools import product

class ErroFormula(Exception):
    pass


def tokenizar(texto):
    padrao = re.compile(r"\s*(<->|->|[()~&v]|[A-Z]|[01])")
    tokens = []
    pos = 0
    while pos < len(texto):
        m = padrao.match(texto, pos)
        if not m:
            if texto[pos:].strip() == "":
                break
            raise ErroFormula(f"simbolo invalido na posicao {pos}: {texto[pos]!r}")
        tokens.append(m.group(1))
        pos = m.end()
    tokens.append("FIM")
    return tokens


class Parser:
    def __init__(self, texto):
        self.tokens = tokenizar(texto)
        self.i = 0

    def atual(self):
        return self.tokens[self.i]

    def aceitar(self, token):
        if self.atual() == token:
            self.i += 1
            return True
        return False

    def exigir(self, token):
        if not self.aceitar(token):
            raise ErroFormula(f"esperado {token!r}, encontrado {self.atual()!r}")

    def atomo(self):
        t = self.atual()
        if self.aceitar("("):
            f = self.bicond()
            self.exigir(")")
            return f
        if t in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
            self.i += 1
            return ("var", t)
        if t in ("0", "1"):
            self.i += 1
            return ("const", t == "1")
        raise ErroFormula(f"atomo inesperado: {t!r}")

    def negacao(self):
        if self.aceitar("~"):
            return ("not", self.negacao())
        return self.atomo()

    def conjuncao(self):
        f = self.negacao()
        while self.aceitar("&"):
            f = ("and", f, self.negacao())
        return f

    def disjuncao(self):
        f = self.conjuncao()
        while self.aceitar("v"):
            f = ("or", f, self.conjuncao())
        return f

    def implicacao(self):
        a = self.disjuncao()
        if self.aceitar("->"):
            return ("imp", a, self.implicacao())
        return a

    def bicond(self):
        a = self.implicacao()
        if self.aceitar("<->"):
            return ("iff", a, self.bicond())
        return a

    def analisar(self):
        f = self.bicond()
        if self.atual() != "FIM":
            raise ErroFormula(f"token inesperado: {self.atual()!r}")
        return f


def analisar(texto):
    return Parser(texto).analisar()


def imprimir(f):
    op = f[0]
    if op == "var":
        return f[1]
    if op == "const":
        return "1" if f[1] else "0"
    if op == "not":
        filho = imprimir(f[1])
        return "~" + (filho if f[1][0] in ("var", "const", "not") else f"({filho})")
    simbolos = {"and": "&", "or": "v", "imp": "->", "iff": "<->"}
    return f"({imprimir(f[1])} {simbolos[op]} {imprimir(f[2])})"


def variaveis(f):
    if f[0] == "var":
        return {f[1]}
    if f[0] in ("const",):
        return set()
    if f[0] == "not":
        return variaveis(f[1])
    return variaveis(f[1]) | variaveis(f[2])


def avaliar(f, valores):
    op = f[0]
    if op == "var":
        return valores[f[1]]
    if op == "const":
        return f[1]
    if op == "not":
        return not avaliar(f[1], valores)
    a, b = avaliar(f[1], valores), avaliar(f[2], valores)
    if op == "and":
        return a and b
    if op == "or":
        return a or b
    if op == "imp":
        return (not a) or b
    return a == b


def val_or(f, neg=False, passos=None):
    """Elimina -> e <-> e aplica De Morgan, produzindo forma normal negativa."""
    op = f[0]
    if op == "const":
        return ("const", f[1] ^ neg)
    if op == "var":
        return ("not", f) if neg else f
    if op == "not":
        if passos is not None:
            if f[1][0] == "not":
                passos.append("(9) Dupla negacao: ~~P = P")
            elif f[1][0] in ("and", "or"):
                passos.append("(10) Lei de De Morgan para negar uma conjuncao/disjuncao")
            elif f[1][0] == "const":
                passos.append("Negacao de constantes: ~1 = 0 e ~0 = 1")
        return val_or(f[1], not neg, passos)
    if op == "imp":
        if passos is not None:
            passos.append("(2) Implicacao: P -> Q = ~P v Q")
        convertido = ("or", ("not", f[1]), f[2])
        return val_or(convertido, neg, passos)
    if op == "iff":
        if passos is not None:
            passos.append("(1) Bicondicional: P <-> Q = (P -> Q) & (Q -> P)")
        convertido = ("and", ("imp", f[1], f[2]), ("imp", f[2], f[1]))
        return val_or(convertido, neg, passos)

    novo_op = op
    if neg:
        novo_op = "or" if op == "and" else "and"
        if passos is not None:
            passos.append("(10) De Morgan: ~(P & Q) = ~P v ~Q; ~(P v Q) = ~P & ~Q")
    return (novo_op, val_or(f[1], neg, passos), val_or(f[2], neg, passos))


def literal(f):
    if f[0] == "var":
        return (f[1], True)
    if f[0] == "not" and f[1][0] == "var":
        return (f[1][1], False)
    return None


def simplificar_clausulas(clausulas):
    """Remove clausulas tautologicas, duplicadas e subsumidas."""
    limpas = []
    for c in clausulas:
        if any((v, not sinal) in c for v, sinal in c):
            continue
        if c not in limpas:
            limpas.append(c)
    resultado = []
    for c in limpas:
        if not any(d < c for d in limpas):
            resultado.append(c)
    return resultado


def para_fnc(f, passos=None):
    lit = literal(f)
    if lit is not None:
        return [frozenset([lit])]
    if f[0] == "const":
        return [] if f[1] else [frozenset()]
    if f[0] == "and":
        return simplificar_clausulas(para_fnc(f[1], passos) + para_fnc(f[2], passos))
    if f[0] == "or":
        a, b = para_fnc(f[1], passos), para_fnc(f[2], passos)
        if passos is not None and (len(a) > 1 or len(b) > 1):
            passos.append("(5b) Distributividade: P v (Q & R) = (P v Q) & (P v R)")
        if not a or not b:
            return []
        return simplificar_clausulas([x | y for x, y in product(a, b)])
    raise ErroFormula("falha interna ao gerar FNC")


def para_fnd(f, passos=None):
    lit = literal(f)
    if lit is not None:
        return [frozenset([lit])]
    if f[0] == "const":
        return [frozenset()] if f[1] else []
    if f[0] == "or":
        return simplificar_termos(para_fnd(f[1], passos) + para_fnd(f[2], passos))
    if f[0] == "and":
        a, b = para_fnd(f[1], passos), para_fnd(f[2], passos)
        if passos is not None and (len(a) > 1 or len(b) > 1):
            passos.append("(5a) Distributividade: P & (Q v R) = (P & Q) v (P & R)")
        if not a or not b:
            return []
        return simplificar_termos([x | y for x, y in product(a, b)])
    raise ErroFormula("falha interna ao gerar FND")


def simplificar_termos(termos):
    limpos = []
    for t in termos:
        if any((v, not sinal) in t for v, sinal in t):
            continue
        if t not in limpos:
            limpos.append(t)
    resultado = []
    for t in limpos:
        if not any(d < t for d in limpos):
            resultado.append(t)
    return resultado


def texto_literal(lit):
    v, positivo = lit
    return v if positivo else "~" + v


def texto_normal(partes, modo):
    """Converte lista de clausulas (FNC) ou termos (FND) em sentenca."""
    if modo == "FNC":
        if not partes:
            return "1"
        if any(not p for p in partes):
            return "0"
        return " & ".join(
            "(" + " v ".join(texto_literal(x) for x in sorted(p, key=lambda z: (z[0], not z[1]))) + ")"
            for p in partes
        )
    if not partes:
        return "0"
    if any(not p for p in partes):
        return "1"
    return " v ".join(
        "(" + " & ".join(texto_literal(x) for x in sorted(p, key=lambda z: (z[0], not z[1]))) + ")"
        for p in partes
    )


def tabela_equivalencia(a, b):
    vars_ = sorted(variaveis(a) | variaveis(b))
    print(" | ".join(vars_ + ["S1", "S2"]))
    print("-" * (4 * len(vars_) + 13))
    iguais = True
    for bits in product([True, False], repeat=len(vars_)):
        valores = dict(zip(vars_, bits))
        ra, rb = avaliar(a, valores), avaliar(b, valores)
        iguais = iguais and (ra == rb)
        linha = ["V" if x else "F" for x in bits]
        linha += ["V" if ra else "F", "V" if rb else "F"]
        print(" | ".join(linha))
    return iguais


def equivalente_algebrico(a, b):
    bicondicional = ("iff", a, b)
    passos = []
    nnf = val_or(bicondicional, passos=passos)
    fnc = para_fnc(nnf, passos)
    tautologia = (len(fnc) == 0)
    print("Verificacao algebrica de (S1 <-> S2):")
    for p in passos:
        print(" -", p)
    print(" - Forma normal negativa:", imprimir(nnf))
    print(" - FNC do bicondicional:", texto_normal(fnc, "FNC"))
    if tautologia:
        print(" - (8) Complementacao: P v ~P = 1; todas as clausulas foram eliminadas.")
    else:
        print(" - (8) Complementacao: existe clausula sem um par P e ~P; ela pode ser falsa.")
    print(" - O bicondicional", "e uma tautologia." if tautologia else "nao e uma tautologia.")
    return tautologia


def mostrar_forma(f, modo):
    passos = []
    nnf = val_or(f, passos=passos)
    partes = para_fnc(nnf, passos) if modo == "FNC" else para_fnd(nnf, passos)
    print("Sentenca original:", imprimir(f))
    print("Etapa 1 - eliminacao de implicacao/bicondicional e negacoes:")
    for p in passos:
        print(" -", p)
    print("Forma normal negativa:", imprimir(nnf))
    print(f"{modo} equivalente:", texto_normal(partes, modo))
    return partes


def dpll(clausulas, atribuicoes=None):
    """DPLL com propagacao unitária, literais puros e ramificacao."""
    valores = dict(atribuicoes or {})

    def simplificar(cs, vals):
        novo = []
        for c in cs:
            if any(vals.get(v) == sinal for v, sinal in c):
                continue
            restante = frozenset((v, s) for v, s in c if v not in vals)
            if not restante:
                return None
            novo.append(restante)
        return novo

    def resolver(cs, vals):
        while True:
            cs = simplificar(cs, vals)
            if cs is None:
                return None
            if not cs:
                return vals

            unidades = [next(iter(c)) for c in cs if len(c) == 1]
            if unidades:
                for v, s in unidades:
                    if v in vals and vals[v] != s:
                        return None
                    vals[v] = s
                continue

            polaridades = {}
            for c in cs:
                for v, s in c:
                    polaridades.setdefault(v, set()).add(s)
            puros = [(v, next(iter(s))) for v, s in polaridades.items() if len(s) == 1]
            if puros:
                for v, s in puros:
                    vals[v] = s
                continue
            break

        variavel = next(iter(cs[0]))[0]
        for valor in (True, False):
            tentativa = resolver(cs, {**vals, variavel: valor})
            if tentativa is not None:
                return tentativa
        return None

    return resolver(clausulas, valores)


def executar():
    print("SISTEMA DE LOGICA PROPOSICIONAL - QUESTAO 1")
    print("Notacao: ~  &  v  ->  <->  | Variaveis: A..Z | Constantes: 0 e 1")
    while True:
        print("\n1) Equivalencia (algebrica e tabela-verdade)")
        print("2) Gerar Forma Normal Conjuntiva (FNC)")
        print("3) Gerar Forma Normal Disjuntiva (FND)")
        print("4) Satisfatibilidade (DPLL usando a FNC)")
        print("0) Sair")
        opcao = input("Opcao: ").strip()
        if opcao == "0":
            print("Encerrando.")
            break
        try:
            if opcao == "1":
                a = analisar(input("Sentenca 1: "))
                b = analisar(input("Sentenca 2: "))
                print("\n=== Metodo algebrico ===")
                alg = equivalente_algebrico(a, b)
                print("\n=== Tabela-verdade ===")
                tv = tabela_equivalencia(a, b)
                print("\nConclusao algebrica:", "EQUIVALENTES" if alg else "NAO EQUIVALENTES")
                print("Conclusao pela tabela-verdade:", "EQUIVALENTES" if tv else "NAO EQUIVALENTES")
            elif opcao == "2":
                f = analisar(input("Sentenca: "))
                mostrar_forma(f, "FNC")
            elif opcao == "3":
                f = analisar(input("Sentenca: "))
                mostrar_forma(f, "FND")
            elif opcao == "4":
                f = analisar(input("Sentenca: "))
                fnc = para_fnc(val_or(f))
                print("FNC utilizada:", texto_normal(fnc, "FNC"))
                resultado = dpll(fnc)
                if resultado is None:
                    print("Resultado: INSATISFATIVEL.")
                else:
                    print("Resultado: SATISFATIVEL.")
                    if resultado:
                        print("Interpretacao encontrada:")
                        for v in sorted(variaveis(f)):
                            print(f"  {v} = {'V' if resultado.get(v, False) else 'F'}")
            else:
                print("Opcao invalida.")
        except (ErroFormula, RecursionError) as erro:
            print("Erro:", erro)


if __name__ == "__main__":
    executar()
