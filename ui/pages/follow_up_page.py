import json
import os

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QAbstractItemView, QStyledItemDelegate, QMessageBox, QCompleter, QFileDialog,
    QGroupBox, QListWidget
)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QGuiApplication, QColor, QBrush
import qtawesome


class EditorDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index):
        background = index.data(Qt.ItemDataRole.BackgroundRole)
        if isinstance(background, QBrush):
            painter.save()
            painter.fillRect(option.rect, background)

            foreground = index.data(Qt.ItemDataRole.ForegroundRole)
            if isinstance(foreground, QBrush):
                painter.setPen(foreground.color())
            else:
                painter.setPen(option.palette.text().color())

            texto = str(index.data(Qt.ItemDataRole.DisplayRole) or "")
            texto_rect = option.rect.adjusted(4, 0, -4, 0)
            painter.drawText(
                texto_rect,
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                texto,
            )
            painter.restore()
            return

        super().paint(painter, option, index)

    def sizeHint(self, option, index):
        base = super().sizeHint(option, index)
        return QSize(base.width(), max(base.height(), 34))

    def createEditor(self, parent, option, index):
        editor = super().createEditor(parent, option, index)
        if isinstance(editor, QLineEdit):
            editor.setMinimumHeight(34)
            editor.setStyleSheet("padding: 4px 8px;")
        return editor


def _caminho_json():
    import config
    base = config.obter_caminho_jsons()
    if not base:
        return ""
    return os.path.normpath(os.path.join(base, "Almox", "ControlePedidos", "FollowUp", "FollowUp.json"))


def _caminho_fornecedores_json():
    import config
    base = config.obter_caminho_jsons()
    if not base:
        return ""
    return os.path.normpath(os.path.join(base, "Almox", "Fornecedores", "fornecedores.json"))


class FollowUpConfigPage(QWidget):
    def __init__(self):
        super().__init__()
        self._carregando = False
        self._setup_ui()
        self._carregar_fornecedores()

    def showEvent(self, event):
        super().showEvent(event)
        self._carregar_fornecedores()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        titulo = QLabel("Configurações do Follow-up")
        titulo.setObjectName("pageTitle")
        layout.addWidget(titulo)

        btn_voltar = QPushButton("Voltar ao Follow-up")
        btn_voltar.setFixedHeight(34)
        btn_voltar.clicked.connect(self._voltar)
        layout.addWidget(btn_voltar)

        listas_layout = QHBoxLayout()
        listas_layout.setSpacing(12)

        self.lista_15_dias = self._criar_lista("15 dias")
        self.lista_30_dias = self._criar_lista("30 dias")
        self.lista_sem_previsao = self._criar_lista("Sem previsão")

        listas_layout.addWidget(self.lista_15_dias)
        listas_layout.addWidget(self.lista_30_dias)
        listas_layout.addWidget(self.lista_sem_previsao)
        layout.addLayout(listas_layout)

        btn_salvar = QPushButton("Salvar")
        btn_salvar.setFixedHeight(34)
        btn_salvar.clicked.connect(self._salvar)
        layout.addWidget(btn_salvar)

    def _criar_lista(self, titulo):
        grupo = QGroupBox(titulo)
        layout = QVBoxLayout(grupo)
        layout.setContentsMargins(8, 8, 8, 8)

        lista = QListWidget()
        lista.setAlternatingRowColors(True)
        lista.setDragEnabled(True)
        lista.setAcceptDrops(True)
        lista.setDragDropMode(QAbstractItemView.DragDropMode.DragDrop)
        lista.setDefaultDropAction(Qt.DropAction.MoveAction)
        lista.model().rowsInserted.connect(self._salvar_automaticamente)
        lista.model().rowsRemoved.connect(self._salvar_automaticamente)
        lista.model().rowsMoved.connect(self._salvar_automaticamente)
        layout.addWidget(lista)

        grupo.lista = lista
        return grupo

    def _carregar_fornecedores(self):
        self._carregando = True
        self.lista_15_dias.lista.clear()
        self.lista_30_dias.lista.clear()
        self.lista_sem_previsao.lista.clear()
        caminho = _caminho_fornecedores_json()
        if not caminho or not os.path.isfile(caminho):
            self._carregando = False
            return

        try:
            with open(caminho, "r", encoding="utf-8") as f:
                dados = json.load(f)
        except (json.JSONDecodeError, OSError):
            self._carregando = False
            return

        nomes = sorted(
            {
                str(item.get("fornecedor", "")).strip()
                for item in dados
                if str(item.get("fornecedor", "")).strip()
            },
            key=str.lower,
        )
        self.lista_15_dias.lista.addItems(nomes)

        import config
        config_follow_up = config.obter_config_follow_up()
        listas = {
            "15_dias": self.lista_15_dias.lista,
            "30_dias": self.lista_30_dias.lista,
            "sem_previsao": self.lista_sem_previsao.lista,
        }
        for categoria, lista in listas.items():
            for nome in config_follow_up[categoria]:
                itens = self.lista_15_dias.lista.findItems(nome, Qt.MatchFlag.MatchExactly)
                if itens:
                    item = itens[0]
                    self.lista_15_dias.lista.takeItem(self.lista_15_dias.lista.row(item))
                    lista.addItem(nome)
        self._carregando = False
        self._salvar_silencioso()

    def _salvar(self):
        self._salvar_silencioso()
        QMessageBox.information(self, "Sucesso", "Configurações do Follow-up salvas.")

    def _salvar_automaticamente(self, *args):
        if not self._carregando:
            self._salvar_silencioso()

    def _salvar_silencioso(self):
        import config
        config.definir_config_follow_up({
            "15_dias": [
                self.lista_15_dias.lista.item(i).text()
                for i in range(self.lista_15_dias.lista.count())
            ],
            "30_dias": [
                self.lista_30_dias.lista.item(i).text()
                for i in range(self.lista_30_dias.lista.count())
            ],
            "sem_previsao": [
                self.lista_sem_previsao.lista.item(i).text()
                for i in range(self.lista_sem_previsao.lista.count())
            ],
        })

    def _voltar(self):
        self._salvar_silencioso()
        main_win = self.window()
        if main_win and hasattr(main_win, "_switch_tab"):
            main_win._switch_tab("follow_up")


class FollowUpPage(QWidget):
    COLUNAS = [
        "Fornecedor", "Data prog", "N pedido", "Data DPP", "DPP", "Kardex", "Código",
        "Qtde programada",
        "Qtde entregue", "Qtde pendente",
    ]

    def __init__(self):
        super().__init__()
        self.dados = []
        self._setup_ui()
        self._carregar_dados()

    def showEvent(self, event):
        super().showEvent(event)
        self._carregar_dados()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 32, 32, 32)
        layout.setSpacing(16)

        card = QWidget()
        card.setObjectName("pageCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(28, 28, 28, 28)
        card_layout.setSpacing(16)

        titulo = QLabel("Follow-up")
        titulo.setObjectName("pageTitle")
        card_layout.addWidget(titulo)

        linha_top = QHBoxLayout()
        linha_top.setSpacing(8)

        self.campo_filtro = QLineEdit()
        self.campo_filtro.setPlaceholderText("Pesquisar...")
        self.campo_filtro.setFixedHeight(34)
        self.campo_filtro.setFixedWidth(200)
        self.campo_filtro.setStyleSheet("padding: 2px 8px;")
        self.campo_filtro.textChanged.connect(self._aplicar_filtro)
        linha_top.addWidget(self.campo_filtro)

        self.btn_exportar = QPushButton("Exportar Excel")
        self.btn_exportar.setFixedHeight(30)
        self.btn_exportar.clicked.connect(self._exportar_excel)
        linha_top.addWidget(self.btn_exportar)

        self.btn_email = QPushButton("Enviar por Email")
        self.btn_email.setFixedHeight(30)
        self.btn_email.clicked.connect(self._enviar_email)
        linha_top.addWidget(self.btn_email)

        self.btn_config = QPushButton(qtawesome.icon('fa6s.gear', color='#64748b'), "")
        self.btn_config.setObjectName("btnGhost")
        self.btn_config.setFixedSize(34, 34)
        self.btn_config.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_config.setToolTip("Configurações do Follow-up")
        self.btn_config.clicked.connect(self._abrir_configuracoes)
        linha_top.addWidget(self.btn_config)

        self.label_contador = QLabel("0 itens")
        self.label_contador.setObjectName("statusLabel")
        linha_top.addWidget(self.label_contador)

        linha_top.addStretch()
        card_layout.addLayout(linha_top)

        self.tabela = QTableWidget(0, len(self.COLUNAS))
        self.tabela.setHorizontalHeaderLabels(self.COLUNAS)
        header = self.tabela.horizontalHeader()
        header.setStyleSheet(
            "QHeaderView::section {"
            "  font-size: 9px;"
            "  font-weight: 600;"
            "  background-color: #f8fafc;"
            "  color: #64748b;"
            "  text-transform: uppercase;"
            "  letter-spacing: 0.5px;"
            "  padding: 8px 12px;"
            "  border: none;"
            "  border-bottom: 2px solid #e2e8f0;"
            "}"
        )
        header.setStretchLastSection(False)
        for c in range(self.tabela.columnCount()):
            header.setSectionResizeMode(c, QHeaderView.ResizeMode.Interactive)
            nome_col = self.COLUNAS[c]
            if nome_col == "Fornecedor": largura = 180
            elif nome_col == "Data prog": largura = 90
            elif nome_col == "N pedido": largura = 80
            elif nome_col == "Data DPP": largura = 90
            elif nome_col == "DPP": largura = 80
            elif nome_col == "Kardex": largura = 150
            elif nome_col == "Código": largura = 180
            else: largura = 100
            header.resizeSection(c, largura)
        self.tabela.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
        self.tabela.setEditTriggers(QAbstractItemView.EditTrigger.DoubleClicked)
        self.tabela.setAlternatingRowColors(False)
        self.tabela.verticalHeader().setDefaultSectionSize(28)
        self.tabela.verticalHeader().setMinimumSectionSize(24)
        self.tabela.verticalHeader().setVisible(False)
        self.tabela.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.tabela.setItemDelegate(EditorDelegate(self.tabela))
        self.tabela.setVisible(True)
        card_layout.addWidget(self.tabela)

        layout.addWidget(card)

    def _abrir_configuracoes(self):
        main_win = self.window()
        if main_win and hasattr(main_win, "pages"):
            config_page = main_win.pages.get("follow_up_config")
            if config_page and hasattr(main_win, "stacked"):
                main_win.stacked.setCurrentWidget(config_page)

    def _popular_tabela(self):
        self.tabela.setVisible(True)
        self.tabela.blockSignals(True)
        self.tabela.setRowCount(0)
        filtro_texto = self.campo_filtro.text().strip().lower()
        
        import re
        def _sort_key(item):
            n_pedido = str(item.get("N do pedido", ""))
            return [int(c) if c.isdigit() else c.lower() for c in re.split(r'(\d+)', n_pedido)]
            
        dados_ordenados = sorted(self.dados, key=_sort_key)
        
        for item in dados_ordenados:
            if filtro_texto:
                texto = " ".join(str(v) for v in item.values()).lower()
                if filtro_texto not in texto:
                    continue
            row = self.tabela.rowCount()
            self.tabela.insertRow(row)
            linha_vermelha = self._linha_deve_ficar_vermelha(item)
            for col, chave in enumerate(self.COLUNAS):
                chave_dado = "N do pedido" if chave == "N pedido" else chave
                valor = str(item.get(chave_dado, ""))
                cell = QTableWidgetItem(valor)
                cell.setFlags(cell.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if linha_vermelha:
                    cell.setData(Qt.ItemDataRole.BackgroundRole, QBrush(QColor("#dc2626")))
                    cell.setData(Qt.ItemDataRole.ForegroundRole, QBrush(QColor("#ffffff")))
                self.tabela.setItem(row, col, cell)
        self.tabela.blockSignals(False)
        self.label_contador.setText(f"{self.tabela.rowCount()} itens")

    def _linha_deve_ficar_vermelha(self, item):
        import config
        from datetime import datetime

        fornecedor = str(item.get("Fornecedor", "")).strip()
        if not fornecedor:
            return False

        config_follow_up = config.obter_config_follow_up()
        fornecedor_normalizado = fornecedor.casefold()

        def fornecedor_na_lista(categoria):
            return any(
                fornecedor_normalizado.startswith(nome.casefold().strip())
                for nome in config_follow_up[categoria]
                if nome.strip()
            )

        data_prog = str(item.get("Data prog", "")).strip()
        if not data_prog:
            return fornecedor_na_lista("sem_previsao")

        try:
            formato = "%d/%m/%y" if len(data_prog.split("/")[-1]) == 2 else "%d/%m/%Y"
            data = datetime.strptime(data_prog, formato)
        except (ValueError, IndexError):
            return fornecedor_na_lista("sem_previsao")

        dias = (datetime.now() - data).days
        if dias > 30 and fornecedor_na_lista("30_dias"):
            return True
        if dias > 15 and fornecedor_na_lista("15_dias"):
            return True
        return False

    def atualizar_dados(self, dados):
        import copy
        self.dados = copy.deepcopy(dados)
        
        try:
            main_win = self.window()
            if main_win and hasattr(main_win, "pages"):
                ctrl_page = main_win.pages.get("controle_pedidos")
                if ctrl_page and hasattr(ctrl_page, "dados"):
                    dpp_map = {}
                    for item in ctrl_page.dados:
                        nome = item.get("nome", "").strip()
                        if nome:
                            pc = nome.split(" ")[0].strip()
                            dpp = item.get("dpp", "").strip()
                            data_dpp = item.get("data dpp", "").strip()
                            if dpp or data_dpp:
                                dpp_map[pc] = {
                                    "dpp": dpp,
                                    "data_dpp": data_dpp,
                                }
                    
                    for item in self.dados:
                        n_pedido = item.get("N do pedido", "").strip()
                        if n_pedido and n_pedido in dpp_map:
                            item["DPP"] = dpp_map[n_pedido]["dpp"]
                            item["Data DPP"] = dpp_map[n_pedido]["data_dpp"]
        except Exception:
            pass

        self._atualizar_completer()
        self._popular_tabela()
        self._salvar_follow_up()

    def _salvar_follow_up(self):
        import config
        base = config.obter_caminho_jsons()
        if not base:
            config.avisar_sem_pasta(self)
            return
        pasta_json = os.path.normpath(os.path.join(base, "Almox", "ControlePedidos", "FollowUp"))
        os.makedirs(pasta_json, exist_ok=True)
        caminho_arquivo = os.path.join(pasta_json, "FollowUp.json")
        with open(caminho_arquivo, "w", encoding="utf-8") as f:
            json.dump(self.dados, f, ensure_ascii=False, indent=2)

    def _carregar_dados(self):
        try:
            caminho = _caminho_json()
            if caminho and os.path.isfile(caminho):
                with open(caminho, "r", encoding="utf-8") as f:
                    self.dados = json.load(f)
            else:
                self.dados = []
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            self.dados = []
        self.tabela.setVisible(True)
        self._atualizar_completer()
        self._popular_tabela()

    def _aplicar_filtro(self):
        self.tabela.setVisible(True)
        self._popular_tabela()

    def _atualizar_completer(self):
        fornecedores = sorted(list(set(
            str(item.get("Fornecedor", "")).strip() for item in self.dados if str(item.get("Fornecedor", "")).strip()
        )))
        completer = QCompleter(fornecedores, self)
        completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        completer.setFilterMode(Qt.MatchFlag.MatchContains)
        self.campo_filtro.setCompleter(completer)

    def _exportar_excel(self):
        try:
            import pandas as pd
        except ImportError:
            QMessageBox.warning(self, "Aviso", "Biblioteca pandas não encontrada. Instale-a para exportar.")
            return

        colunas_desejadas = ["DPP", "Kardex", "Código", "Qtde programada", "Qtde entregue", "Qtde pendente"]
        colunas_exportacao = ["DPP", "KARDEX", "CÓDIGO", "PROGRAMADO", "ENTREGUE", "PENDENTE"]
        colunas_indices = []
        for col in colunas_desejadas:
            if col in self.COLUNAS:
                colunas_indices.append(self.COLUNAS.index(col))
            else:
                colunas_indices.append(-1)

        dados_exportar = []
        for row in range(self.tabela.rowCount()):
            linha_dados = []
            for col_idx in colunas_indices:
                if col_idx != -1:
                    item = self.tabela.item(row, col_idx)
                    linha_dados.append(item.text() if item else "")
                else:
                    linha_dados.append("")
            dados_exportar.append(linha_dados)

        df = pd.DataFrame(dados_exportar, columns=colunas_exportacao)

        fornecedores_tabela = set()
        col_fornecedor_idx = self.COLUNAS.index("Fornecedor") if "Fornecedor" in self.COLUNAS else -1
        
        if col_fornecedor_idx != -1:
            for row in range(self.tabela.rowCount()):
                item_forn = self.tabela.item(row, col_fornecedor_idx)
                if item_forn:
                    forn_texto = item_forn.text().strip()
                    if forn_texto:
                        fornecedores_tabela.add(forn_texto)

        if len(fornecedores_tabela) == 1:
            fornecedor_unico = fornecedores_tabela.pop()
            import re
            fornecedor_limpo = re.sub(r'[\\/*?:"<>|]', "", fornecedor_unico)
            nome_arquivo = f"Ordens abertas {fornecedor_limpo}.xlsx"
        else:
            nome_arquivo = "Ordens abertas.xlsx"
            
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders")
            desktop_path = winreg.QueryValueEx(key, "Desktop")[0]
        except Exception:
            desktop_path = os.path.join(os.path.expanduser("~"), "Desktop")
            
        caminho_padrao = os.path.join(desktop_path, nome_arquivo)

        caminho, _ = QFileDialog.getSaveFileName(self, "Exportar para Excel", caminho_padrao, "Excel Files (*.xlsx)")
        if caminho:
            if not caminho.endswith(".xlsx"):
                caminho += ".xlsx"
            try:
                from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
                
                with pd.ExcelWriter(caminho, engine='openpyxl') as writer:
                    df.to_excel(writer, index=False)
                    worksheet = writer.sheets['Sheet1']
                    
                    header_fill = PatternFill(start_color="0070C0", end_color="0070C0", fill_type="solid") # Azul
                    header_font = Font(color="FFFFFF", bold=True)
                    center_alignment = Alignment(horizontal="center", vertical="center")
                    thin_border = Border(
                        left=Side(style='thin'), 
                        right=Side(style='thin'), 
                        top=Side(style='thin'), 
                        bottom=Side(style='thin')
                    )

                    for col_num, value in enumerate(df.columns.values):
                        cell = worksheet.cell(row=1, column=col_num + 1)
                        cell.fill = header_fill
                        cell.font = header_font
                        cell.alignment = center_alignment
                        cell.border = thin_border
                        # Ajustar largura da coluna
                        column_letter = cell.column_letter
                        worksheet.column_dimensions[column_letter].width = 15

                    for row_num in range(len(df)):
                        for col_num in range(len(df.columns)):
                            cell = worksheet.cell(row=row_num + 2, column=col_num + 1)
                            cell.alignment = center_alignment
                            cell.border = thin_border
                            
                QMessageBox.information(self, "Sucesso", "Dados exportados com sucesso!")
            except Exception as e:
                QMessageBox.critical(self, "Erro", f"Ocorreu um erro ao exportar: {str(e)}")

    def _enviar_email(self):
        try:
            import win32com.client as win32
        except ImportError:
            QMessageBox.warning(self, "Aviso", "Biblioteca pywin32 não encontrada para integrar com o Outlook.")
            return

        colunas_desejadas = ["DPP", "Kardex", "Código", "Qtde programada", "Qtde entregue", "Qtde pendente"]
        colunas_exportacao = ["DPP", "KARDEX", "CÓDIGO", "PROGRAMADO", "ENTREGUE", "PENDENTE"]
        colunas_indices = []
        for col in colunas_desejadas:
            if col in self.COLUNAS:
                colunas_indices.append(self.COLUNAS.index(col))
            else:
                colunas_indices.append(-1)

        # Construir tabela HTML
        html = [
            "<html><head><meta charset='utf-8'></head><body>",
            "<!--StartFragment-->",
            "<p style='font-family: Arial, sans-serif;'>Olá,<br><br>Segue a tabela de follow-up:</p>",
            "<table border='1' cellpadding='0' cellspacing='0' style='border-collapse: collapse; font-family: Arial, sans-serif; font-size: 11px; line-height: 1.0;'>"
        ]
        
        html.append("<tr>")
        for col_name in colunas_exportacao:
            html.append(f"<th bgcolor='#0070C0' align='center' style='background-color: #0070C0; color: #ffffff; text-align: center; padding-left: 4px; padding-right: 4px; mso-line-height-rule: exactly; line-height: 11px;'><center><span style='color: #ffffff;'><font color='#ffffff'>{col_name}</font></span></center></th>")
        html.append("</tr>")

        for row in range(self.tabela.rowCount()):
            html.append("<tr>")
            for col_idx in colunas_indices:
                if col_idx != -1:
                    item = self.tabela.item(row, col_idx)
                    texto = item.text() if item else ""
                else:
                    texto = ""
                html.append(f"<td align='center' style='text-align: center; padding-left: 4px; padding-right: 4px; mso-line-height-rule: exactly; line-height: 11px;'><center>{texto}</center></td>")
            html.append("</tr>")

        html.append("</table>")
        html.append("<p>Atenciosamente,</p>")
        html.append("<!--EndFragment-->")
        html.append("</body></html>")

        html_body = "".join(html)

        try:
            outlook = win32.Dispatch('outlook.application')
            mail = outlook.CreateItem(0) # 0 = olMailItem
            mail.Subject = "Follow-up de Pedidos"
            
            fornecedores_tabela = set()
            col_fornecedor_idx = self.COLUNAS.index("Fornecedor") if "Fornecedor" in self.COLUNAS else -1
            
            if col_fornecedor_idx != -1:
                for row in range(self.tabela.rowCount()):
                    item_forn = self.tabela.item(row, col_fornecedor_idx)
                    if item_forn:
                        forn_texto = item_forn.text().strip()
                        if forn_texto:
                            fornecedores_tabela.add(forn_texto)

            if len(fornecedores_tabela) == 1:
                fornecedor_unico = fornecedores_tabela.pop()
                mail.Subject = f"Follow-up de Pedidos - {fornecedor_unico}"
                
            mail.HTMLBody = html_body
            mail.Display()
            
        except Exception as e:
            try:
                import win32clipboard
                
                # Prepara o HTML especificamente para o formato de Área de Transferência do Windows
                html_str = html_body
                header = (
                    "Version:0.9\r\n"
                    "StartHTML:{0:08d}\r\n"
                    "EndHTML:{1:08d}\r\n"
                    "StartFragment:{2:08d}\r\n"
                    "EndFragment:{3:08d}\r\n"
                )
                
                html_bytes = html_str.encode('utf-8')
                dummy_header = header.format(0,0,0,0)
                header_len = len(dummy_header.encode('utf-8'))
                
                start_html = header_len
                end_html = header_len + len(html_bytes)
                
                start_fragment_str = "<!--StartFragment-->"
                end_fragment_str = "<!--EndFragment-->"
                
                start_frag_idx = html_bytes.find(start_fragment_str.encode('utf-8')) + len(start_fragment_str.encode('utf-8'))
                end_frag_idx = html_bytes.find(end_fragment_str.encode('utf-8'))
                
                start_fragment = header_len + start_frag_idx
                end_fragment = header_len + end_frag_idx
                
                header_formatado = header.format(start_html, end_html, start_fragment, end_fragment)
                clipboard_html = header_formatado.encode('utf-8') + html_bytes
                
                win32clipboard.OpenClipboard()
                win32clipboard.EmptyClipboard()
                cf_html = win32clipboard.RegisterClipboardFormat("HTML Format")
                win32clipboard.SetClipboardData(cf_html, clipboard_html)
                
                # Também adicionar texto puro como fallback de segurança
                text_fallback = ["Olá,\r\n\r\nSegue a tabela de follow-up:\r\n"]
                cabecalho = " | ".join(colunas_exportacao)
                text_fallback.append(cabecalho)
                text_fallback.append("-" * len(cabecalho))
                
                for row in range(self.tabela.rowCount()):
                    linha = []
                    for col_idx in colunas_indices:
                        if col_idx != -1:
                            item = self.tabela.item(row, col_idx)
                            linha.append(item.text() if item else "")
                        else:
                            linha.append("")
                    text_fallback.append(" | ".join(linha))
                
                text_fallback.append("\r\nAtenciosamente,")
                texto_puro = "\r\n".join(text_fallback)
                
                win32clipboard.SetClipboardText(texto_puro, win32clipboard.CF_UNICODETEXT)
                win32clipboard.CloseClipboard()

                QMessageBox.information(self, "Tabela copiada", 
                    "A tabela formatada foi COPIADA para a sua área de transferência com formato nativo do Windows!\n\n"
                    "Basta abrir o seu e-mail preferido, criar uma nova mensagem e colar (Ctrl + V).")
            except Exception as clipboard_err:
                try:
                    win32clipboard.CloseClipboard()
                except:
                    pass
                QMessageBox.critical(self, "Erro", f"Ocorreu um erro ao abrir o Outlook: {str(e)}\n\nE falha ao copiar: {str(clipboard_err)}")
