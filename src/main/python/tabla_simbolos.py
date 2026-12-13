from pathlib import Path

# symbol_table.py

class ID:
    """Representa un símbolo (variable o función simple)."""
    def __init__(self, nombre: str, tipo: str = None, inicializado: bool = False, usado: bool = False):
        self.nombre = nombre
        self.tipo = tipo
        self.inicializado = inicializado
        self.usado = usado
        self.esFuncion = False
        self.parametros = []  # lista de tipos de parámetros si es función
        self.definida = False  # para funciones, si ya fue definida (no solo declarada)

    def setInicializado(self, val=True):
        self.inicializado = val

    def setUsado(self, val=True):
        self.usado = val

    def __repr__(self):
        if self.esFuncion:
            return (f"Funcion(nombre={self.nombre}, retorno={self.tipo}, "
                    f"parametros={self.parametros}, definida={self.definida}), "
                    f"usado={self.usado}")


        return f"ID(nombre={self.nombre}, tipo={self.tipo}, init={self.inicializado}, used={self.usado})"


class Contexto:
    """Contexto (scope) con un diccionario de símbolos."""
    def __init__(self, nombre="<anon>", tipoRetorno=None):
        self.nombre = nombre
        self.simbolos = {}  # nombre -> ID
        self.tipoRetorno = tipoRetorno

    def addSimbolo(self, id_obj: ID):
        if id_obj.nombre in self.simbolos:
            return False  # ya existe en este contexto
        self.simbolos[id_obj.nombre] = id_obj
        return True

    def buscarSimboloLocal(self, nombre: str):
        return self.simbolos.get(nombre)


class TS:
    """Singleton: tabla de símbolos con pila de contextos."""
    _instancia = None

    def __init__(self):
        self.contextos = []
        # crear contexto global por defecto
        self.historial = []
        self.errores = []
        self.advertencias = []
        self.addContexto("global")

    def error(self, mensaje):
        self.errores.append(mensaje)
        print("mensaje")

    def advertencia(self, mensaje):
        self.advertencias.append(mensaje)
        print("mensaje")

    @classmethod
    def getTablaSimbolo(cls):
        if cls._instancia is None:
            cls._instancia = TS()
        return cls._instancia

    def addContexto(self, nombre="anon", tipoRetorno=None):
        ctx = Contexto(nombre, tipoRetorno)
        self.contextos.append(ctx)
        self.historial.append(ctx)
        return ctx

    def delContexto(self):
        if len(self.contextos) > 1:  # opcional: no retirar el global
            return self.contextos.pop()
        return None

    def contextoActual(self):
        return self.contextos[-1]

    def addSimbolo(self, id_obj: ID):
        return self.contextoActual().addSimbolo(id_obj)

    def buscarSimbolo(self, nombre: str):
        # buscar desde el contexto actual hacia afuera (LIFO)
        for ctx in reversed(self.contextos):
            s = ctx.buscarSimboloLocal(nombre)
            if s is not None:
                return s
        return None

    def verificarNoUsadas(self):
        for contexto in self.historial:
            for simbolo in contexto.simbolos.values():

                if simbolo.esFuncion:
                    if simbolo.usado and not simbolo.definida:
                        self.error(f"Error(SEMANTICO): Función '{simbolo.nombre}' declarada pero no definida.")
                        print(f"Error(SEMANTICO): Función '{simbolo.nombre}' declarada pero no definida.")
                    elif not simbolo.usado and simbolo.nombre != "main":
                        self.advertencia(f"Advertencia(SEMANTICO): Función '{simbolo.nombre}' declarada pero no usada.")
                        print(f"Advertencia(SEMANTICO): Función '{simbolo.nombre}' declarada pero no usada.")
                elif not simbolo.usado:
                    self.advertencia(f"Advertencia(SEMANTICO): Variable '{simbolo.nombre}' declarada pero no usada.")
                    print(f"Advertencia(SEMANTICO): Variable '{simbolo.nombre}' declarada pero no usada.")


    def asignar(self, nombre, linea, incremento=False, tipo_valor=None):
        simbolo = self.buscarSimbolo(nombre)

        if simbolo is None:
            self.error(f"Error(SEMANTICO): Variable '{nombre}' no declarada en línea {linea}.")
            print(f"Error(Semantico): Variable '{nombre}' no declarada en línea {linea}.")
            return

        if incremento:
            self.usarVariable(nombre, linea)
        else:
            self.inicializarVariable(simbolo, tipo_valor, linea)

    def usarVariable(self, nombre, linea):
        simbolo = self.buscarSimbolo(nombre)

        if simbolo is None:
            self.error(f"Error(SEMANTICO): Variable '{nombre}' no declarada en línea {linea}.")
            print(f"Error(SEMANTICO): Variable '{nombre}' no declarada en línea {linea}.")
            return

        if simbolo.esFuncion:
            self.error(f"Error(SEMANTICO): '{nombre}' es una función, no una variable (línea {linea}).")
            print(f"Error(SEMANTICO): '{nombre}' es una función, no una variable (línea {linea}).")
            return

        simbolo.setUsado()

        if not simbolo.inicializado:
            self.error(f"Error(SEMANTICO): Variable '{nombre}' sin ser inicializada (línea {linea}).")
            print(f"Error(SEMANTICO): Variable '{nombre}' sin ser inicializada (línea {linea}).")
    def declararVariable(self, nombre, tipo, linea):
        simbolo = ID(nombre, tipo)

        if not self.addSimbolo(simbolo):
            self.error(f"Error(SEMANTICO): Variable '{nombre}' ya declarada en el contexto actual (línea {linea}).")
            print(f"Error(SEMANTICO): Variable '{nombre}' ya declarada en el contexto actual (linea {linea}).")
            return None

        return simbolo

    def inicializarVariable(self, simbolo, tipo_valor, linea):
        if simbolo is None or tipo_valor is None:
            return
        if simbolo.tipo == "int" and tipo_valor == "double":
            self.error(f"Error(SEMANTICO): No se puede asignar 'double' a variable 'int' '{simbolo.nombre}' (línea {linea})")
            print(f"Error(SEMANTICO): No se puede asignar 'double' a variable 'int' '{simbolo.nombre}' (línea {linea})")
            return
        if simbolo.tipo == "double" and tipo_valor == "int":
            self.advertencia(f"Advertencia(SEMANTICO): Conversion implícita de 'int' a 'double' en variable '{simbolo.nombre}' (línea {linea})")
            print(f" Advertencia(SEMANTICO): Conversion implícita de 'int' a 'double' en variable '{simbolo.nombre}' (línea {linea})")
        simbolo.setInicializado()

    def tipoVariable(self, nombre):
        simbolo = self.buscarSimbolo(nombre)
        if simbolo is not None:
            return simbolo.tipo
        return None

    def inferirTipo(self, tipos):
        if not tipos or None in tipos:
            return None
        if "double" in tipos:
            return "double"
        return "int"

    #MANEJO DE FUNCIONES

    def declararFuncion(self, nombre, tipo, parametros, linea, definida=False):
        simbolo = self.contextoActual().buscarSimboloLocal(nombre)

        if simbolo is None:
            funcion = ID(nombre, tipo)
            funcion.esFuncion = True
            funcion.parametros = parametros
            funcion.definida = definida

            self.addSimbolo(funcion)
            return
        if not simbolo.esFuncion:
            self.error(f"Error(SEMANTICO): '{nombre}' ya declarado como variable, no puede ser función (línea {linea})")
            print(f"Error(SEMANTICO): '{nombre}' ya declarado como variable, no puede ser función (línea {linea})")
            return

        if simbolo.tipo !=tipo or simbolo.parametros != parametros:
            self.error(f"Error(SEMANTICO): Firma de función '{nombre}' no coincide con declaración previa (línea {linea})")
            print(f"Error(SEMANTICO): Firma de función '{nombre}' no coincide con declaración previa (línea {linea})")
            return
        if definida and simbolo.definida:
            self.error(f"Error(SEMANTICO): Función '{nombre}' ya definida previamente (línea {linea})")
            print(f"Error(SEMANTICO): Función '{nombre}' ya definida previamente (línea {linea})")
            return
        if definida:
            simbolo.definida = True
    def declararParametros(self, nombre, tipo, linea):
        simbolo = self.declararVariable(nombre, tipo, linea)

        if simbolo is not None:
            simbolo.setInicializado()  # Los parámetros se consideran inicializados al entrar a la función


    def llamarFuncion(self, nombre, argumentos, linea, como_instruccion=False):
        funcion = self.buscarSimbolo(nombre)

        if funcion is None:
            self.error(f"Error(SEMANTICO): Función '{nombre}' no declarada (línea {linea})")
            print(f"Error(SEMANTICO): Función '{nombre}' no declarada (línea {linea})")
            return None
        if not funcion.esFuncion:
            self.error(f"Error(SEMANTICO): '{nombre}' no es una función (línea {linea})")
            print(f"Error(SEMANTICO): '{nombre}' no es una función (línea {linea})")
            return None
        
        funcion.setUsado()

        if len(argumentos) != len(funcion.parametros):
            self.error(f"Error(SEMANTICO): Número de argumentos para función '{nombre}' no coincide con la declaración (línea {linea})")
            print(f"Error(SEMANTICO): Número de argumentos para función '{nombre}' no coincide con la declaración (línea {linea})")
            return None

        for esperado, recibido in zip(funcion.parametros, argumentos):

            if recibido is None:
                return None

            if esperado == "int" and recibido == "double":
                self.error(f"Error(SEMANTICO): No se puede pasar 'double' a parámetro 'int' en función '{nombre}' (línea {linea})")
                print(f"Error(SEMANTICO): No se puede pasar 'double' a parámetro 'int' en función '{nombre}' (línea {linea})")
                return None

            if esperado == "double" and recibido == "int":
                self.advertencia(f"ADVERTENCIA(SEMANTICO): Conversión implícita de 'int' a 'double' en función '{nombre}' (línea {linea})")
                print(f"ADVERTENCIA(SEMANTICO): Conversión implícita de 'int' a 'double' en función '{nombre}' (línea {linea})")
        
        if como_instruccion and funcion.tipo in ("int","double"):
            mensaje = f"ADVERTENCIA(SEMANTICO): Llamada a función '{nombre}' con valor de retorno ignorado (línea {linea})"
            self.advertencia(mensaje)
            print(mensaje)
        return funcion.tipo

    def verificarRetorno(self, tipos, linea):
        for ctx in reversed(self.contextos):

            if ctx.tipoRetorno is not None:

                if tipos is None:
                    self.error(f"Error(SEMANTICO): La funcion debe retornar un valor(línea {linea})")
                    print(f"Error(SEMANTICO): La funcion debe retornar un valor(línea {linea})")
                    return

                tipo = self.inferirTipo(tipos)

                if ctx.tipoRetorno == "int" and tipo == "double":
                    self.error(f"Error(SEMANTICO): No se puede retornar 'double' en función 'int' (línea {linea})")
                    print(f"Error(SEMANTICO): No se puede retornar 'double' en función 'int' (línea {linea})")

                elif ctx.tipoRetorno == "double" and tipo == "int":
                    self.advertencia(f"ADVERTENCIA(SEMANTICO): Conversión implícita de 'int' a 'double' en retorno de función (línea {linea})")
                    print(f"ADVERTENCIA(SEMANTICO): Conversión implícita de 'int' a 'double' en retorno de función (línea {linea})")
                return
        self.error(f"Error(SEMANTICO): Retorno fuera de función (línea {linea})")
        print(f"Error(SEMANTICO): Retorno fuera de función (línea {linea})")

    def generarTabla(self):
        directorio_salida = Path(__file__).resolve().parents[3] / "output"
        directorio_salida.mkdir(parents=True, exist_ok=True)
        with (directorio_salida / "tabla_simbolos.txt").open("w", encoding="utf-8") as archivo:
            archivo.write("TABLA DE SIMBOLOS\n")
            archivo.write("="*60 + "\n")

            for i, contexto in enumerate(self.historial):

                archivo.write(f"\nContexto[{i}] '{contexto.nombre}':\n")
                archivo.write("-"*60 + "\n")

                for simbolo in contexto.simbolos.values():
                    archivo.write(f"{simbolo}\n")

                if not contexto.simbolos:
                    archivo.write("Sin simbolos declarados\n")
    def generarReporte(self):
        directorio_salida = Path(__file__).resolve().parents[3] / "output"
        directorio_salida.mkdir(parents=True, exist_ok=True)
        with (directorio_salida / "reporte_semantico.txt").open("w", encoding="utf-8") as archivo:

            archivo.write("REPORTE DE COMPILACION \n")
            archivo.write("="*60 + "\n\n")

            archivo.write("No se encontraron errores sintácticos.\n\n")

            archivo.write(f"ERRORES SEMANTICOS ({len(self.errores)})\n")
            archivo.write("-" * 60 + "\n")

            for error in self.errores:
                archivo.write(error + "\n")

            archivo.write(f"\nADVERTENCIAS SEMANTICAS ({len(self.advertencias)})\n")
            archivo.write("-" * 60 + "\n")

            for advertencia in self.advertencias:
                archivo.write(advertencia + "\n")

            if not self.errores:
                archivo.write("\nCompilación exitosa. No se encontraron errores semánticos.\n")

    
    def __repr__(self):
        out = []
        for i, ctx in enumerate(self.historial):
            out.append(f"Context[{i}] '{ctx.nombre}': {list(ctx.simbolos.values())}")
        return "\n".join(out)