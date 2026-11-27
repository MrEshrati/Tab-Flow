class ProjectError(Exception):
    pass


def finite(value):
    if value != value or abs(value) == float("inf"):
        raise ProjectError("arithmetic result is not finite")
    return value


def read_number(text, name):
    if len(text) == 0:
        raise ProjectError("invalid " + name)

    i = 0
    if text[0] == "+" or text[0] == "-":
        i = 1

    dots = 0
    digits = 0
    while i < len(text):
        if text[i] == ".":
            dots += 1
        elif text[i].isdecimal():
            digits += 1
        else:
            raise ProjectError("invalid " + name)
        i += 1

    if dots > 1 or digits == 0:
        raise ProjectError("invalid " + name)

    try:
        value = float(text)
    except ValueError:
        raise ProjectError("invalid " + name)

    if value != value or abs(value) == float("inf"):
        raise ProjectError("invalid " + name)
    return value


def read_integer(text, name):
    i = 0
    if len(text) > 0 and (text[0] == "+" or text[0] == "-"):
        i = 1

    if i == len(text):
        raise ProjectError("invalid " + name)

    while i < len(text):
        if not text[i].isdecimal():
            raise ProjectError("invalid " + name)
        i += 1

    try:
        return int(text)
    except ValueError:
        raise ProjectError("invalid " + name)


def score_text(score):
    value = round(score, 2)
    if value == 0:
        return "0"
    if value == int(value):
        return str(int(value))
    return format(value, ".2f")


class ExpressionNode:
    def __init__(self, value, left=None, right=None):
        self.value = value
        self.left = left
        self.right = right

    def preorder(self):
        if self.value == "neg":
            return "neg " + self.left.preorder()
        if self.left is None:
            return self.value
        return self.value + " " + self.left.preorder() + " " + self.right.preorder()

    def inorder(self):
        if self.value == "neg":
            return "(-" + self.left.inorder() + ")"
        if self.left is None:
            return self.value
        return "(" + self.left.inorder() + " " + self.value + " " + self.right.inorder() + ")"

    def postorder(self):
        if self.value == "neg":
            return self.left.postorder() + " neg"
        if self.left is None:
            return self.value
        return self.left.postorder() + " " + self.right.postorder() + " " + self.value

    def evaluate(self, visits, idle):
        if self.value == "visits":
            return visits
        if self.value == "idle":
            return idle
        if self.left is None:
            return finite(float(self.value))

        left = self.left.evaluate(visits, idle)

        if self.value == "neg":
            return -left

        right = self.right.evaluate(visits, idle)

        if self.value == "+":
            return finite(left + right)
        if self.value == "-":
            return finite(left - right)
        if self.value == "*":
            return finite(left * right)
        if self.value == "/":
            if right == 0:
                raise ProjectError("division by zero")
            return finite(left / right)

        if left == 0 and right < 0:
            raise ProjectError("zero cannot have a negative exponent")
        if left < 0 and right % 1 != 0:
            raise ProjectError("power has no real result")

        try:
            return finite(left ** right)
        except OverflowError:
            raise ProjectError("arithmetic result is not finite")


class ExpressionParser:
    def __init__(self, expression):
        self.expression = expression
        self.position = 0

    def current(self):
        while self.position < len(self.expression) and self.expression[self.position].isspace():
            self.position += 1
        if self.position == len(self.expression):
            return ""
        return self.expression[self.position]

    def error(self, message):
        raise ProjectError(message + " at position " + str(self.position + 1))

    def parse(self):
        tree = self.expression_part()
        if self.current() != "":
            self.error("unexpected token")
        return tree

    def expression_part(self):
        node = self.term()
        symbol = self.current()

        while symbol == "+" or symbol == "-":
            self.position += 1
            node = ExpressionNode(symbol, node, self.term())
            symbol = self.current()

        return node

    def term(self):
        node = self.unary()
        symbol = self.current()

        while symbol == "*" or symbol == "/":
            self.position += 1
            node = ExpressionNode(symbol, node, self.unary())
            symbol = self.current()

        return node

    def unary(self):
        if self.current() == "-":
            self.position += 1
            return ExpressionNode("neg", self.unary())
        return self.power()

    def power(self):
        node = self.factor()
        if self.current() == "^":
            self.position += 1
            node = ExpressionNode("^", node, self.unary())
        return node

    def factor(self):
        symbol = self.current()

        if symbol == "(":
            self.position += 1
            node = self.expression_part()
            if self.current() != ")":
                self.error("expected closing parenthesis")
            self.position += 1
            return node

        if symbol.isdecimal() or symbol == ".":
            return self.number()

        if symbol.isalpha():
            start = self.position
            while self.position < len(self.expression) and self.expression[self.position].isalnum():
                self.position += 1
            name = self.expression[start:self.position]
            if name != "visits" and name != "idle":
                self.position = start
                self.error("unknown variable")
            return ExpressionNode(name)

        self.error("expected number, variable or parenthesis")

    def number(self):
        start = self.position
        dots = 0
        digits = 0

        while self.position < len(self.expression):
            symbol = self.expression[self.position]

            if symbol == ".":
                if dots == 1:
                    self.error("invalid number")
                dots += 1
            elif symbol.isdecimal():
                digits += 1
            else:
                break

            self.position += 1

        if digits == 0:
            self.position = start
            self.error("invalid number")

        return ExpressionNode(self.expression[start:self.position])


class Tab:
    def __init__(self, tab_id, parent, visits, idle, score):
        self.id = tab_id
        self.parent = parent
        self.visits = visits
        self.idle = idle
        self.base_score = score
        self.bonus = 0
        self.score = score
        self.active = True
        self.active_children = 0
        self.heap_index = -1


class TabRecord:
    def __init__(self, tab):
        self.id = tab.id
        self.tab = tab
        self.next = None


class TabStore:
    def __init__(self):
        self.first = None

    def find_record(self, tab_id):
        record = self.first

        while record is not None and record.id < tab_id:
            record = record.next

        if record is not None and record.id == tab_id:
            return record
        return None

    def find(self, tab_id):
        record = self.find_record(tab_id)
        if record is None:
            return None
        return record.tab

    def add(self, tab):
        record = TabRecord(tab)

        if self.first is None or tab.id < self.first.id:
            record.next = self.first
            self.first = record
            return

        previous = self.first

        while previous.next is not None and previous.next.id < tab.id:
            previous = previous.next

        record.next = previous.next
        previous.next = record

    def remove(self, tab_id):
        record = self.find_record(tab_id)
        record.tab = None


class MinHeap:
    def __init__(self):
        self.items = []

    def less(self, first, second):
        if first.score == second.score:
            return first.id < second.id
        return first.score < second.score

    def swap(self, a, b):
        temp = self.items[a]
        self.items[a] = self.items[b]
        self.items[b] = temp
        self.items[a].heap_index = a
        self.items[b].heap_index = b

    def up(self, index):
        while index > 0:
            parent = (index - 1) // 2

            if not self.less(self.items[index], self.items[parent]):
                break

            self.swap(index, parent)
            index = parent

    def down(self, index):
        size = len(self.items)

        while True:
            smallest = index
            left = 2 * index + 1
            right = left + 1

            if left < size and self.less(self.items[left], self.items[smallest]):
                smallest = left
            if right < size and self.less(self.items[right], self.items[smallest]):
                smallest = right

            if smallest == index:
                break

            self.swap(index, smallest)
            index = smallest

    def insert(self, tab):
        tab.heap_index = len(self.items)
        self.items.append(tab)
        self.up(tab.heap_index)

    def fix(self, index):
        if index > 0:
            parent = (index - 1) // 2
            if self.less(self.items[index], self.items[parent]):
                self.up(index)
                return
        self.down(index)

    def remove_at(self, index):
        removed = self.items[index]
        last = self.items.pop()

        if index < len(self.items):
            self.items[index] = last
            last.heap_index = index
            self.fix(index)

        removed.heap_index = -1
        return removed

    def remove(self, tab):
        return self.remove_at(tab.heap_index)

    def pop_min(self):
        return self.remove_at(0)

    def heapify(self):
        index = len(self.items) // 2 - 1

        while index >= 0:
            self.down(index)
            index -= 1


class PendingScore:
    def __init__(self, tab, idle, base, score):
        self.tab = tab
        self.idle = idle
        self.base = base
        self.score = score


class TabFlow:
    def __init__(self):
        self.formula = None
        self.tabs = TabStore()
        self.heap = MinHeap()

    def formula_command(self, expression):
        if self.formula is not None:
            raise ProjectError("formula has already been set")

        parser = ExpressionParser(expression)

        try:
            tree = parser.parse()
            preorder = tree.preorder()
            inorder = tree.inorder()
            postorder = tree.postorder()
        except RecursionError:
            parser.error("formula is too deeply nested")

        self.formula = tree

        print("Formula accepted.")
        print("  preorder : " + preorder)
        print("  inorder : " + inorder)
        print("  postorder: " + postorder)

    def get_field(self, text, name):
        prefix = name + "="
        if not text.startswith(prefix):
            raise ProjectError("expected " + name + "=value")
        return text[len(prefix):]

    def calculate(self, visits, idle):
        try:
            return self.formula.evaluate(visits, idle)
        except RecursionError:
            raise ProjectError("formula is too deeply nested")

    def open_tab(self, parts):
        if self.formula is None:
            raise ProjectError("set the formula before opening tabs")

        tab_id = read_integer(parts[1], "tab id")
        parent_id = read_integer(self.get_field(parts[2], "parent"), "parent id")
        visits = read_number(self.get_field(parts[3], "visits"), "visits")
        idle = read_number(self.get_field(parts[4], "idle"), "idle")

        if tab_id <= 0:
            raise ProjectError("tab id must be positive")
        if self.tabs.find_record(tab_id) is not None:
            raise ProjectError("tab id has already been used")
        if visits < 0 or idle < 0:
            raise ProjectError("visits and idle must be nonnegative")

        parent = None
        if parent_id != 0:
            parent = self.tabs.find(parent_id)
            if parent is None or not parent.active:
                raise ProjectError("parent must be an active tab")

        score = self.calculate(visits, idle)
        tab = Tab(tab_id, parent, visits, idle, score)

        self.tabs.add(tab)
        self.heap.insert(tab)

        if parent is not None:
            parent.active_children += 1

        print("Opened T" + str(tab.id) + " (score " + score_text(tab.score) + ")")

    def existing_tab(self, text):
        tab_id = read_integer(text, "tab id")
        tab = self.tabs.find(tab_id)
        if tab is None:
            raise ProjectError("tab does not exist")
        return tab

    def close_tab(self, text):
        tab = self.existing_tab(text)

        if tab.active:
            self.heap.remove(tab)
            if tab.parent is not None:
                tab.parent.active_children -= 1

        record = self.tabs.first

        while record is not None:
            child = record.tab

            if child is not None and child.parent is tab:
                child.parent = None

            record = record.next

        self.tabs.remove(tab.id)
        print("Closed T" + str(tab.id))

    def boost_tab(self, text, amount):
        tab = self.existing_tab(text)

        if not tab.active:
            raise ProjectError("cannot boost a suspended tab")

        points = read_number(amount, "points")
        old_score = tab.score
        new_bonus = finite(tab.bonus + points)
        new_score = finite(tab.base_score + new_bonus)

        tab.bonus = new_bonus
        tab.score = new_score
        self.heap.fix(tab.heap_index)

        print("Boosted T" + str(tab.id) + ": score " + score_text(old_score) + " -> " + score_text(new_score))

    def advance_idle(self, text):
        minutes = read_number(text, "idle time")

        if minutes < 0:
            raise ProjectError("idle time must be nonnegative")

        pending = []
        index = 0

        while index < len(self.heap.items):
            tab = self.heap.items[index]
            new_idle = finite(tab.idle + minutes)
            new_base = self.calculate(tab.visits, new_idle)
            new_score = finite(new_base + tab.bonus)

            pending.append(PendingScore(tab, new_idle, new_base, new_score))
            index += 1

        index = 0
        while index < len(pending):
            update = pending[index]
            update.tab.idle = update.idle
            update.tab.base_score = update.base
            update.tab.score = update.score
            index += 1

        self.heap.heapify()

        print("Idle time advanced by " + text + " minutes")

    def next_suspendable(self):
        blocked = []
        chosen = None

        while len(self.heap.items) > 0:
            tab = self.heap.pop_min()

            if tab.active_children == 0:
                chosen = tab
                break

            blocked.append(tab)

        index = 0
        while index < len(blocked):
            self.heap.insert(blocked[index])
            index += 1

        return chosen

    def suspend_tabs(self, text):
        count = read_integer(text, "suspend count")
        if count <= 0:
            raise ProjectError("suspend count must be positive")

        i = 1

        while i <= count:
            tab = self.next_suspendable()

            if tab is None:
                print("No more active tabs")
                break

            tab.active = False

            if tab.parent is not None:
                tab.parent.active_children -= 1

            print("Suspend " + str(i) + ": T" + str(tab.id) + " (score " + score_text(tab.score) + ")")
            i += 1

    def list_tabs(self):
        active = ""
        suspended = ""
        record = self.tabs.first

        while record is not None:
            tab = record.tab

            if tab is not None:
                if tab.active:
                    parent_id = 0
                    if tab.parent is not None:
                        parent_id = tab.parent.id

                    if active != "":
                        active += " | "

                    active += "T" + str(tab.id) + " score=" + score_text(tab.score) + " parent=" + str(parent_id)
                else:
                    if suspended != "":
                        suspended += ", "
                    suspended += "T" + str(tab.id)

            record = record.next

        if active == "":
            active = "none"
        if suspended == "":
            suspended = "none"

        print("Active:    " + active)
        print("Suspended: " + suspended)

    def check_count(self, parts, count):
        if len(parts) != count:
            raise ProjectError("wrong number of arguments for " + parts[0])

    def execute(self, line):
        parts = line.split()
        if len(parts) == 0:
            raise ProjectError("empty command")

        command = parts[0]

        if command == "FORMULA":
            expression = line.lstrip()[len(command):].strip()
            self.formula_command(expression)
        elif command == "OPEN":
            self.check_count(parts, 5)
            self.open_tab(parts)
        elif command == "CLOSE":
            self.check_count(parts, 2)
            self.close_tab(parts[1])
        elif command == "BOOST":
            self.check_count(parts, 3)
            self.boost_tab(parts[1], parts[2])
        elif command == "IDLE":
            self.check_count(parts, 2)
            self.advance_idle(parts[1])
        elif command == "SUSPEND":
            self.check_count(parts, 2)
            self.suspend_tabs(parts[1])
        elif command == "LIST":
            self.check_count(parts, 1)
            self.list_tabs()
        elif command == "END":
            self.check_count(parts, 1)
            print("Session ended.")
            return False
        else:
            raise ProjectError("unknown command")

        return True


def main():
    app = TabFlow()

    while True:
        try:
            line = input()
        except EOFError:
            break

        try:
            if not app.execute(line):
                break
        except ProjectError as error:
            print("Error: " + str(error))


if __name__ == "__main__":
    main()
