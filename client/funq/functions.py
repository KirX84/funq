# from dataclasses import dataclass
# import Classes
# import funq
import operator
import re



# from funq.client import FunqClient

# from funq.testcase import FunqTestCase


# client = FunqClient("127.0.0.1", 9999)

client_ = None
widgets_ = None
test_print_fpw = False

#***************** Стандартные(типа печати словаря) ********************
def print_dict(dict_):
    for key_ in dict_:
        print(key_ + ": ", dict_[key_])

def find_node_with_key(dict_, key):
    """
    Возвращает первый узел (dict), в котором есть ключ `key`.
    Если не найдено — None.
    """
    if not isinstance(dict_, dict):
        print("Это не dict!")
        return None

    if key in dict_:
        return dict_[key]

    for name, node in dict_.items():
        if not isinstance(node, dict):
            continue
        children = node.get("children")
        if children:
            found = find_node_with_key(children, key)
            if found is not None:
                return found
    return None

#*************************************************************************
_MISSING = object()

# свойства, которые лежат в узле дерева (widgets_loc[name]), а не в properties()
NODE_FIELDS = {"classes"}

# (actual — что лежит в props, expected — что ожидаем)
COMPARATORS = {
    "eq":         operator.eq,                                    # actual == expected
    "ne":         operator.ne,                                    # actual != expected
    "in":         lambda a, e: a in e,                            # actual ∈ expected (список/строка)
    "not_in":     lambda a, e: a not in e,                        # actual ∉ expected
    "contains":   lambda a, e: e in a,                            # expected ∈ actual (подстрока/элемент)
    "startswith": lambda a, e: isinstance(a, str) and a.startswith(e),
    "endswith":   lambda a, e: isinstance(a, str) and a.endswith(e),
    "regex":      lambda a, e: re.search(e, str(a)) is not None,
    "gt":         operator.gt,
    "ge":         operator.ge,
    "lt":         operator.lt,
    "le":         operator.le,
}


def _is_match(actual, expected):
    """Сравнивает одно фактическое значение с ожиданием."""
    # 1) пользовательский предикат
    if callable(expected):
        return bool(expected(actual))
    # 2) (оператор, значение) — например ("in", ["A", "B"])
    if (isinstance(expected, tuple)
            and len(expected) == 2
            and isinstance(expected[0], str)
            and expected[0] in COMPARATORS):
        return bool(COMPARATORS[expected[0]](actual, expected[1]))
    # 3) обычное значение — равенство
    return actual == expected

def _resolve_actual(node, props, prop_name):
    """Возвращает фактическое значение свойства или _MISSING."""
    if prop_name in NODE_FIELDS:
        return node.get(prop_name, _MISSING)
    return props.get(prop_name, _MISSING)


def _matches_all(node, props, expected):
    for p, v in expected.items():
        # print("v", v, "p", p)
        actual = _resolve_actual(node, props, p)
        # print("actual", actual)
        if actual is _MISSING:
            return False
        if not _is_match(actual, v):
            return False
    # print("!!!FOUND")
    return True

# Возвращает список путей виджетов, где свойство = target
def find_path_widget(widgets_loc, expected):
    """
    expected: dict {prop_name: ожидание}
      ожидание — любое из:
        * простое значение           → ==
        * (оператор, значение)       → см. COMPARATORS
        * callable(actual) -> bool   → свой предикат
    """

    result_ = []
    if not isinstance(expected, dict):
        print("expected не dict!")
        return result_
    for name, node in widgets_loc.items():
        # print(f"result {result_!r}")
        # print(f"name {name!r} node={node!r}")
        path_to_widget = node["path"]

        if test_print_fpw:
            print(path_to_widget)

        try:
            curr_widget = client_.widget(path=path_to_widget, wait_active=False)
        except funq.errors.FunqError:
            continue

        props = curr_widget.properties()

        if test_print_fpw:
            print(props)
            print(node)

        if _matches_all(node, props, expected):
            # if path_to_widget in result_:
                # print(f"[DUP direct] {path_to_widget!r}  source_name={name!r} path_to_widget={path_to_widget!r}")

            # len_ = len(result_)
            # if("groupBoxSKandProjection_2" in path_to_widget):
                # print("append")
                # print(f"name {name!r} node={node!r}")
                # print(f"len(result_) {len_!r} path_to_widget={path_to_widget!r} result_ {result_!r} ")
                # print(f"path_to_widget {path_to_widget!r}")
            result_.append(path_to_widget)
        else:
            children = node.get("children")
            if children:
                # fpw =
                # for p in fpw:
                #     if p in result_:
                #         print(f"[DUP recursive] {p!r}  via children of {name!r}")
                result_ += find_path_widget(children, expected)
                # if len(fpw) > 0 and "groupBoxSKandProjection_2" in path_to_widget:
                #     len_ = len(result_)
                #     print(f"name {name!r} node={node!r}")
                #     print(f"len(result_) {len_!r} path_to_widget={path_to_widget!r} result_ {result_!r} ")
                #     print(f"fpw {fpw!r}")

    return list(dict.fromkeys(result_))



#******************* Функции получения виджетов ************************++

def get_qwidget_by_parent_path(parent_path, target_class):
    result_ = []
    list_widget_paths = find_path_widget(widgets_, {"class": ["in", target_class]})
    prefix = parent_path + "::"
    for path in list_widget_paths:
        if path.startswith(prefix):
            result_.append(path)
    return result_
