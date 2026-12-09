class Symbol(object):
    def __init__(self, name, type):
        self.name = name
        self.type = type


class VariableSymbol(Symbol):
    def __init__(self, name, type):
        super().__init__(name, type)


class SymbolTable(object):
    def __init__(self, parent=None, name="global"):
        self.parent = parent
        self.name = name
        self.symbols = {}

    def put(self, name, symbol):
        self.symbols[name] = symbol

    def update_or_put(self, name, symbol):
        scope = self
        while scope is not None:
            if name in scope.symbols:
                scope.symbols[name] = symbol
                return
            scope = scope.parent
        self.symbols[name] = symbol

    def get(self, name):
        if name in self.symbols:
            return self.symbols[name]
        if self.parent is not None:
            return self.parent.get(name)
        return None

    def getParentScope(self):
        return self.parent

    def pushScope(self, name):
        return SymbolTable(parent=self, name=name)

    def popScope(self):
        return self.parent