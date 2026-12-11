import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

try:
    from .scanner import Scanner
    from .parser import Mparser
    from .TypeChecker import TypeChecker
    from .Interpreter import Interpreter
except ImportError:
    from scanner import Scanner
    from parser import Mparser
    from TypeChecker import TypeChecker
    from Interpreter import Interpreter


def main(filename):
    try:
        with open(filename, encoding="utf-8") as file:
            text = file.read()
    except IOError:
        print(f"Cannot open {filename} file")
        sys.exit(1)

    lexer = Scanner()
    parser = Mparser()
    ast = parser.parse(lexer.tokenize(text))

    if lexer.has_error or parser.has_error or ast is None:
        return

    type_checker = TypeChecker()
    type_checker.visit(ast)

    if type_checker.errors:
        return

    interpreter = Interpreter()
    interpreter.visit(ast)


if __name__ == "__main__":
    filename = sys.argv[1] if len(sys.argv) > 1 else "example.txt"
    main(filename)
