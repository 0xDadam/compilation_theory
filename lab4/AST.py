class AST:
    def __init__(self, lineno=None):
        self.lineno = lineno

    def printTree(self, indent=0):
        raise NotImplementedError("printTree not defined in class " + self.__class__.__name__)


Node = AST


class IntNum(AST):
    def __init__(self, value, lineno=None):
        super().__init__(lineno)
        self.value = value


class FloatNum(AST):
    def __init__(self, value, lineno=None):
        super().__init__(lineno)
        self.value = value


class String(AST):
    def __init__(self, value, lineno=None):
        super().__init__(lineno)
        self.value = value


class Variable(AST):
    def __init__(self, name, lineno=None):
        super().__init__(lineno)
        self.name = name


class BinExpr(AST):
    def __init__(self, op, left, right, lineno=None):
        super().__init__(lineno)
        self.op = op
        self.left = left
        self.right = right


class UnaryExpr(AST):
    def __init__(self, op, expr, lineno=None):
        super().__init__(lineno)
        self.op = op
        self.expr = expr


class Assignment(AST):
    def __init__(self, op, left, right, lineno=None):
        super().__init__(lineno)
        self.op = op
        self.left = left
        self.right = right


class MatrixFunc(AST):
    def __init__(self, name, args, lineno=None):
        super().__init__(lineno)
        self.name = name
        self.args = args


class Vector(AST):
    def __init__(self, elements, lineno=None):
        super().__init__(lineno)
        self.elements = elements


class Ref(AST):
    def __init__(self, variable, indices, lineno=None):
        super().__init__(lineno)
        self.variable = variable
        self.indices = indices


class Range(AST):
    def __init__(self, start, end, lineno=None):
        super().__init__(lineno)
        self.start = start
        self.end = end


class If(AST):
    def __init__(self, condition, then_stmt, else_stmt=None, lineno=None):
        super().__init__(lineno)
        self.condition = condition
        self.then_stmt = then_stmt
        self.else_stmt = else_stmt


class While(AST):
    def __init__(self, condition, statement, lineno=None):
        super().__init__(lineno)
        self.condition = condition
        self.statement = statement


class For(AST):
    def __init__(self, variable, range_, statement, lineno=None):
        super().__init__(lineno)
        self.variable = variable
        self.range = range_
        self.statement = statement


class Print(AST):
    def __init__(self, expressions, lineno=None):
        super().__init__(lineno)
        self.expressions = expressions


class Break(AST):
    def __init__(self, lineno=None):
        super().__init__(lineno)


class Continue(AST):
    def __init__(self, lineno=None):
        super().__init__(lineno)


class Return(AST):
    def __init__(self, expression=None, lineno=None):
        super().__init__(lineno)
        self.expression = expression


class CompoundStmt(AST):
    def __init__(self, instructions, lineno=None):
        super().__init__(lineno)
        self.instructions = instructions


class Error(AST):
    def __init__(self, lineno=None):
        super().__init__(lineno)