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

    @when(list)
    def visit(self, node):
        try:
            for instr in node:
                self.visit(instr)
        except ReturnValueException as e:
            return e.value

    @when(AST.IntNum)
    def visit(self, node):
        return int(node.value)

    @when(AST.FloatNum)
    def visit(self, node):
        return float(node.value)

    @when(AST.String)
    def visit(self, node):
        return node.value[1:-1]

    @when(AST.Variable)
    def visit(self, node):
        return self.globalMemory.get(node.name)

    @when(AST.Range)
    def visit(self, node):
        start = self.visit(node.start)
        end = self.visit(node.end)
        return range(start, end + 1)

    @when(AST.If)
    def visit(self, node):
        if self.visit(node.condition):
            self.visit(node.then_stmt)
        elif node.else_stmt is not None:
            self.visit(node.else_stmt)

    @when(AST.While)
    def visit(self, node):
        while self.visit(node.condition):
            try:
                self.visit(node.statement)
            except ContinueException:
                continue
            except BreakException:
                break

    @when(AST.For)
    def visit(self, node):
        loop_range = self.visit(node.range)
        self.globalMemory.push(Memory("for"))
        try:
            for val in loop_range:
                self.globalMemory.insert(node.variable.name, val)
                try:
                    self.visit(node.statement)
                except ContinueException:
                    continue
                except BreakException:
                    break
        finally:
            self.globalMemory.pop()

    @when(AST.Print)
    def visit(self, node):
        values = [self.visit(expr) for expr in node.expressions]
        print(*values)

    @when(AST.Break)
    def visit(self, node):
        raise BreakException()

    @when(AST.Continue)
    def visit(self, node):
        raise ContinueException()

    @when(AST.Return)
    def visit(self, node):
        val = self.visit(node.expression) if node.expression is not None else None
        raise ReturnValueException(val)

    @when(AST.CompoundStmt)
    def visit(self, node):
        self.globalMemory.push(Memory("block"))
        try:
            for instr in node.instructions:
                self.visit(instr)
        finally:
            self.globalMemory.pop()

    @when(AST.Error)
    def visit(self, node):
        pass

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
