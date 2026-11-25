import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

try:
    from .scanner import Scanner
    from .parser import Mparser
    from .TypeChecker import TypeChecker
except ImportError:
    try:
        from scanner import Scanner
    except ImportError:
        from lab1.scanner import Scanner
    from parser import Mparser
    from TypeChecker import TypeChecker


def main(filename):
    with open(filename, encoding="utf-8") as file:
        text = file.read()

    lexer = Scanner()
    parser = Mparser()
    ast = parser.parse(lexer.tokenize(text))

    if not parser.has_error and ast is not None:
        type_checker = TypeChecker()
        type_checker.visit(ast)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(f"usage: {sys.argv[0]} FILE")
    main(sys.argv[1])