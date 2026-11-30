from itertools import product
import re

# Sistema de apoio à Questão 2 - Lógica Proposicional
# Conectivos: ~, &, v, ->, <->
# Regras de dedução natural: MP, MT, SH, SD, introdução e eliminação de &.

TOKEN = re.compile(r'\s*(<->|->|[()~&v]|[A-Za-z][A-Za-z0-9_]*)')

class ErroFormula(Exception):
    pass

def tokenizar(texto):
    tokens = []
    pos = 0
    while pos < len(texto):
        m = TOKEN.match(texto, pos)
        if not m:
            if texto[pos:].strip() == "":
                break
            raise ErroFormula("Símbolo inválido próximo de: " + texto[pos:pos+12])
        tokens.append(m.group(1))
        pos = m.end()
    return tokens

class Parser:
    def __init__(self, texto):
        self.tokens = tokenizar(texto)
        self.i = 0

    def atual(self):
        return self.tokens[self.i] if self.i < len(self.tokens) else None

    def aceitar(self, token):
        if self.atual() == token:
            self.i += 1
            return True
        return False

    def exigir(self, token):
        if not self.aceitar(token):
            raise ErroFormula("Esperado '" + token + "'.")

    def bicondicional(self):
        x = self.implicacao()
        while self.aceitar("<->"):
            x = ("<->", x, self.implicacao())
        return x

    def implicacao(self):
        x = self.disjuncao()
        if self.aceitar("->"):
            x = ("->", x, self.implicacao())
        return x

    def disjuncao(self):
        x = self.conjuncao()
        while self.aceitar("v"):
            x = ("v", x, self.conjuncao())
        return x

    def conjuncao(self):
        x = self.negacao()
        while self.aceitar("&"):
            x = ("&", x, self.negacao())
        return x

    def negacao(self):
        if self.aceitar("~"):
            return ("~", self.negacao())
        if self.aceitar("("):
            x = self.bicondicional()
            self.exigir(")")
            return x
        t = self.atual()
        if t is None or t in (")", "&", "v", "->", "<->"):
            raise ErroFormula("Era esperada uma proposição ou uma fórmula entre parênteses.")
        self.i += 1
        if t in ("0", "1"):
            return ("const", t == "1")
        return ("var", t)

    def analisar(self):
        if not self.tokens:
            raise ErroFormula("A fórmula está vazia.")
        x = self.bicondicional()
        if self.atual() is not None:
            raise ErroFormula("Trecho inesperado: " + self.atual())
        return x

def analisar(texto):
    return Parser(texto).analisar()

def mostrar(f):
    op = f[0]
    if op == "var":
        return f[1]
    if op == "const":
        return "1" if f[1] else "0"
    if op == "~":
        parte = mostrar(f[1])
        return "~" + (parte if f[1][0] in ("var", "const", "~") else "(" + parte + ")")
    return "(" + mostrar(f[1]) + " " + op + " " + mostrar(f[2]) + ")"

def variaveis(f):
    if f[0] == "var":
        return {f[1]}
    if f[0] in ("const",):
        return set()
    if f[0] == "~":
        return variaveis(f[1])
    return variaveis(f[1]) | variaveis(f[2])

def avaliar(f, valores):
    op = f[0]
    if op == "var":
        return valores[f[1]]
    if op == "const":
        return f[1]
    if op == "~":
        return not avaliar(f[1], valores)
    a = avaliar(f[1], valores)
    b = avaliar(f[2], valores)
    if op == "&":
        return a and b
    if op == "v":
        return a or b
    if op == "->":
        return (not a) or b
    if op == "<->":
        return a == b

def ler_argumento():
    print("\nInforme as premissas em linguagem simbolica.")
    print("Use ~ para negacao, & para conjuncao, v para disjuncao e -> para implicacao.")
    n = int(input("Quantidade de premissas: "))
    premissas = []
    for i in range(n):
        premissas.append(analisar(input("Premissa " + str(i+1) + ": ")))
    conclusao = analisar(input("Conclusao: "))
    return premissas, conclusao

def normalizar_texto(texto):
    texto = texto.lower().strip()
    texto = re.sub(r'[.!?;]+$', '', texto)
    texto = re.sub(r'\s+', ' ', texto)
    return texto


def separar_conector(texto, conector):
    """Separa por um conectivo somente quando ele aparece fora de parenteses."""
    profundidade = 0
    padrao = re.compile(r'\s+' + re.escape(conector) + r'\s+')
    for m in padrao.finditer(texto):
        antes = texto[:m.start()]
        profundidade = antes.count('(') - antes.count(')')
        if profundidade == 0:
            return texto[:m.start()].strip(), texto[m.end():].strip()
    return None


def traduzir_frase(texto, atomos, referentes):
    """Tradutor por regras para construcoes comuns da logica proposicional.

    Nao e um tradutor irrestrito de portugues: reconhece conectivos e estruturas
    explicitamente implementados e interrompe quando nao consegue interpretar.
    """
    original = texto
    t = normalizar_texto(texto)
    t = re.sub(r'^(que|logo,? |portanto,? )', '', t).strip()
    t = t.strip('() ')

    if not t:
        raise ErroFormula('Foi encontrada uma parte vazia no argumento.')

    # Bicondicional
    for marcador in (' se e somente se ', ' sse '):
        partes = separar_conector(t, marcador.strip())
        if partes:
            return ('<->', traduzir_frase(partes[0], atomos, referentes),
                    traduzir_frase(partes[1], atomos, referentes))

    # Condicional: "se A, entao B" / "caso A, B".
    m = re.match(r'^(?:se|caso)\s+(.+?),?\s+(?:então|entao|logo)\s+(.+)$', t)
    if m:
        return ('->', traduzir_frase(m.group(1), atomos, referentes),
                traduzir_frase(m.group(2), atomos, referentes))
    m = re.match(r'^(.+?)\s+somente se\s+(.+)$', t)
    if m:
        return ('->', traduzir_frase(m.group(1), atomos, referentes),
                traduzir_frase(m.group(2), atomos, referentes))
    m = re.match(r'^(.+?)\s+se\s+(.+)$', t)
    if m and not t.startswith('se '):
        return ('->', traduzir_frase(m.group(2), atomos, referentes),
                traduzir_frase(m.group(1), atomos, referentes))

    # Conjuncao e disjuncao. "mas" funciona como conjuncao.
    for conectivo, op in ((' e ', '&'), (' mas ', '&'), (' ou ', 'v')):
        partes = separar_conector(t, conectivo.strip())
        if partes:
            return (op, traduzir_frase(partes[0], atomos, referentes),
                    traduzir_frase(partes[1], atomos, referentes))

    # Negacao explicita no inicio.
    if t.startswith('não ') or t.startswith('nao '):
        return ('~', traduzir_frase(t.split(' ', 1)[1], atomos, referentes))
    if t.startswith('nunca '):
        return ('~', traduzir_frase(t[6:], atomos, referentes))

    # Negacao depois do sujeito: "Fulano nao e culpado".
    m = re.match(r'^(fulano|beltrano|ciclano|ele|ela|joão|joao|maria)\s+não\s+(.+)$', t)
    if m:
        sujeito, predicado = m.groups()
        if sujeito in ('ele', 'ela') and sujeito in referentes:
            sujeito = referentes[sujeito]
        return ('~', traduzir_frase(sujeito + ' ' + predicado, atomos, referentes))

    # Resolucao simples de pronome para o ultimo nome proprio conhecido.
    m = re.match(r'^(fulano|beltrano|ciclano|joao|maria)\b', t)
    if m:
        referentes['ele'] = m.group(1)
        referentes['ela'] = m.group(1)
    else:
        for pronome in ('ele ', 'ela '):
            if t.startswith(pronome) and pronome.strip() in referentes:
                t = referentes[pronome.strip()] + ' ' + t[len(pronome):]
                break

    # Proposicao atomica: mesma frase recebe sempre a mesma letra.
    import unicodedata
    chave = ''.join(c for c in unicodedata.normalize('NFD', t) if unicodedata.category(c) != 'Mn')
    chave = re.sub(r'\s+', ' ', chave).strip()
    if chave not in atomos:
        letra = chr(ord('P') + len(atomos)) if len(atomos) < 11 else 'P' + str(len(atomos)-10)
        atomos[chave] = letra
    return ('var', atomos[chave])


def traduzir():
    print("\nTRADUCAO AUTOMATICA DO ARGUMENTO")
    print("Digite o argumento em portugues. O programa tentara identificar os conectivos.")
    print("Estruturas reconhecidas: se...entao, somente se, se e somente se, nao, e, mas, ou.")
    n = int(input("Quantidade de premissas: "))
    if n < 0:
        raise ValueError("A quantidade de premissas nao pode ser negativa.")

    premissas_pt = []
    for i in range(n):
        premissas_pt.append(input("Premissa " + str(i+1) + " em portugues: ").strip())
    conclusao_pt = input("Conclusao em portugues: ").strip()

    atomos = {}
    referentes = {}
    premissas = [traduzir_frase(frase, atomos, referentes) for frase in premissas_pt]
    conclusao = traduzir_frase(conclusao_pt, atomos, referentes)

    print("\nPROPOSICOES SIMPLES IDENTIFICADAS")
    for frase, letra in atomos.items():
        print(letra + " = " + frase)

    print("\nARGUMENTO TRADUZIDO")
    for i, (frase, formula) in enumerate(zip(premissas_pt, premissas), 1):
        print("Premissa " + str(i) + " em portugues: " + frase)
        print("Premissa " + str(i) + " em simbolos: " + mostrar(formula))
    print("Conclusao em portugues: " + conclusao_pt)
    print("Conclusao em simbolos: " + mostrar(conclusao))
    print("\nObservacao: a traducao automatica usa regras de linguagem implementadas no programa.")
    print("Frases ambiguas ou fora das estruturas reconhecidas podem exigir ampliacao do tradutor.")

def deducao_natural(premissas, conclusao, limite=5000):
    conhecidos = {}
    ordem = []
    def adicionar(f, justificativa):
        if f not in conhecidos and len(ordem) < limite:
            conhecidos[f] = justificativa
            ordem.append(f)
            return True
        return False

    for i, p in enumerate(premissas, 1):
        adicionar(p, "Premissa " + str(i))

    # A introducao de & so e necessaria para formulas que possam ser
    # a conclusao ou antecedente de uma implicacao usada na demonstracao.
    conjuncoes_uteis = set()
    def coletar_subformulas(f):
        conjuncoes_uteis.add(f)
        if f[0] == "~":
            coletar_subformulas(f[1])
        elif f[0] not in ("var", "const"):
            coletar_subformulas(f[1])
            coletar_subformulas(f[2])
    coletar_subformulas(conclusao)
    for p in premissas:
        if p[0] == "->":
            coletar_subformulas(p[1])

    mudou = True
    while mudou and len(ordem) < limite and conclusao not in conhecidos:
        mudou = False
        atuais = list(ordem)

        # Eliminacao da conjuncao
        for f in atuais:
            if f[0] == "&":
                mudou |= adicionar(f[1], "Elim & de " + mostrar(f))
                mudou |= adicionar(f[2], "Elim & de " + mostrar(f))

        atuais = list(ordem)
        # MP, MT e SH
        implicacoes = [f for f in atuais if f[0] == "->"]
        for imp in implicacoes:
            a, b = imp[1], imp[2]
            if a in conhecidos:
                mudou |= adicionar(b, "MP: " + mostrar(imp) + " e " + mostrar(a))
            neg_b = ("~", b)
            if neg_b in conhecidos:
                mudou |= adicionar(("~", a), "MT: " + mostrar(imp) + " e " + mostrar(neg_b))
        for primeira in implicacoes:
            for segunda in implicacoes:
                if primeira[2] == segunda[1]:
                    nova = ("->", primeira[1], segunda[2])
                    mudou |= adicionar(nova, "SH: " + mostrar(primeira) + " e " + mostrar(segunda))

        atuais = list(ordem)
        # SD: P v Q, ~P gera Q; ou ~Q gera P
        for f in atuais:
            if f[0] == "v":
                esquerda, direita = f[1], f[2]
                if ("~", esquerda) in conhecidos:
                    mudou |= adicionar(direita, "SD: " + mostrar(f) + " e " + mostrar(("~", esquerda)))
                if ("~", direita) in conhecidos:
                    mudou |= adicionar(esquerda, "SD: " + mostrar(f) + " e " + mostrar(("~", direita)))

        atuais = list(ordem)
        # Introducao da conjuncao
        for i in range(len(atuais)):
            for j in range(i+1, len(atuais)):
                candidata = ("&", atuais[i], atuais[j])
                if candidata in conjuncoes_uteis:
                    mudou |= adicionar(candidata,
                                       "Intro &: " + mostrar(atuais[i]) + " e " + mostrar(atuais[j]))
                if conclusao in conhecidos:
                    break
            if conclusao in conhecidos:
                break

    print("\nDEMONSTRACAO POR DEDUCAO NATURAL")
    for i, f in enumerate(ordem, 1):
        print(str(i) + ". " + mostrar(f) + "    [" + conhecidos[f] + "]")
    if conclusao in conhecidos:
        print("\nARGUMENTO DEMONSTRAVEL pelas seis regras.")
        return True
    print("\nNao foi encontrada demonstracao usando apenas as seis regras informadas.")
    print("Isso nao prova, por si so, que o argumento seja semanticamente invalido.")
    if len(ordem) >= limite:
        print("A busca atingiu o limite de formulas derivadas.")
    return False

def consequencia_logica(premissas, conclusao):
    todas = set()
    for p in premissas:
        todas |= variaveis(p)
    todas |= variaveis(conclusao)
    nomes = sorted(todas)
    linhas = list(product([False, True], repeat=len(nomes)))

    # Teorema 1: (premissas em conjuncao) -> conclusao deve ser tautologia.
    t1 = True
    # Teorema 2: premissas em conjuncao com negacao da conclusao deve ser contradicao.
    t2 = True
    contraexemplo = None
    for bits in linhas:
        valores = dict(zip(nomes, bits))
        premissas_verdadeiras = all(avaliar(p, valores) for p in premissas)
        c = avaliar(conclusao, valores)
        formula1 = (not premissas_verdadeiras) or c
        formula2 = premissas_verdadeiras and (not c)
        if not formula1:
            t1 = False
            contraexemplo = valores
        if formula2:
            t2 = False
            contraexemplo = valores

    print("\nCONSEQUENCIA LOGICA")
    conj = " & ".join(mostrar(p) for p in premissas) if premissas else "1"
    formula1 = "(" + conj + ") -> " + mostrar(conclusao)
    formula2 = "(" + conj + ") & ~(" + mostrar(conclusao) + ")"
    print("Teorema 1: " + formula1)
    print("Resultado: " + ("TAUTOLOGIA" if t1 else "NAO E TAUTOLOGIA"))
    print("\nTeorema 2: " + formula2)
    print("Resultado: " + ("CONTRADICAO" if t2 else "NAO E CONTRADICAO"))
    valido = t1 and t2
    print("\nConclusao: argumento " + ("VALIDO" if valido else "INVALIDO") + ".")
    if not valido and contraexemplo is not None:
        print("Interpretacao que refuta a validade:")
        for v in nomes:
            print(v + " = " + ("V" if contraexemplo[v] else "F"))
    return valido

def menu():
    print("\nSISTEMA DE LOGICA PROPOSICIONAL - QUESTAO 2")
    print("1) Traduzir argumento da linguagem natural para simbolica")
    print("2) Verificar validade por deducao natural (seis regras)")
    print("3) Verificar consequencia logica (Teoremas 1 e 2)")
    print("0) Sair")

def executar():
    while True:
        menu()
        opcao = input("Opcao: ").strip()
        try:
            if opcao == "1":
                traduzir()
            elif opcao == "2":
                p, c = ler_argumento()
                deducao_natural(p, c)
            elif opcao == "3":
                p, c = ler_argumento()
                consequencia_logica(p, c)
            elif opcao == "0":
                print("Encerrando.")
                break
            else:
                print("Opcao invalida.")
        except (ErroFormula, ValueError, KeyError) as erro:
            print("Erro:", erro)

if __name__ == "__main__":
    executar()
