try:
    from . import AST
    from .SymbolTable import SymbolTable, VariableSymbol
except ImportError:
    import AST
    from SymbolTable import SymbolTable, VariableSymbol


class MatrixType:
    def __init__(self, dims, elem_type='float'):
        self.dims = dims
        self.elem_type = elem_type

    def __eq__(self, other):
        if not isinstance(other, MatrixType):
            return False
        return self.dims == other.dims and self.elem_type == other.elem_type

    def __str__(self):
        if self.dims is None:
            return "matrix"
        if len(self.dims) == 1:
            return f"vector({self.dims[0]})"
        return f"matrix({self.dims[0]}x{self.dims[1]})"


def _promote_numeric(t1, t2):
    if t1 == 'float' or t2 == 'float':
        return 'float'
    return 'int'


def _extract_const_int(node):
    if isinstance(node, AST.IntNum):
        return int(node.value)
    if isinstance(node, AST.UnaryExpr) and node.op == '-' and isinstance(node.expr, AST.IntNum):
        return -int(node.expr.value)
    return None


class NodeVisitor(object):

    def visit(self, node):
        if node is None:
            return None
        method = 'visit_' + node.__class__.__name__
        visitor = getattr(self, method, self.generic_visit)
        return visitor(node)

    def generic_visit(self, node):
        if isinstance(node, list):
            for elem in node:
                self.visit(elem)
        else:
            for value in vars(node).values():
                if isinstance(value, list):
                    for item in value:
                        if isinstance(item, AST.AST):
                            self.visit(item)
                elif isinstance(value, AST.AST):
                    self.visit(value)


class TypeChecker(NodeVisitor):

    def __init__(self):
        self.symbol_table = SymbolTable(None, "global")
        self.loop_depth = 0
        self.errors = []

    def report_error(self, lineno, message):
        msg = f"Error (line {lineno}): {message}"
        self.errors.append(msg)
        print(msg)

    def visit_IntNum(self, node):
        return 'int'

    def visit_FloatNum(self, node):
        return 'float'

    def visit_String(self, node):
        return 'string'

    def visit_Variable(self, node):
        symbol = self.symbol_table.get(node.name)
        if symbol is None:
            return None
        return symbol.type

    def visit_CompoundStmt(self, node):
        self.symbol_table = self.symbol_table.pushScope("block")
        try:
            for instr in node.instructions:
                self.visit(instr)
        finally:
            self.symbol_table = self.symbol_table.popScope()

    def visit_If(self, node):
        cond_type = self.visit(node.condition)
        if cond_type is not None and cond_type not in ('int', 'float'):
            self.report_error(node.lineno, f"Invalid condition type in 'if': {cond_type}")
        self.visit(node.then_stmt)
        if node.else_stmt is not None:
            self.visit(node.else_stmt)

    def visit_While(self, node):
        cond_type = self.visit(node.condition)
        if cond_type is not None and cond_type not in ('int', 'float'):
            self.report_error(node.lineno, f"Invalid condition type in 'while': {cond_type}")
        self.loop_depth += 1
        try:
            self.visit(node.statement)
        finally:
            self.loop_depth -= 1

    def visit_For(self, node):
        range_ok = self.visit(node.range)
        self.symbol_table = self.symbol_table.pushScope("for")
        self.symbol_table.put(node.variable.name, VariableSymbol(node.variable.name, 'int'))
        self.loop_depth += 1
        try:
            self.visit(node.statement)
        finally:
            self.loop_depth -= 1
            self.symbol_table = self.symbol_table.popScope()
        return range_ok

    def visit_Range(self, node):
        start_type = self.visit(node.start)
        end_type = self.visit(node.end)
        if start_type is not None and start_type != 'int':
            self.report_error(node.lineno, f"Range start must be 'int', got '{start_type}'")
        if end_type is not None and end_type != 'int':
            self.report_error(node.lineno, f"Range end must be 'int', got '{end_type}'")
        return 'range'

    def visit_Break(self, node):
        if self.loop_depth == 0:
            self.report_error(node.lineno, "'break' statement outside loop")

    def visit_Continue(self, node):
        if self.loop_depth == 0:
            self.report_error(node.lineno, "'continue' statement outside loop")

    def visit_Return(self, node):
        if node.expression is not None:
            self.visit(node.expression)

    def visit_Print(self, node):
        for expr in node.expressions:
            self.visit(expr)

    def visit_MatrixFunc(self, node):
        arg_types = [self.visit(arg) for arg in node.args]
        if any(t is None for t in arg_types):
            return None

        if len(node.args) not in (1, 2):
            self.report_error(
                node.lineno,
                f"Invalid number of arguments for '{node.name}': expected 1 or 2, got {len(node.args)}"
            )
            return None

        for i, t in enumerate(arg_types):
            if t != 'int':
                self.report_error(
                    node.lineno,
                    f"Argument {i + 1} of '{node.name}' must be 'int', got '{t}'"
                )
                return None

        const_dims = []
        for i, arg in enumerate(node.args):
            val = _extract_const_int(arg)
            if val is not None and val <= 0:
                self.report_error(
                    node.lineno,
                    f"Argument {i + 1} of '{node.name}' must be positive, got {val}"
                )
                return None
            const_dims.append(val)

        if all(d is not None for d in const_dims):
            dims = (const_dims[0], const_dims[0]) if len(const_dims) == 1 else (const_dims[0], const_dims[1])
        else:
            dims = None

        return MatrixType(dims=dims, elem_type='float')

    def visit_Vector(self, node):
        if not node.elements:
            self.report_error(node.lineno, "Empty vector/matrix initialization")
            return None

        elem_types = [self.visit(el) for el in node.elements]
        if any(t is None for t in elem_types):
            return None

        first = elem_types[0]

        # macierz 2D zlozona z wektorow wierszowych
        if isinstance(first, MatrixType):
            if len(first.dims) != 1:
                self.report_error(node.lineno, "Matrix dimensions cannot exceed 2D")
                return None

            expected_len = first.dims[0]
            elem_scalar = first.elem_type

            for idx, t in enumerate(elem_types[1:], start=1):
                if not isinstance(t, MatrixType) or len(t.dims) != 1:
                    self.report_error(node.lineno, "Inconsistent nesting in matrix initialization")
                    return None
                if t.dims[0] != expected_len:
                    self.report_error(
                        node.lineno,
                        f"Inconsistent vector sizes in matrix initialization: expected {expected_len}, got {t.dims[0]}"
                    )
                    return None
                elem_scalar = _promote_numeric(elem_scalar, t.elem_type)

            return MatrixType(dims=(len(elem_types), expected_len), elem_type=elem_scalar)

        # wektor 1D zlozony ze skalarow
        if first not in ('int', 'float'):
            self.report_error(node.lineno, f"Unsupported vector element type: '{first}'")
            return None

        elem_scalar = first
        for t in elem_types[1:]:
            if isinstance(t, MatrixType):
                self.report_error(node.lineno, "Mixed scalar and vector elements in vector initialization")
                return None
            if t not in ('int', 'float'):
                self.report_error(node.lineno, f"Unsupported vector element type: '{t}'")
                return None
            elem_scalar = _promote_numeric(elem_scalar, t)

        return MatrixType(dims=(len(elem_types),), elem_type=elem_scalar)

    def visit_Ref(self, node):
        var_type = self.visit(node.variable)
        idx_types = [self.visit(idx) for idx in node.indices]

        if var_type is None or any(t is None for t in idx_types):
            return None

        if not isinstance(var_type, MatrixType):
            self.report_error(node.lineno, f"Cannot index non-matrix variable '{node.variable.name}' of type '{var_type}'")
            return None

        for i, t in enumerate(idx_types):
            if t != 'int':
                self.report_error(node.lineno, f"Matrix index {i + 1} must be 'int', got '{t}'")
                return None

        if var_type.dims is not None:
            expected_indices = len(var_type.dims)
            if len(node.indices) != expected_indices:
                self.report_error(
                    node.lineno,
                    f"Invalid number of indices for '{node.variable.name}': expected {expected_indices}, got {len(node.indices)}"
                )
                return None

            for dim_idx, (idx_node, dim_size) in enumerate(zip(node.indices, var_type.dims)):
                const_idx = _extract_const_int(idx_node)
                if const_idx is not None and (const_idx < 0 or const_idx >= dim_size):
                    self.report_error(
                        node.lineno,
                        f"Index {const_idx} out of bounds for dimension {dim_idx + 1} of size {dim_size}"
                    )
                    return None

        return var_type.elem_type

    def _check_binary_op(self, op, type1, type2, lineno):
        if type1 is None or type2 is None:
            return None

        numeric = ('int', 'float')
        elemwise_matrix_ops = ('.+', '.-', '.*', './')
        rel_ops = ('<', '>', '==', '!=', '<=', '>=')

        # skalar i skalar
        if type1 in numeric and type2 in numeric:
            if op in elemwise_matrix_ops:
                self.report_error(lineno, f"Element-wise operator '{op}' cannot be used on scalars")
                return None
            if op in rel_ops:
                return 'int'
            return _promote_numeric(type1, type2)

        if type1 == 'string' and type2 == 'string':
            if op == '+':
                return 'string'
            if op in rel_ops:
                return 'int'
            self.report_error(lineno, f"Operator '{op}' not supported for strings")
            return None

        if op == '*' and ((type1 == 'string' and type2 == 'int') or (type1 == 'int' and type2 == 'string')):
            return 'string'

        # skalar i macierz/wektor
        if isinstance(type1, MatrixType) ^ isinstance(type2, MatrixType):
            mat = type1 if isinstance(type1, MatrixType) else type2
            scal = type2 if isinstance(type1, MatrixType) else type1
            if scal in numeric and op in ('*', '/'):
                if op == '/' and isinstance(type2, MatrixType):
                    self.report_error(lineno, f"Cannot divide scalar by {mat}")
                    return None
                return MatrixType(dims=mat.dims, elem_type=_promote_numeric(mat.elem_type, scal))
            self.report_error(lineno, f"Incompatible types for '{op}' operator: {type1} and {type2}")
            return None

        # macierz/wektor i macierz/wektor
        if isinstance(type1, MatrixType) and isinstance(type2, MatrixType):
            res_elem = _promote_numeric(type1.elem_type, type2.elem_type)

            if type1.dims is None or type2.dims is None:
                return MatrixType(dims=None, elem_type=res_elem)

            # dodawanie/odejmowanie, operacje po elementach (.+, .-, .*, ./) oraz porownania
            if op in ('+', '-', '.+', '.-', '.*', './', '==', '!='):
                if type1.dims != type2.dims:
                    self.report_error(
                        lineno,
                        f"Incompatible dimensions for '{op}' operator: {type1} and {type2}"
                    )
                    return None
                return 'int' if op in ('==', '!=') else MatrixType(dims=type1.dims, elem_type=res_elem)

            # mnozenie macierzy / wektorow (*)
            if op == '*':
                if len(type1.dims) == 2 and len(type2.dims) == 2:
                    if type1.dims[1] != type2.dims[0]:
                        self.report_error(
                            lineno,
                            f"Incompatible matrix dimensions for '*' operator: {type1} and {type2}"
                        )
                        return None
                    return MatrixType(dims=(type1.dims[0], type2.dims[1]), elem_type=res_elem)
                if len(type1.dims) == 1 and len(type2.dims) == 1:
                    if type1.dims[0] != type2.dims[0]:
                        self.report_error(
                            lineno,
                            f"Incompatible vector dimensions for '*' operator: {type1} and {type2}"
                        )
                        return None
                    return res_elem
                self.report_error(lineno, f"Incompatible types for '*' operator: {type1} and {type2}")
                return None

            # dzielenie macierzy (/)
            if op == '/':
                if type1.dims != type2.dims:
                    self.report_error(
                        lineno,
                        f"Incompatible dimensions for '/' operator: {type1} and {type2}"
                    )
                    return None
                return MatrixType(dims=type1.dims, elem_type=res_elem)

        self.report_error(lineno, f"Incompatible types for '{op}' operator: {type1} and {type2}")
        return None

    def visit_BinExpr(self, node):
        type1 = self.visit(node.left)
        type2 = self.visit(node.right)
        return self._check_binary_op(node.op, type1, type2, node.lineno)

    def visit_UnaryExpr(self, node):
        expr_type = self.visit(node.expr)
        if expr_type is None:
            return None

        if node.op == '-':
            if expr_type in ('int', 'float') or isinstance(expr_type, MatrixType):
                return expr_type
            self.report_error(node.lineno, f"Unary '-' not supported for type '{expr_type}'")
            return None

        if node.op == 'TRANSPOSE':
            if not isinstance(expr_type, MatrixType):
                self.report_error(node.lineno, f"Transpose operator requires a matrix or vector, got '{expr_type}'")
                return None
            if expr_type.dims is None:
                return MatrixType(dims=None, elem_type=expr_type.elem_type)
            if len(expr_type.dims) == 2:
                return MatrixType(dims=(expr_type.dims[1], expr_type.dims[0]), elem_type=expr_type.elem_type)
            return MatrixType(dims=(1, expr_type.dims[0]), elem_type=expr_type.elem_type)

        return None

    def visit_Assignment(self, node):
        rhs_type = self.visit(node.right)

        if node.op == '=':
            if isinstance(node.left, AST.Variable):
                if rhs_type is not None:
                    self.symbol_table.update_or_put(node.left.name, VariableSymbol(node.left.name, rhs_type))
                return rhs_type

            if isinstance(node.left, AST.Ref):
                lhs_type = self.visit(node.left)
                if lhs_type is not None and rhs_type is not None:
                    if rhs_type not in ('int', 'float'):
                        self.report_error(node.lineno, f"Cannot assign '{rhs_type}' to matrix element")
                        return None
                return lhs_type

        # +=, -=, *=, /=
        base_op = node.op[0]
        lhs_type = self.visit(node.left)
        res_type = self._check_binary_op(base_op, lhs_type, rhs_type, node.lineno)
        if res_type is not None and isinstance(node.left, AST.Variable):
            self.symbol_table.update_or_put(node.left.name, VariableSymbol(node.left.name, res_type))
        return res_type