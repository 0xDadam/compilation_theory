import operator

OP_MAP = {
    '+': operator.add,
    '-': operator.sub,
    '*': operator.mul,
    '/': operator.truediv,
    '.+': operator.add,
    '.-': operator.sub,
    '.*': operator.mul,
    './': operator.truediv,
    '<': operator.lt,
    '>': operator.gt,
    '==': operator.eq,
    '!=': operator.ne,
    '<=': operator.le,
    '>=': operator.ge,
}


def is_vector_1d(val):
    return isinstance(val, list) and (len(val) == 0 or not isinstance(val[0], list))


def is_matrix_2d(val):
    return isinstance(val, list) and len(val) > 0 and isinstance(val[0], list)


def create_matrix(name, args):
    rows = args[0]
    cols = args[1] if len(args) == 2 else args[0]
    if rows <= 0 or cols <= 0:
        raise RuntimeError(f"Invalid matrix dimensions: {rows}x{cols}")

    if name == 'zeros':
        return [[0.0 for _ in range(cols)] for _ in range(rows)]
    if name == 'ones':
        return [[1.0 for _ in range(cols)] for _ in range(rows)]
    if name == 'eye':
        return [[1.0 if i == j else 0.0 for j in range(cols)] for i in range(rows)]
    raise RuntimeError(f"Unknown matrix function: {name}")


def eval_binop(op, left, right):
    # Powielanie napisów (np. "*" * i w triangle.m)
    if op == '*' and ((isinstance(left, str) and isinstance(right, int)) or (isinstance(left, int) and isinstance(right, str))):
        return left * right

    # Operacje skalar <-> wektor/macierz
    if isinstance(left, list) ^ isinstance(right, list):
        mat = left if isinstance(left, list) else right
        scal = right if isinstance(left, list) else left
        fn = OP_MAP[op]
        if is_matrix_2d(mat):
            return [[fn(x, scal) if isinstance(left, list) else fn(scal, x) for x in row] for row in mat]
        return [fn(x, scal) if isinstance(left, list) else fn(scal, x) for x in mat]

    # Operacje wektor/macierz <-> wektor/macierz
    if isinstance(left, list) and isinstance(right, list):
        if op == '*':
            if is_vector_1d(left) and is_vector_1d(right):
                return sum(a * b for a, b in zip(left, right))
            if is_matrix_2d(left) and is_matrix_2d(right):
                rows_a, cols_a = len(left), len(left[0])
                cols_b = len(right[0])
                return [
                    [sum(left[i][k] * right[k][j] for k in range(cols_a)) for j in range(cols_b)]
                    for i in range(rows_a)
                ]
        if op in ('==', '!='):
            return OP_MAP[op](left, right)

        fn = OP_MAP[op]
        if is_matrix_2d(left):
            return [[fn(a, b) for a, b in zip(r1, r2)] for r1, r2 in zip(left, right)]
        return [fn(a, b) for a, b in zip(left, right)]

    # Operacje skalar <-> skalar
    return OP_MAP[op](left, right)


def eval_unary(op, val):
    if op == '-':
        if is_matrix_2d(val):
            return [[-x for x in row] for row in val]
        if is_vector_1d(val):
            return [-x for x in val]
        return -val

    if op == 'TRANSPOSE':
        if is_matrix_2d(val):
            return [[val[r][c] for r in range(len(val))] for c in range(len(val[0]))]
        return [list(val)]

    raise RuntimeError(f"Unknown unary operator: {op}")


def get_ref(target, indices):
    if len(indices) == 1:
        i = indices[0]
        if i < 0 or i >= len(target):
            raise RuntimeError(f"Index {i} out of bounds")
        return target[i]
    if len(indices) == 2:
        i, j = indices
        if i < 0 or i >= len(target) or j < 0 or j >= len(target[i]):
            raise RuntimeError(f"Index [{i}, {j}] out of bounds")
        return target[i][j]
    raise RuntimeError(f"Invalid number of indices: {len(indices)}")


def set_ref(target, indices, value):
    if len(indices) == 1:
        i = indices[0]
        if i < 0 or i >= len(target):
            raise RuntimeError(f"Index {i} out of bounds")
        target[i] = value
        return
    if len(indices) == 2:
        i, j = indices
        if i < 0 or i >= len(target) or j < 0 or j >= len(target[i]):
            raise RuntimeError(f"Index [{i}, {j}] out of bounds")
        target[i][j] = value
        return
    raise RuntimeError(f"Invalid number of indices: {len(indices)}")
