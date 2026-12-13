from antlr4 import Token
from compiladorVisitor import compiladorVisitor
from compiladorParser import compiladorParser
from operator import add, sub, mul


class Caminante(compiladorVisitor):

    def __init__(self):
        super().__init__()
        self.instr = 0
        self.hojas = 0
        self.temporal = 0
        self.etiqueta = 0
        self.codigo = []

    def nuevaTemporal(self):
        self.temporal += 1
        return "t" + str(self.temporal)

    def nuevaEtiqueta(self):
        self.etiqueta += 1
        return "L" + str(self.etiqueta)

    def generar(self, instruccion):
        self.codigo.append(instruccion)

    def generarCondicion(self,ctx,verdadero,falso):

        if ctx.comparacion():
            comp = ctx.comparacion()

            izquierdo = self.visit(comp.opal(0).exp())
            derecho = self.visit(comp.opal(1).exp())
            operador = comp.getChild(1).getText()

            self.generar(f"if {izquierdo} {operador} {derecho} goto {verdadero}")
            self.generar(f"goto {falso}")
        elif ctx.AND():
            intermedia = self.nuevaEtiqueta()
            self.generarCondicion(ctx.expresionLogica(0), intermedia, falso)
            self.generar(f"{intermedia}:")
            self.generarCondicion(ctx.expresionLogica(1), verdadero, falso)
        elif ctx.OR():
            intermedia = self.nuevaEtiqueta()
            self.generarCondicion(ctx.expresionLogica(0), verdadero, intermedia)
            self.generar(f"{intermedia}:")
            self.generarCondicion(ctx.expresionLogica(1), verdadero, falso)
        else:
            self.generarCondicion(ctx.expresionLogica(0), verdadero, falso)

    def visitPrograma(self, ctx: compiladorParser.ProgramaContext):
        print("Programa procesado por el caminante")

        self.visitChildren(ctx)

        self.hojas = ctx.EOF().getSymbol().tokenIndex
        print("\nCODIGO DE TRES DIRECCIONES")
        print("=" * 60)

        for instruccion in self.codigo:
            print(instruccion)
        self.guardarCodigo("output/codigo_tres_direcciones.txt", self.codigo)

        optimizado = self.optimizar()

        self.guardarCodigo("output/codigo_tres_direcciones_optimizado.txt", optimizado)

        print("\nCodigo intermedio generado correctamente")
        print("Codigo intermedio optimizado generado correctamente")

    def visitInstruccion(self, ctx: compiladorParser.InstruccionContext):
        self.instr += 1
        return self.visitChildren(ctx)

    def visitInic(self, ctx: compiladorParser.InicContext):
        self.visitChildren(ctx)

        if ctx.ASIG():
            nombre = ctx.parentCtx.ID().getText()
            valor = ctx.opal().exp().lugar

            self.generar(f"{nombre} = {valor}")

    def visitAsignacion(self, ctx: compiladorParser.AsignacionContext):
        self.visitChildren(ctx)

        nombre = ctx.ID().getText()

        if ctx.ASIG():
            valor = ctx.opal().exp().lugar
            self.generar(f"{nombre} = {valor}")
        elif ctx.INCREMENT():
            self.generar(f"{nombre} = {nombre} + 1")
        elif ctx.DECREMENT():
            self.generar(f"{nombre} = {nombre} - 1")

    def visitTerminal(self, node):
        if node.getSymbol().type != Token.EOF:
            self.hojas += 1

        return super().visitTerminal(node)

    def printNumeroHojas(self):
        print("Cantidad de hojas:", self.hojas)
        print("Cantidad de instrucciones:", self.instr)

    def visitFactor(self, ctx: compiladorParser.FactorContext):
        self.visitChildren(ctx)

        if ctx.NUMERO() or ctx.NUMERO_CON_PUNTO():
            ctx.lugar = ctx.getText()
        elif ctx.ID() and not ctx.CA():
            ctx.lugar = ctx.ID().getText()
        elif ctx.exp():
            ctx.lugar = ctx.exp().lugar
        elif ctx.RESTA():
            valor = ctx.factor().lugar
            temporal = self.nuevaTemporal()

            self.generar(f"{temporal} = -{valor}")
            ctx.lugar = temporal
        elif ctx.SUMA():
            ctx.lugar = ctx.factor().lugar
        elif ctx.llamadaFuncion():
            ctx.lugar = ctx.llamadaFuncion().lugar
        else:
            raise NotImplementedError("Factor pendiente de implementar" + ctx.getText())
        return ctx.lugar
    def visitTerm(self, ctx: compiladorParser.TermContext):
        self.visitChildren(ctx)

        resultado = ctx.factor().lugar
        auxiliar = ctx.t()

        while auxiliar.getChildCount() > 0:

            operador = auxiliar.getChild(0).getText()
            derecho = auxiliar.factor().lugar

            temporal = self.nuevaTemporal()

            self.generar(f"{temporal} = {resultado} {operador} {derecho}")

            resultado = temporal
            auxiliar = auxiliar.t()

        ctx.lugar = resultado
        return resultado

    def visitExp(self, ctx: compiladorParser.ExpContext):
        self.visitChildren(ctx)

        resultado = ctx.term().lugar
        auxiliar = ctx.e()

        while auxiliar.getChildCount() > 0:

            operador = auxiliar.getChild(0).getText()
            derecho = auxiliar.term().lugar

            temporal = self.nuevaTemporal()

            self.generar(f"{temporal} = {resultado} {operador} {derecho}")

            resultado = temporal
            auxiliar = auxiliar.e()

        ctx.lugar = resultado
        return resultado    
    def visitIif(self, ctx: compiladorParser.IifContext):

        verdadero = self.nuevaEtiqueta()
        falso = self.nuevaEtiqueta()

        self.generarCondicion(ctx.expresionLogica(), verdadero, falso)

        self.generar(f"{verdadero}:")
        self.visit(ctx.instruccion())

        if ctx.ielse().instruccion():
            fin = self.nuevaEtiqueta()
            self.generar(f"goto {fin}")
            self.generar(f"{falso}:")
            self.visit(ctx.ielse().instruccion())
            self.generar(f"{fin}:")
        else:
            self.generar(f"{falso}:")
    def visitIwhile(self, ctx: compiladorParser.IwhileContext):

        inicio = self.nuevaEtiqueta()
        cuerpo = self.nuevaEtiqueta()
        fin = self.nuevaEtiqueta()

        self.generar(f"{inicio}:")
        self.generarCondicion(ctx.expresionLogica(), cuerpo, fin)
        self.generar(f"{cuerpo}:")
        self.visit(ctx.instruccion())
        self.generar(f"goto {inicio}")
        self.generar(f"{fin}:")

    def visitIfor(self, ctx: compiladorParser.IforContext):

        inicio = self.nuevaEtiqueta()
        cuerpo = self.nuevaEtiqueta()
        fin = self.nuevaEtiqueta()

        self.visit(ctx.forInit())
        self.generar(f"{inicio}:")
        self.generarCondicion(ctx.expresionLogica(), cuerpo, fin)
        self.generar(f"{cuerpo}:")
        self.visit(ctx.bloque())
        self.visit(ctx.forInc())
        self.generar(f"goto {inicio}")
        self.generar(f"{fin}:")

    def visitDeclaracionDeFuncion(self, ctx):
        nombre = ctx.ID().getText()

        self.generar(f"function {nombre}:")

        for parametro in ctx.parametros().parametro():
            self.generar(f"param {parametro.ID().getText()}")

        self.visit(ctx.bloque())

        self.generar("endfunc")
    def visitLlamadaFuncion(self, ctx):

        nombre = ctx.ID().getText()
        argumentos = []

        for argumento in ctx.argumentos().opal():
            valor = self.visit(argumento.exp())
            argumentos.append(valor)
        for valor in argumentos:
            self.generar(f"param {valor}")
        cantidad = len(argumentos)

        if isinstance(ctx.parentCtx, compiladorParser.FactorContext):
            temporal = self.nuevaTemporal()
            self.generar(f"{temporal} = call {nombre}, {cantidad}")
            ctx.lugar = temporal
            return temporal
        self.generar(f"call {nombre}, {cantidad}")

    def visitRetorno(self,ctx):
        if ctx.opal():
            valor = self.visit(ctx.opal().exp())
            self.generar(f"return {valor}")
        else:
            self.generar("return")
    def guardarCodigo(self,ruta,instrucciones):
        with open(ruta, "w", encoding="utf-8") as archivo:
            for linea in instrucciones:
                archivo.write(linea + "\n")

    def optimizar(self):
        operaciones = {"+": add, "-": sub, "*": mul}
        optimizado = []

        for linea in self.codigo:

            partes = linea.split()

            if len(partes) == 5 and partes[1] == "=":
                destino, _, a, op, b = partes

                if (op in operaciones and a.isdigit() and b.isdigit()
                    and max(len(a), len(b)) <= 10):
                    x,y = int(a), int(b)

                    valor = operaciones[op](x,y)

                    if max(x, y) < 2**31 and -2**31 <= valor < 2**31:
                        linea = f"{destino} = {valor}"
            optimizado.append(linea)
        return optimizado

                    