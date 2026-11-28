from __future__ import annotations

import csv
import json
import queue
import sqlite3
import threading
import traceback
import webbrowser
import tkinter as tk
from dataclasses import replace
from pathlib import Path
from contextlib import redirect_stderr, redirect_stdout
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from app import run_monitoring
from config.monitoring_targets import get_monitoring_targets
from config.paths import get_user_data_directory
from scheduler.monitor import MonitorScheduler


class QueueOutput:
    def __init__(self, output_queue: queue.Queue) -> None:
        self.output_queue = output_queue

    def write(self, text: str) -> int:
        if text:
            self.output_queue.put(text)
        return len(text)

    def flush(self) -> None:
        pass


class PriceMonitorWindow:
    BACKGROUND = "#0b1220"
    PANEL = "#111c2e"
    CARD = "#17253b"
    TEXT = "#edf4ff"
    MUTED = "#9bacc2"
    ACCENT = "#38d39f"
    BLUE = "#71a7ff"

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("PriceMonitor")
        self.root.geometry("1040x940")
        self.root.minsize(800, 780)
        self.root.configure(bg=self.BACKGROUND)
        self.output_queue: queue.Queue = queue.Queue()
        self.running = False
        self.stop_event = threading.Event()
        self.monitoring_targets = get_monitoring_targets()
        self.preferences_path = (
            get_user_data_directory() / "desktop_preferences.json"
        )
        preferences = self._load_preferences()
        try:
            saved_interval = int(preferences.get("interval_seconds", 3600))
        except (TypeError, ValueError):
            saved_interval = 3600
        if not 60 <= saved_interval <= 86400:
            saved_interval = 3600
        self.interval_seconds = tk.IntVar(value=saved_interval)
        saved_targets = preferences.get("selected_targets")
        if not isinstance(saved_targets, list):
            saved_targets = [
                target.name
                for target in self.monitoring_targets
                if target.enabled
            ]
        self.saved_target_names = set(saved_targets)
        self.target_vars: dict[str, tk.BooleanVar] = {}
        self.target_checkbuttons: list[tk.Checkbutton] = []
        self.selected_targets = []
        saved_summary = preferences.get("last_summary")
        self.current_summary = (
            dict(saved_summary) if isinstance(saved_summary, dict) else {}
        )
        saved_products = preferences.get("last_products")
        self.current_products = (
            [item for item in saved_products if isinstance(item, dict)]
            if isinstance(saved_products, list)
            else []
        )
        self.metric_labels: dict[str, tk.Label] = {}
        self.product_links: dict[str, str] = {}
        self.product_rows: dict[str, dict] = {}
        self.product_sort_key = "score"
        self.product_sort_reverse = True
        self.database_path = get_user_data_directory() / "price_monitor.db"

        self._configure_style()
        self._build_interface()
        self.root.after(300, self._restore_persisted_dashboard)
        self._poll_output()

    def _configure_style(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Start.TButton",
            font=("Segoe UI", 11, "bold"),
            padding=(22, 12),
            background=self.ACCENT,
            foreground="#07130f",
            borderwidth=0,
        )
        style.map(
            "Start.TButton",
            background=[("disabled", "#45665d"), ("active", "#66e9b9")],
        )

    def _build_interface(self) -> None:
        header = tk.Frame(self.root, bg=self.BACKGROUND, padx=34, pady=28)
        header.pack(fill="x")

        logo = tk.Canvas(
            header, width=58, height=58, bg=self.BACKGROUND, highlightthickness=0
        )
        logo.pack(side="left", padx=(0, 16))
        logo.create_rectangle(5, 5, 53, 53, fill=self.CARD, outline="")
        logo.create_line(15, 40, 15, 30, fill=self.BLUE, width=5)
        logo.create_line(27, 40, 27, 22, fill=self.ACCENT, width=5)
        logo.create_line(39, 40, 39, 14, fill=self.ACCENT, width=5)
        logo.create_line(12, 43, 45, 43, fill="#60738d", width=2)

        title_area = tk.Frame(header, bg=self.BACKGROUND)
        title_area.pack(side="left", fill="y")
        tk.Label(
            title_area, text="PriceMonitor", font=("Segoe UI", 23, "bold"),
            fg=self.TEXT, bg=self.BACKGROUND,
        ).pack(anchor="w")
        tk.Label(
            title_area, text="Monitoramento inteligente de preços",
            font=("Segoe UI", 10), fg=self.MUTED, bg=self.BACKGROUND,
        ).pack(anchor="w", pady=(2, 0))

        status_card = tk.Frame(
            self.root, bg=self.PANEL, padx=22, pady=18, highlightthickness=1,
            highlightbackground="#20324b",
        )
        status_card.pack(fill="x", padx=34)

        self.status_dot = tk.Label(
            status_card, text="●", font=("Segoe UI", 15), fg="#f0b84b",
            bg=self.PANEL,
        )
        self.status_dot.pack(side="left", padx=(0, 12))
        status_text = tk.Frame(status_card, bg=self.PANEL)
        status_text.pack(side="left", fill="x", expand=True)
        tk.Label(
            status_text, text="Estado do monitoramento",
            font=("Segoe UI", 9), fg=self.MUTED, bg=self.PANEL,
        ).pack(anchor="w")
        self.status_label = tk.Label(
            status_text, text="Pronto para iniciar",
            font=("Segoe UI", 12, "bold"), fg=self.TEXT, bg=self.PANEL,
        )
        self.status_label.pack(anchor="w", pady=(2, 0))

        controls = tk.Frame(status_card, bg=self.PANEL)
        controls.pack(side="right")

        tk.Label(
            controls, text="Intervalo (s)",
            font=("Segoe UI", 9), fg=self.MUTED, bg=self.PANEL,
        ).pack(side="left", padx=(0, 7))
        self.interval_input = ttk.Spinbox(
            controls, from_=60, to=86400, increment=60, width=7,
            textvariable=self.interval_seconds, justify="center",
            font=("Segoe UI", 10),
        )
        self.interval_input.pack(side="left", padx=(0, 12))
        self.interval_input.bind("<FocusOut>", self._on_preferences_changed)

        self.start_button = ttk.Button(
            controls, text="Iniciar bot", style="Start.TButton",
            command=self.start_monitoring,
        )
        self.start_button.pack(side="left")
        self.stop_button = ttk.Button(
            controls, text="Parar", command=self.stop_monitoring,
            state="disabled",
        )
        self.stop_button.pack(side="left", padx=(8, 0))

        targets_card = tk.Frame(
            self.root, bg=self.PANEL, padx=18, pady=12,
            highlightthickness=1, highlightbackground="#20324b",
        )
        targets_card.pack(fill="x", padx=34, pady=(12, 0))
        tk.Label(
            targets_card, text="Alvos monitorados",
            font=("Segoe UI", 9, "bold"), fg=self.MUTED, bg=self.PANEL,
        ).pack(side="left", padx=(0, 16))
        for target in self.monitoring_targets:
            variable = tk.BooleanVar(
                value=target.name in self.saved_target_names
            )
            self.target_vars[target.name] = variable
            checkbox = tk.Checkbutton(
                targets_card, text=target.name, variable=variable,
                font=("Segoe UI", 10), fg=self.TEXT, bg=self.PANEL,
                activeforeground=self.TEXT, activebackground=self.PANEL,
                selectcolor=self.CARD, relief="flat", borderwidth=0,
                command=self._on_preferences_changed,
            )
            checkbox.pack(side="left", padx=(0, 16))
            self.target_checkbuttons.append(checkbox)

        metrics_frame = tk.Frame(self.root, bg=self.BACKGROUND, padx=34, pady=14)
        metrics_frame.pack(fill="x")
        self._add_metric(metrics_frame, "Alvos concluídos", "targets")
        self._add_metric(metrics_frame, "Anúncios coletados", "collected")
        self._add_metric(metrics_frame, "Preços salvos", "saved")
        self._add_metric(metrics_frame, "Oportunidades", "opportunities")
        self._render_summary()

        info = tk.Frame(self.root, bg=self.BACKGROUND, padx=34, pady=18)
        info.pack(fill="x")
        tk.Label(
            info,
            text="O PriceMonitor vai abrir o Chrome, consultar os alvos configurados "
                 "e registrar os preços no histórico local.",
            font=("Segoe UI", 10), fg=self.MUTED, bg=self.BACKGROUND,
            wraplength=900, justify="left",
        ).pack(anchor="w")

        content = tk.Frame(self.root, bg=self.BACKGROUND, padx=34)
        content.pack(fill="both", expand=True, pady=(5, 18))

        self.notebook = ttk.Notebook(content)
        self.notebook.pack(fill="both", expand=True)

        activity_tab = tk.Frame(self.notebook, bg=self.BACKGROUND, padx=2, pady=8)
        self.notebook.add(activity_tab, text="Atividade")
        activity_header = tk.Frame(activity_tab, bg=self.BACKGROUND)
        activity_header.pack(fill="x", pady=(0, 8))
        tk.Label(
            activity_header, text="Saída do monitoramento",
            font=("Segoe UI", 9), fg=self.MUTED, bg=self.BACKGROUND,
        ).pack(side="right")

        self.log = ScrolledText(
            activity_tab, height=18, wrap="word", state="disabled",
            font=("Cascadia Mono", 9), bg="#080e18", fg="#c9d7e8",
            insertbackground=self.TEXT, relief="flat", padx=14, pady=12,
            highlightthickness=1, highlightbackground="#20324b",
        )
        self.log.pack(fill="both", expand=True)

        products_tab = tk.Frame(self.notebook, bg=self.BACKGROUND, padx=10, pady=10)
        self.notebook.add(products_tab, text="Produtos analisados")
        tk.Label(
            products_tab,
            text="Os anúncios da última rodada aparecem aqui. Dê duplo clique "
                 "em uma linha para abrir o anúncio.",
            font=("Segoe UI", 9), fg=self.MUTED, bg=self.BACKGROUND,
            anchor="w",
        ).pack(fill="x", pady=(0, 10))

        search_bar = tk.Frame(products_tab, bg=self.BACKGROUND)
        search_bar.pack(fill="x", pady=(0, 7))
        tk.Label(
            search_bar, text="Buscar anúncio", font=("Segoe UI", 9),
            fg=self.MUTED, bg=self.BACKGROUND,
        ).pack(side="left", padx=(0, 8))
        self.product_search = tk.StringVar()
        self.product_search_input = ttk.Entry(
            search_bar, textvariable=self.product_search, width=34,
        )
        self.product_search_input.pack(side="left")
        self.product_search_input.bind("<KeyRelease>", self._on_product_search)
        tk.Label(
            search_bar, text="Tipo", font=("Segoe UI", 9),
            fg=self.MUTED, bg=self.BACKGROUND,
        ).pack(side="left", padx=(12, 6))
        self.product_type_filter = tk.StringVar(value="Todos")
        self.product_type_input = ttk.Combobox(
            search_bar, textvariable=self.product_type_filter, state="readonly",
            values=("Todos",), width=16,
        )
        self.product_type_input.pack(side="left")
        self.product_type_input.bind(
            "<<ComboboxSelected>>", self._on_product_type_changed
        )
        self.export_products_button = ttk.Button(
            search_bar, text="Exportar CSV", command=self._export_visible_products,
        )
        self.export_products_button.pack(side="right", padx=(8, 0))
        self.product_count = tk.Label(
            search_bar, text="0 anúncios", font=("Segoe UI", 9),
            fg=self.MUTED, bg=self.BACKGROUND,
        )
        self.product_count.pack(side="right")

        table_frame = tk.Frame(products_tab, bg=self.BACKGROUND)
        table_frame.pack(fill="both", expand=True)
        columns = ("product", "price", "score", "type", "confidence")
        self.products_tree = ttk.Treeview(
            table_frame, columns=columns, show="headings", height=6,
        )
        self.products_tree.heading("product", text="Produto")
        self.products_tree.heading(
            "price", text="Preço", command=lambda: self._sort_products("price")
        )
        self.products_tree.heading(
            "score", text="Score", command=lambda: self._sort_products("score")
        )
        self.products_tree.heading("type", text="Tipo")
        self.products_tree.heading("confidence", text="Confiança")
        self.products_tree.column("product", width=430, minwidth=240, anchor="w")
        self.products_tree.column("price", width=100, minwidth=85, anchor="e")
        self.products_tree.column("score", width=70, minwidth=60, anchor="center")
        self.products_tree.column("type", width=150, minwidth=110, anchor="w")
        self.products_tree.column("confidence", width=100, minwidth=85, anchor="center")
        products_scrollbar = ttk.Scrollbar(
            table_frame, orient="vertical", command=self.products_tree.yview
        )
        self.products_tree.configure(yscrollcommand=products_scrollbar.set)
        self.products_tree.pack(side="left", fill="both", expand=True)
        products_scrollbar.pack(side="right", fill="y")
        self.products_tree.bind("<Double-1>", self._open_selected_product)
        self.products_tree.bind("<<TreeviewSelect>>", self._on_product_selected)

        history_panel = tk.Frame(
            products_tab, bg=self.PANEL, padx=12, pady=9,
            highlightthickness=1, highlightbackground="#20324b",
        )
        history_panel.pack(fill="x", pady=(10, 0))
        history_header = tk.Frame(history_panel, bg=self.PANEL)
        history_header.pack(fill="x")
        self.history_title = tk.Label(
            history_header, text="Histórico de preço",
            font=("Segoe UI", 10, "bold"), fg=self.TEXT, bg=self.PANEL,
            anchor="w",
        )
        self.history_title.pack(side="left", fill="x", expand=True)
        tk.Label(
            history_header, text="Período", font=("Segoe UI", 9),
            fg=self.MUTED, bg=self.PANEL,
        ).pack(side="left", padx=(10, 6))
        self.history_period = tk.StringVar(value="30 dias")
        self.history_period_input = ttk.Combobox(
            history_header, textvariable=self.history_period, state="readonly",
            values=("7 dias", "30 dias", "90 dias", "Todo o histórico"), width=18,
        )
        self.history_period_input.pack(side="left")
        self.history_period_input.bind(
            "<<ComboboxSelected>>", self._on_history_period_changed
        )
        self.export_history_button = ttk.Button(
            history_header, text="Exportar histórico",
            command=self._export_selected_history, state="disabled",
        )
        self.export_history_button.pack(side="left", padx=(8, 0))
        self.history_summary = tk.Label(
            history_panel, text="Selecione um anúncio para consultar o histórico.",
            font=("Segoe UI", 9), fg=self.MUTED, bg=self.PANEL, anchor="w",
        )
        self.history_summary.pack(fill="x", pady=(3, 5))
        self.history_canvas = tk.Canvas(
            history_panel, height=100, bg="#080e18", highlightthickness=0,
        )
        self.history_canvas.pack(fill="x")
        self.history_canvas.bind("<Configure>", self._draw_selected_history)
        self.history_points: list[tuple[str, float]] = []
        self.notebook.bind("<<NotebookTabChanged>>", self._on_notebook_tab_changed)
        self._render_products()

        footer = tk.Frame(self.root, bg=self.BACKGROUND, padx=34, pady=0)
        footer.pack(fill="x", pady=(0, 20))
        tk.Label(
            footer, text="Versão inicial • Dados salvos neste computador",
            font=("Segoe UI", 9), fg=self.MUTED, bg=self.BACKGROUND,
        ).pack(side="left")
        tk.Label(
            footer, text="PRICE INTELLIGENCE", font=("Segoe UI", 8, "bold"),
            fg=self.BLUE, bg=self.BACKGROUND,
        ).pack(side="right")

    def _restore_persisted_dashboard(self) -> None:
        preferences = self._load_preferences()
        summary = preferences.get("last_summary")
        products = preferences.get("last_products")
        if isinstance(summary, dict):
            self.current_summary = dict(summary)
        if isinstance(products, list):
            self.current_products = [
                item for item in products if isinstance(item, dict)
            ][:100]
        self._render_summary()
        self._render_products()

    def _render_products(self) -> None:
        if not hasattr(self, "products_tree"):
            return
        selected = self.products_tree.selection()
        selected_product = self.product_rows.get(selected[0]) if selected else None
        selected_identity = (
            (selected_product.get("marketplace"), selected_product.get("id"))
            if selected_product else None
        )
        for row in self.products_tree.get_children():
            self.products_tree.delete(row)
        self.product_links.clear()
        self.product_rows.clear()
        query = self.product_search.get().strip().casefold()
        product_types = sorted({
            str(product.get("type", "")).strip()
            for product in self.current_products
            if str(product.get("type", "")).strip()
        }, key=str.casefold)
        self.product_type_input.configure(values=("Todos", *product_types))
        if self.product_type_filter.get() not in {"Todos", *product_types}:
            self.product_type_filter.set("Todos")
        selected_type = self.product_type_filter.get().casefold()
        matched_products = []

        for index, product in enumerate(self.current_products):
            product_type = str(product.get("type", "")).strip()
            if selected_type != "todos" and product_type.casefold() != selected_type:
                continue
            searchable_text = " ".join(
                str(product.get(field, ""))
                for field in ("title", "type", "confidence", "marketplace", "id")
            ).casefold()
            if query and query not in searchable_text:
                continue
            matched_products.append((index, product))

        def numeric_sort_value(product: dict) -> float | None:
            try:
                return float(product.get(self.product_sort_key))
            except (TypeError, ValueError):
                return None

        sortable = [
            record for record in matched_products
            if numeric_sort_value(record[1]) is not None
        ]
        missing_values = [
            record for record in matched_products
            if numeric_sort_value(record[1]) is None
        ]
        sortable.sort(
            key=lambda record: numeric_sort_value(record[1]),
            reverse=self.product_sort_reverse,
        )
        matched_products = sortable + missing_values
        matched_count = len(matched_products)

        for index, product in matched_products:
            row_id = str(index)
            price = product.get("price")
            formatted_price = (
                f"R$ {price:,.2f}".replace(",", "X")
                .replace(".", ",").replace("X", ".")
                if isinstance(price, (int, float))
                else "—"
            )
            self.products_tree.insert(
                "",
                "end",
                iid=row_id,
                values=(
                    product.get("title", "Produto sem título"),
                    formatted_price,
                    product.get("score", 0),
                    product.get("type", "—"),
                    product.get("confidence", "—"),
                ),
            )
            link = product.get("link")
            self.product_rows[row_id] = product
            if isinstance(link, str) and link.startswith(("https://", "http://")):
                self.product_links[row_id] = link

        total_count = len(self.current_products)
        self.product_count.configure(
            text=f"{matched_count} de {total_count} anúncio(s)"
        )
        self.export_products_button.configure(
            state="normal" if matched_products else "disabled"
        )

        desired_id = None
        if selected_identity:
            for row_id, product in self.product_rows.items():
                if (product.get("marketplace"), product.get("id")) == selected_identity:
                    desired_id = row_id
                    break
        if desired_id is None and self.product_rows:
            desired_id = next(iter(self.product_rows))
        if desired_id is not None:
            self.products_tree.selection_set(desired_id)
            self.products_tree.see(desired_id)
            selected = (desired_id,)
        else:
            selected = ()
        if selected:
            self._load_product_history(self.product_rows.get(selected[0]))
        else:
            self._load_product_history(None)
            self.history_summary.configure(
                text=(
                    "Nenhum anúncio corresponde à busca."
                    if query else "Nenhum anúncio disponível nesta rodada."
                )
            )

        self._update_product_sort_headings()

    def _sort_products(self, key: str) -> None:
        if key not in {"price", "score"}:
            return
        if self.product_sort_key == key:
            self.product_sort_reverse = not self.product_sort_reverse
        else:
            self.product_sort_key = key
            self.product_sort_reverse = key == "score"
        self._render_products()

    def _update_product_sort_headings(self) -> None:
        for key, label in (("price", "Preço"), ("score", "Score")):
            indicator = (
                (" ▼" if self.product_sort_reverse else " ▲")
                if self.product_sort_key == key else ""
            )
            self.products_tree.heading(
                key, text=f"{label}{indicator}",
                command=lambda selected_key=key: self._sort_products(selected_key),
            )

    def _on_product_search(self, _event=None) -> None:
        self._render_products()

    def _on_product_type_changed(self, _event=None) -> None:
        self._render_products()

    def _export_visible_products(self) -> None:
        visible_products = [
            self.product_rows[row_id]
            for row_id in self.products_tree.get_children()
            if row_id in self.product_rows
        ]
        if not visible_products:
            return
        destination = filedialog.asksaveasfilename(
            parent=self.root,
            title="Exportar anúncios para CSV",
            initialfile="PriceMonitor_anuncios.csv",
            defaultextension=".csv",
            filetypes=(("Arquivo CSV", "*.csv"),),
        )
        if not destination:
            return
        try:
            with Path(destination).open("w", encoding="utf-8-sig", newline="") as file:
                writer = csv.writer(file, delimiter=";")
                writer.writerow((
                    "Produto", "Preço", "Score", "Tipo", "Confiança",
                    "Marketplace", "Identificador", "Link",
                ))
                for product in visible_products:
                    price = product.get("price")
                    writer.writerow((
                        product.get("title", ""),
                        f"{float(price):.2f}".replace(".", ",")
                        if isinstance(price, (int, float)) else "",
                        product.get("score", ""),
                        product.get("type", ""),
                        product.get("confidence", ""),
                        product.get("marketplace", ""),
                        product.get("id", ""),
                        product.get("link", ""),
                    ))
        except OSError as error:
            messagebox.showerror(
                "Falha na exportação", f"Não foi possível salvar o CSV:\n{error}",
                parent=self.root,
            )
            return
        messagebox.showinfo(
            "Exportação concluída",
            f"{len(visible_products)} anúncio(s) exportado(s).",
            parent=self.root,
        )

    def _export_selected_history(self) -> None:
        product = getattr(self, "history_product", None)
        if not product or not self.history_points:
            return
        destination = filedialog.asksaveasfilename(
            parent=self.root,
            title="Exportar histórico de preços",
            initialfile="PriceMonitor_historico.csv",
            defaultextension=".csv",
            filetypes=(("Arquivo CSV", "*.csv"),),
        )
        if not destination:
            return
        try:
            with Path(destination).open("w", encoding="utf-8-sig", newline="") as file:
                writer = csv.writer(file, delimiter=";")
                writer.writerow((
                    "Produto", "Marketplace", "Identificador", "Data", "Preço"
                ))
                for timestamp, price in self.history_points:
                    writer.writerow((
                        product.get("title", ""),
                        product.get("marketplace", ""),
                        product.get("id", ""),
                        timestamp,
                        f"{price:.2f}".replace(".", ","),
                    ))
        except OSError as error:
            messagebox.showerror(
                "Falha na exportação",
                f"Não foi possível salvar o histórico:\n{error}",
                parent=self.root,
            )
            return
        messagebox.showinfo(
            "Exportação concluída",
            f"{len(self.history_points)} observação(ões) exportada(s).",
            parent=self.root,
        )

    def _on_product_selected(self, _event=None) -> None:
        selected = self.products_tree.selection()
        product = self.product_rows.get(selected[0]) if selected else None
        self._load_product_history(product)

    def _on_history_period_changed(self, _event=None) -> None:
        self._on_product_selected()

    def _on_notebook_tab_changed(self, _event=None) -> None:
        if self.notebook.select() == str(self.notebook.tabs()[1]):
            self._on_product_selected()

    @staticmethod
    def _format_price(value: float) -> str:
        return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

    def _load_product_history(self, product: dict | None) -> None:
        self.history_points = []
        self.history_product = product
        self.export_history_button.configure(state="disabled")
        self.history_canvas.delete("all")
        if not product:
            self.history_title.configure(text="Histórico de preço")
            self.history_summary.configure(
                text="Selecione um anúncio para consultar o histórico."
            )
            return

        self.history_title.configure(
            text=f"Histórico: {product.get('title', 'Produto sem título')}"
        )
        product_id = product.get("id")
        marketplace = product.get("marketplace")
        if not product_id or not marketplace or not self.database_path.exists():
            self.history_summary.configure(text="Ainda não há histórico para este anúncio.")
            return

        try:
            connection = sqlite3.connect(
                f"file:{self.database_path.as_posix()}?mode=ro", uri=True, timeout=2
            )
            try:
                connection.execute("PRAGMA query_only = ON")
                period_days = {
                    "7 dias": 7,
                    "30 dias": 30,
                    "90 dias": 90,
                }.get(self.history_period.get())
                date_filter = (
                    " AND collected_at >= datetime('now', ?)"
                    if period_days is not None else ""
                )
                parameters = [product_id, marketplace]
                if period_days is not None:
                    parameters.append(f"-{period_days} days")
                try:
                    rows = connection.execute(
                        f"""SELECT collected_at, COALESCE(effective_price, price)
                            FROM price_history WHERE product_id = ? AND marketplace = ?
                            {date_filter}
                            ORDER BY collected_at DESC, history_id DESC LIMIT 200""",
                        parameters,
                    ).fetchall()
                except sqlite3.OperationalError:
                    rows = connection.execute(
                        f"""SELECT collected_at, price FROM price_history
                            WHERE product_id = ? AND marketplace = ? {date_filter}
                            ORDER BY collected_at DESC, history_id DESC LIMIT 200""",
                        parameters,
                    ).fetchall()
            finally:
                connection.close()
        except sqlite3.Error as error:
            self.history_summary.configure(text=f"Não foi possível ler o histórico: {error}")
            return

        self.history_points = [
            (str(timestamp), float(price))
            for timestamp, price in reversed(rows)
            if price is not None
        ]
        if not self.history_points:
            self.history_summary.configure(text="Ainda não há histórico para este anúncio.")
            return
        self.export_history_button.configure(state="normal")
        prices = [price for _, price in self.history_points]
        latest_date, latest_price = self.history_points[-1]
        self.history_summary.configure(
            text=(
                f"{len(prices)} observação(ões) • {self.history_period.get()}  •  "
                f"Mínimo {self._format_price(min(prices))}"
                f"  •  Máximo {self._format_price(max(prices))}  •  Mais recente "
                f"{self._format_price(latest_price)} ({latest_date})"
            )
        )
        self._draw_selected_history()

    def _draw_selected_history(self, _event=None) -> None:
        canvas = getattr(self, "history_canvas", None)
        if canvas is None or not self.history_points:
            return
        canvas.delete("all")
        width = max(canvas.winfo_width(), 360)
        height = max(canvas.winfo_height(), 90)
        left, right, top, bottom = 88, width - 16, 12, height - 20
        prices = [price for _, price in self.history_points]
        low, high = min(prices), max(prices)
        spread = high - low or max(high * 0.04, 1)
        low, high = low - spread * 0.08, high + spread * 0.08
        for fraction in (0, 0.5, 1):
            y = bottom - fraction * (bottom - top)
            price = low + fraction * (high - low)
            canvas.create_line(left, y, right, y, fill="#20324b")
            canvas.create_text(
                left - 8, y, text=self._format_price(price), anchor="e",
                fill=self.MUTED, font=("Segoe UI", 8),
            )
        count = len(self.history_points)
        coords = []
        for index, (_, price) in enumerate(self.history_points):
            x = left + (right - left) * index / max(count - 1, 1)
            y = bottom - (price - low) / (high - low) * (bottom - top)
            coords.extend((x, y))
        if count > 1:
            canvas.create_line(*coords, fill=self.ACCENT, width=2, smooth=True)
        for x, y in zip(coords[::2], coords[1::2]):
            canvas.create_oval(x - 3, y - 3, x + 3, y + 3, fill=self.ACCENT, outline="")
        canvas.create_text(left, height - 6, text=self.history_points[0][0],
                           anchor="sw", fill=self.MUTED, font=("Segoe UI", 8))
        if count > 1:
            canvas.create_text(right, height - 6, text=self.history_points[-1][0],
                               anchor="se", fill=self.MUTED, font=("Segoe UI", 8))

    def _open_selected_product(self, _event=None) -> None:
        selected = self.products_tree.selection()
        if not selected:
            return
        link = self.product_links.get(selected[0])
        if link:
            webbrowser.open(link)

    def _add_metric(
        self,
        parent: tk.Frame,
        caption: str,
        key: str,
    ) -> None:
        card = tk.Frame(
            parent, bg=self.CARD, padx=14, pady=10,
            highlightthickness=1, highlightbackground="#20324b",
        )
        card.pack(side="left", fill="x", expand=True, padx=(0, 10))
        tk.Label(
            card, text=caption, font=("Segoe UI", 9),
            fg=self.MUTED, bg=self.CARD,
        ).pack(anchor="w")
        value = tk.Label(
            card, text="—", font=("Segoe UI", 17, "bold"),
            fg=self.TEXT, bg=self.CARD,
        )
        value.pack(anchor="w", pady=(2, 0))
        self.metric_labels[key] = value

    def _render_summary(self) -> None:
        summary = self.current_summary
        targets = summary.get("targets")
        targets_total = summary.get("targets_total")
        if targets is None:
            targets_value = "—"
        elif targets_total:
            targets_value = f"{targets}/{targets_total}"
        else:
            targets_value = str(targets)

        self.metric_labels["targets"].configure(text=targets_value)
        for key in ("collected", "saved", "opportunities"):
            value = summary.get(key)
            self.metric_labels[key].configure(
                text=f"{value:,}".replace(",", ".") if value is not None else "—"
            )

    def _on_preferences_changed(self, _event=None) -> None:
        try:
            self._save_preferences()
        except (OSError, ValueError, tk.TclError) as error:
            self._append_log(
                f"Não foi possível salvar as preferências: {error}\n"
            )

    def _load_preferences(self) -> dict:
        try:
            data = json.loads(
                self.preferences_path.read_text(encoding="utf-8")
            )
        except (OSError, json.JSONDecodeError):
            return {}
        return data if isinstance(data, dict) else {}

    def _save_preferences(self) -> None:
        self.preferences_path.write_text(
            json.dumps(
                {
                    "interval_seconds": int(self.interval_seconds.get()),
                    "selected_targets": [
                        name
                        for name, variable in self.target_vars.items()
                        if variable.get()
                    ],
                    "last_summary": self.current_summary,
                    "last_products": self.current_products,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

    def start_monitoring(self) -> None:
        if self.running:
            return

        try:
            interval_seconds = int(self.interval_seconds.get())
        except (ValueError, tk.TclError):
            self._append_log("Informe o intervalo em segundos.\n")
            return
        if not 60 <= interval_seconds <= 86400:
            self._append_log(
                "O intervalo deve estar entre 60 e 86.400 segundos.\n"
            )
            return

        self.selected_targets = [
            replace(target, enabled=True)
            for target in self.monitoring_targets
            if self.target_vars[target.name].get()
        ]
        if not self.selected_targets:
            self._append_log("Selecione ao menos um alvo para iniciar.\n")
            return

        try:
            self._save_preferences()
        except OSError as error:
            self._append_log(
                f"Não foi possível salvar as preferências: {error}\n"
            )

        self.running = True
        self.stop_event = threading.Event()
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self.interval_input.configure(state="disabled")
        for checkbox in self.target_checkbuttons:
            checkbox.configure(state="disabled")
        self.status_dot.configure(fg=self.ACCENT)
        self.status_label.configure(text="Iniciando monitoramento contínuo")
        self._append_log(
            f"Iniciando PriceMonitor; intervalo de {interval_seconds} segundo(s).\n"
        )
        threading.Thread(
            target=self._run_worker,
            args=(interval_seconds,),
            daemon=True,
        ).start()

    def stop_monitoring(self) -> None:
        if not self.running:
            return
        self.stop_event.set()
        self.stop_button.configure(state="disabled")
        self.status_label.configure(text="Parando após a coleta atual")
        self._append_log("Parada solicitada; a coleta atual será concluída.\n")

    def _run_cycle(self) -> None:
        self.output_queue.put(
            ("__SUMMARY_RESET__", len(self.selected_targets))
        )
        self.output_queue.put(("__PRODUCTS_RESET__", None))
        self.output_queue.put(("__CYCLE__", "Executando coleta atual"))
        result = run_monitoring(
            targets=self.selected_targets,
            progress_callback=self._on_target_progress,
        )
        self.output_queue.put(
            (
                "__SUMMARY_FINAL__",
                {
                    "targets": result.successful_targets,
                    "targets_total": result.executed_targets,
                    "collected": result.total_collected,
                    "saved": result.total_saved_observations,
                    "opportunities": result.total_detected_opportunities,
                    "failed": result.failed_targets,
                },
            )
        )
        self.output_queue.put(("__CYCLE__", "Aguardando próxima coleta"))

    def _on_target_progress(
        self,
        event,
        target,
        index,
        total,
        result,
    ) -> None:
        if event == "started":
            self.output_queue.put(
                ("__CYCLE__", f"Alvo {index}/{total}: {target.name}")
            )
            return

        if result is not None and result.success and result.result is not None:
            target_result = result.result
            summary = (
                f"{target_result.collected_count} anúncios, "
                f"{target_result.relevant_count} relevantes, "
                f"{target_result.saved_observations} preços salvos"
            )
        else:
            target_result = None
            error = result.error_message if result is not None else "sem resultado"
            summary = f"falha: {error}"

        self.output_queue.put(
            ("__LOG__", f"Alvo {index}/{total} concluído - "
             f"{target.name}: {summary}\n")
        )
        self.output_queue.put(
            (
                "__TARGET_RESULT__",
                {
                    "success": bool(result and result.success),
                    "collected": (
                        target_result.collected_count if target_result else 0
                    ),
                    "saved": (
                        target_result.saved_observations if target_result else 0
                    ),
                    "opportunities": (
                        target_result.detected_opportunities
                        if target_result else 0
                    ),
                },
            )
        )

        product_records = []
        if target_result is not None:
            for analyzed in target_result.analyzed_products:
                opportunity = analyzed.opportunity
                product = opportunity.product
                product_records.append(
                    {
                        "id": product.id,
                        "marketplace": product.marketplace,
                        "title": product.title,
                        "price": product.price,
                        "score": opportunity.score,
                        "type": opportunity.opportunity_type,
                        "confidence": opportunity.confidence,
                        "link": product.link,
                    }
                )
        self.output_queue.put(("__PRODUCTS__", product_records))

    def _run_worker(self, interval_seconds: int) -> None:
        stream = QueueOutput(self.output_queue)
        try:
            with redirect_stdout(stream), redirect_stderr(stream):
                scheduler = MonitorScheduler(
                    interval_seconds=interval_seconds,
                    task=self._run_cycle,
                )
                scheduler.run_forever(self.stop_event)
            self.output_queue.put(("__STATUS__", "Parado"))
        except Exception:
            self.output_queue.put(traceback.format_exc())
            self.output_queue.put(("__STATUS__", "Falha no monitoramento"))

    def _poll_output(self) -> None:
        while True:
            try:
                item = self.output_queue.get_nowait()
            except queue.Empty:
                break
            if isinstance(item, tuple) and item[0] == "__CYCLE__":
                self.status_label.configure(text=item[1])
                continue
            if isinstance(item, tuple) and item[0] == "__LOG__":
                self._append_log(item[1])
                continue
            if isinstance(item, tuple) and item[0] == "__PRODUCTS_RESET__":
                self.current_products = []
                self._render_products()
                self._save_preferences()
                continue
            if isinstance(item, tuple) and item[0] == "__PRODUCTS__":
                existing = {
                    (product.get("marketplace"), product.get("id")): product
                    for product in self.current_products
                }
                for product in item[1]:
                    existing[(product.get("marketplace"), product.get("id"))] = product
                self.current_products = sorted(
                    existing.values(),
                    key=lambda product: product.get("score", 0),
                    reverse=True,
                )[:100]
                self._render_products()
                self._save_preferences()
                continue
            if isinstance(item, tuple) and item[0] == "__SUMMARY_RESET__":
                self.current_summary = {
                    "targets": 0,
                    "targets_total": item[1],
                    "collected": 0,
                    "saved": 0,
                    "opportunities": 0,
                    "failed": 0,
                }
                self._render_summary()
                self._save_preferences()
                continue
            if isinstance(item, tuple) and item[0] == "__TARGET_RESULT__":
                values = item[1]
                self.current_summary["targets"] += int(values["success"])
                self.current_summary["failed"] += int(not values["success"])
                for key in ("collected", "saved", "opportunities"):
                    self.current_summary[key] += values[key]
                self._render_summary()
                self._save_preferences()
                continue
            if isinstance(item, tuple) and item[0] == "__SUMMARY_FINAL__":
                self.current_summary = item[1]
                self._render_summary()
                self._save_preferences()
                continue
            if isinstance(item, tuple):
                self.running = False
                self.status_label.configure(text=item[1])
                color = "#f06b72" if item[1].startswith("Falha") else "#f0b84b"
                self.status_dot.configure(fg=color)
                self.start_button.configure(state="normal", text="Iniciar bot")
                self.stop_button.configure(state="disabled")
                self.interval_input.configure(state="normal")
                for checkbox in self.target_checkbuttons:
                    checkbox.configure(state="normal")
            else:
                self._append_log(item)
        self.root.after(120, self._poll_output)

    def _append_log(self, text: str) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", text)
        self.log.see("end")
        self.log.configure(state="disabled")


def main() -> None:
    root = tk.Tk()
    PriceMonitorWindow(root)
    root.mainloop()


if __name__ == "__main__":
    main()
