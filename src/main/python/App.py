import sys
from ErrorListener import MiErrorListener 
from antlr4 import *
from compiladorLexer import compiladorLexer
from compiladorParser import compiladorParser
from Escucha import Escucha
from Caminante import Caminante

#antlr4 -Dlanguage=Python3 -visitor compilador.g4 -o .
def main(argv):
    archivo = "/home/franco/Escritorio/DHS2025/Antlr/Compilador/input/test_orden_parametros.txt"
    if len(argv) > 1:
        archivo = argv[1]
    
    input = FileStream(archivo, encoding='utf-8')
    lexer = compiladorLexer(input)
    stream = CommonTokenStream(lexer)
    parser = compiladorParser(stream)
    
    error_listener = MiErrorListener()
    parser.removeErrorListeners()  # Eliminar los listeners por defecto
    parser.addErrorListener(error_listener)
    
    
    
    
    escucha = Escucha()
    parser.addParseListener(escucha)
    tree = parser.programa()
    

    # Siempre mostrar el reporte de errores sintácticos
    print(error_listener.obtener_reporte())

    if not error_listener.tiene_errores() and not escucha.ts.errores:
        visitante = Caminante()
        visitante.visitPrograma(tree)
        visitante.printNumeroHojas()

if __name__ == '__main__':
    main(sys.argv)