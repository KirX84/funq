from . import functions
from . import errors
# import funq

class Qwidget():
    def __init__(self, test_case, path, parent_path="", x = -1, y = -1, wait_active=False):
        # print("parent_path" , parent_path)
        if functions.client_ is None:
            test_case.fail("functions.client_ не инициализирован (вызван setUp?)")
        self.path = path
        if parent_path != "" and parent_path not in self.get_parent_path():
            # print("no parent_path")
            self.widget = None
            return
        # print(functions.widgets_)
        name = self.path.rsplit("::", 1)[1]

        props = functions.find_node_with_key(functions.widgets_, name)
        if props is None:
            self.widget = None
            return

        if not x == -1 and x != props['x']:
            self.widget = None
            return
        if not y == -1 and y != props['y']:
            self.widget = None
            return
        try:
            self.widget = functions.client_.widget(path=path, wait_active=wait_active)
        except errors.FunqError:
            self.widget = None
        self.test_case = test_case

    def click(self):
        if self.widget is None:
            self.test_case.fail(f'Widget не создан')
        self.widget.click()

    def get_parent_path(self):
        return self.path.rsplit("::", 1)[0]
        

class Qbutton(Qwidget):
    def __init__(self, test_case, text, type_, parent_path="", x = -1, y = -1):
        self.type = type_
        list_path = functions.find_path_widget(functions.widgets_, {"text": text}) or []
        if not list_path:
            test_case.fail(f'Нет Widget с properties text = "{text}"')

        for path in list_path:
            super().__init__(test_case, path, parent_path, x, y)
            if self.widget and type_ in self.widget.classes:
                return

        test_case.fail(f'Нет {type_} с текстом "{text}"')


class Qpushbutton(Qbutton):
    def __init__(self, test_case, text, parent_path="", x = -1, y = -1):
        super().__init__(test_case, text, "QPushButton", parent_path, x, y)


class Qtoolbutton(Qbutton):
    def __init__(self, test_case, text, parent_path="", x = -1, y = -1):
        super().__init__(test_case, text, "QToolButton", parent_path, x, y)

class Qradiobutton(Qbutton):
    def __init__(self, test_case, text, parent_path="", x = -1, y = -1):
        super().__init__(test_case, text, "QRadioButton", parent_path, x, y)

    # def click(self):
    #     # Вместо простого self.widget.click() добавьте диагностику
    #     # print(self.widget.properties())
    #     # # или более прицельно:
    #     # props = self.widget.properties()
    #     # print(f"Visible: {props.get('visible')}, Enabled: {props.get('enabled')}, Class: {props.get('class')}")
    #     # self.widget.click()  # Теперь клик
    #     # self.widget.click(wait_for_enabled=0)
    #     # Вызов слота setChecked(bool) с параметром True
    #     # self.widget.call_slot('click')
    #     self.widget.set_property('checked', True)
    #     # self.widget.set_property('down', True)
    #     # self.widget.set_property('focus', True)
    #     # if self.widget.properties()["checked"]:
    #     #     self.widget.set_properties(checked=True)


class Qtablewidget(Qwidget):
    def __init__(self, test_case, path_to_parent, text_header, horizontal=True):
        table_widget_path = functions.find_path_widget(functions.widgets_, {"classes": ("contains", "QTableWidget")})
        # table_widget_path = functions.get_qwidget_by_parent_path(path_to_parent, "QTableWidget")

        if len(table_widget_path) == 0:
            test_case.fail(f'Нет ни одного QTableWidget с родителем по указанному пути')
        for path in table_widget_path:
            # print(path)
            super().__init__(test_case, path)
            if not self.widget:
                continue
            if horizontal:
                try:
                    self.headers = self.widget.horizontal_header().header_texts()
                except errors.TimeOutError:
                    continue
            else:
                try:
                    self.headers = self.widget.vertical_header().header_texts()
                except errors.TimeOutError:
                    continue
            if text_header in self.headers:
                return
        test_case.fail(
            f'Нет QTableWidget с родителем "{path_to_parent}" '
            f'и хедером "{text_header}"')

    def get_table_headers(self):
        if not self.widget:
            self.test_case.fail(f'Widget не создан')
        return self.headers

    def get_table_header_id(self, text_header):
        if not self.widget:
            self.test_case.fail(f'Widget не создан')
        row_ = 0
        for h in self.headers:
            if h == text_header:
                break
            else:
                row_ += 1
        if row_ == len(self.headers):
            self.test_case.fail(f'Хедер не найден')
        return row_

    def get_table_row_count(self):
        if not self.widget:
            self.test_case.fail(f'Widget не создан')
        return self.widget.properties()["rowCount"]

    def get_table_col_count(self):
        if not self.widget:
            self.test_case.fail(f'Widget не создан')
        return self.widget.properties()["columnCount"]

    def get_table_cell(self, row_, col_):
        if not self.widget:
            self.test_case.fail(f'Widget не создан')
        items = list(self.widget.model().items().iter())
        for item in items:
            if item.row == row_ and item.column == col_:
                return item.value
        self.test_case.fail(f'Нет ячейки с такими номерами столбца и строки')

    def get_count_filled_rows(self):
        if not self.widget:
            self.test_case.fail(f'Widget не создан')
        filled_rows_anw = self.widget.client.send_command('get_tab_text', oid=self.widget.oid)
        if filled_rows_anw["error"] == "":
            self.test_case.fail(f'Ошибка при получении количества заполненных строк')
        print(filled_rows_anw)
        return filled_rows_anw["count"]


class Qtabwidget(Qwidget):
    def __init__(self, test_case, text_tab):
        tab_widget_path = functions.find_path_widget(functions.widgets_, {"classes": ("contains", "QTabWidget")})
        if len(tab_widget_path) == 0:
            test_case.fail(f'Нет ни одного QTabWidget')
        for path in tab_widget_path:
            super().__init__(test_case, path)
            if not self.widget:
                continue
            count = self.widget.properties()["count"]
            for it in range(count):
                tab_prop = self.widget.client.send_command('get_tab_text', oid=self.widget.oid, index=it)
                if tab_prop['text'] == text_tab:
                    return
        test_case.fail(f'Нет QTabWidget с вкладкой с text = "' + text_tab + '"')

    def get_tab_index(self, text_tab):
        if self.widget:
            count = self.widget.properties()["count"]
            for it in range(count):
                tab_json = self.widget.client.send_command('get_tab_text', oid=self.widget.oid, index=it)
                if tab_json['text'] == text_tab:
                    return it
            self.test_case.fail(f'Нет вкладки с текстом "{text_tab}"')
        else:
            self.test_case.fail(f'Widget не создан')

    def set_current_tab(self, tab_text):
        if not self.widget:
            self.test_case.fail(f'Widget не создан')
        index = self.get_tab_index(tab_text)
        self.widget.set_property("currentIndex", index)

    def get_current_tab_path(self):
        if not self.widget:
            self.test_case.fail(f'Widget не создан')
        current_widget_answ = self.widget.client.send_command('get_current_tab_path', oid=self.widget.oid)
        if current_widget_answ.get('error'):
            self.test_case.fail(current_widget_answ['error'])
        return current_widget_answ['path']


class QgroupBox(Qwidget):
    def __init__(self, test_case, text_, parent_path="", x = -1, y = -1):
        list_path = functions.find_path_widget(
            functions.widgets_, {"title": text_, "classes":("contains", "QGroupBox")}) or []
        if not list_path:
            test_case.fail(f'Нет QGroupBox с properties title = "{text_}"')

        found = False
        for path in list_path:
            print(path)
            super().__init__(test_case, path, parent_path, x, y)
            if self.widget is not None:
                if found:
                    test_case.fail(f'Несклько QGroupBox с текстом "{text_}" с путем к родителю {parent_path}"')
                found = True
