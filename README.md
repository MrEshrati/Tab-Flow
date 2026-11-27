# TabFlow-Suspend

TabFlow-Suspend is an interactive Python program that simulates how a browser can decide which tabs to suspend when memory is limited. It uses an expression tree to calculate tab scores and an indexed binary min-heap to choose the least important eligible tab.

## Features

- Custom expression parser and tree supporting `visits`, `idle`, decimal numbers, parentheses, arithmetic operators, exponentiation, and unary negation.
- Preorder, inorder, and postorder traversals of the scoring formula.
- Indexed min-heap with insertion, removal, score updates, and bottom-up heap rebuilding.
- Parent-child dependencies: a tab cannot be suspended while any of its children are active.
- Session-wide unique tab IDs, persistent bonus scores, and atomic idle-time updates.
- Interactive input validation and error messages that leave the session unchanged when a command fails.

## Getting started

Python 3 is the only requirement. No third-party packages are needed.

```bash
git clone https://github.com/MrEshrati/Tab-Flow.git
cd Tab-Flow
python3 main.py
```

Commands can also be supplied through standard input:

```bash
python3 main.py < commands.txt
```

## Commands

| Command | Description |
| --- | --- |
| `FORMULA <expression>` | Set the scoring formula once, before opening tabs. |
| `OPEN <id> parent=<p> visits=<v> idle=<m>` | Open an active tab; use `parent=0` for a tab without a parent. |
| `CLOSE <id>` | Close an existing tab and detach its children. |
| `BOOST <id> <points>` | Add points to an active tab's bonus score; negative points are allowed. |
| `IDLE <m>` | Advance idle time for all active tabs and recalculate their scores. |
| `SUSPEND <k>` | Suspend up to `k` eligible tabs, in ascending score order. |
| `LIST` | Display active and suspended tabs in ascending ID order. |
| `END` | End the session. |

## Example

Input:

```text
FORMULA visits * 3 - idle
OPEN 1 parent=0 visits=1 idle=20
OPEN 2 parent=1 visits=3 idle=4
SUSPEND 2
LIST
END
```

Output:

```text
Formula accepted.
  preorder : - * visits 3 idle
  inorder : ((visits * 3) - idle)
  postorder: visits 3 * idle -
Opened T1 (score -17)
Opened T2 (score 5)
Suspend 1: T2 (score 5)
Suspend 2: T1 (score -17)
Active:    none
Suspended: T1, T2
Session ended.
```

Although `T1` has a lower score, it must wait until its active child `T2` is suspended.

## Implementation

The data structures are implemented from scratch in `main.py`. Python lists are used only as arrays; no built-in heap, dictionary, set, or expression evaluator is used.

| Component | Purpose |
| --- | --- |
| `ExpressionNode` and `ExpressionParser` | Build, traverse, and evaluate the expression tree. |
| `Tab` and `TabStore` | Track tab state, relationships, and previously used IDs in a linked structure. |
| `MinHeap` | Maintain active tabs ordered by score, then by ID, with indexed heap operations. |
| `TabFlow` | Process commands and coordinate the expression tree, heap, and tab store. |

Heap insertion, indexed deletion, and score adjustment take `O(log n)` for the heap operation itself. An idle-time update evaluates all active tabs before committing their new scores, then rebuilds the heap in `O(n)` time. Tab lookup uses the linked store, and suspension temporarily removes blocked tabs until an eligible minimum is found.

## Validation

The implementation was checked against both assignment sample sessions, including exact output formatting, and tested with randomized tab operations to verify heap ordering, heap indices, parent-child dependencies, and session state consistency.
