import sys

try:
    from . import AST
    from .Memory import Memory, MemoryStack
    from .Exceptions import ReturnValueException, BreakException, ContinueException
    from .visit import on, when
    from .MatrixOps import create_matrix, eval_binop, eval_unary, get_ref, set_ref
except ImportError:
    import AST
    from Memory import Memory, MemoryStack
    from Exceptions import ReturnValueException, BreakException, ContinueException
    from visit import on, when
    from MatrixOps import create_matrix, eval_binop, eval_unary, get_ref, set_ref

sys.setrecursionlimit(10000)


class Interpreter(object):

    def __init__(self):
        self.globalMemory = MemoryStack()

    @on('node')
    def visit(self, node):
        pass

    # tu twoja czesc hubiku

    @when(AST.BinExpr)
    def visit(self, node):
        left = self.visit(node.left)
        right = self.visit(node.right)
        return eval_binop(node.op, left, right)

    @when(AST.UnaryExpr)
    def visit(self, node):
        val = self.visit(node.expr)
        return eval_unary(node.op, val)

    @when(AST.MatrixFunc)
    def visit(self, node):
        args = [self.visit(arg) for arg in node.args]
        return create_matrix(node.name, args)

    @when(AST.Vector)
    def visit(self, node):
        return [self.visit(el) for el in node.elements]

    @when(AST.Ref)
    def visit(self, node):
        target = self.visit(node.variable)
        indices = [self.visit(idx) for idx in node.indices]
        return get_ref(target, indices)

    @when(AST.Assignment)
    def visit(self, node):
        rhs = self.visit(node.right)

        if isinstance(node.left, AST.Variable):
            name = node.left.name
            if node.op == '=':
                self.globalMemory.set(name, rhs)
                return rhs
            cur = self.globalMemory.get(name)
            res = eval_binop(node.op[0], cur, rhs)
            self.globalMemory.set(name, res)
            return res

        if isinstance(node.left, AST.Ref):
            target = self.visit(node.left.variable)
            indices = [self.visit(idx) for idx in node.left.indices]
            if node.op == '=':
                set_ref(target, indices, rhs)
                return rhs
            cur = get_ref(target, indices)
            res = eval_binop(node.op[0], cur, rhs)
            set_ref(target, indices, res)
            return res
