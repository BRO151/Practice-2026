import json
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

import requests
import pandas as pd
import numpy as np

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error


# ============================================================
# НАЛАШТУВАННЯ
# ============================================================

NBU_URL = "https://bank.gov.ua/NBU_Exchange/exchange_site"
WINDOW = 30


# ============================================================
# ГОЛОВНИЙ КЛАС ПРОГРАМИ
# ============================================================

class CurrencyApp:

    def __init__(self, root):
        self.root = root

        self.root.title("Аналіз курсу валют НБУ")
        self.root.geometry("1200x780")
        self.root.minsize(1000, 680)

        # Дані
        self.df = None
        self.selected_df = None
        self.prediction = None

        # Змінні інтерфейсу
        self.currency_var = tk.StringVar()
        self.amount_var = tk.StringVar(value="100")
        self.from_var = tk.StringVar(value="UAH")
        self.to_var = tk.StringVar(value="USD")
        self.days_var = tk.StringVar(value="30")
        self.status_var = tk.StringVar(value="Готово")

        self.setup_style()
        self.create_interface()

    # ========================================================
    # СТИЛІ
    # ========================================================

    def setup_style(self):

        style = ttk.Style()

        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(
            "Title.TLabel",
            font=("Segoe UI", 22, "bold")
        )

        style.configure(
            "Subtitle.TLabel",
            font=("Segoe UI", 10)
        )

        style.configure(
            "Section.TLabelframe.Label",
            font=("Segoe UI", 11, "bold")
        )

        style.configure(
            "Big.TButton",
            font=("Segoe UI", 10, "bold"),
            padding=(12, 8)
        )

        style.configure(
            "TButton",
            padding=(9, 6)
        )

        style.configure(
            "TCombobox",
            padding=4
        )

    # ========================================================
    # СТВОРЕННЯ ІНТЕРФЕЙСУ
    # ========================================================

    def create_interface(self):

        main_frame = ttk.Frame(
            self.root,
            padding=15
        )

        main_frame.pack(
            fill="both",
            expand=True
        )

        # ----------------------------------------------------
        # Заголовок
        # ----------------------------------------------------

        header = ttk.Frame(main_frame)
        header.pack(
            fill="x",
            pady=(0, 12)
        )

        ttk.Label(
            header,
            text="Аналіз курсу валют НБУ",
            style="Title.TLabel"
        ).pack(anchor="w")

        ttk.Label(
            header,
            text=(
                "Історія курсу • конвертер • "
                "прогноз нейромережею • графіки"
            ),
            style="Subtitle.TLabel"
        ).pack(
            anchor="w",
            pady=(3, 0)
        )

        # ----------------------------------------------------
        # Панель файлу
        # ----------------------------------------------------

        data_frame = ttk.LabelFrame(
            main_frame,
            text="Дані",
            style="Section.TLabelframe"
        )

        data_frame.pack(
            fill="x",
            pady=(0, 10)
        )

        data_frame.columnconfigure(
            1,
            weight=1
        )

        ttk.Label(
            data_frame,
            text="JSON-файл:"
        ).grid(
            row=0,
            column=0,
            padx=10,
            pady=10,
            sticky="w"
        )

        self.file_label = ttk.Label(
            data_frame,
            text="Файл не вибрано",
            foreground="#666666"
        )

        self.file_label.grid(
            row=0,
            column=1,
            padx=5,
            pady=10,
            sticky="ew"
        )

        ttk.Button(
            data_frame,
            text="Відкрити JSON",
            command=self.open_json
        ).grid(
            row=0,
            column=2,
            padx=5,
            pady=10
        )

        ttk.Button(
            data_frame,
            text="Завантажити НБУ",
            command=self.download_nbu_dialog,
            style="Big.TButton"
        ).grid(
            row=0,
            column=3,
            padx=(5, 10),
            pady=10
        )

        # ----------------------------------------------------
        # Вкладки
        # ----------------------------------------------------

        self.notebook = ttk.Notebook(
            main_frame
        )

        self.notebook.pack(
            fill="both",
            expand=True
        )

        self.analysis_tab = ttk.Frame(
            self.notebook,
            padding=12
        )

        self.converter_tab = ttk.Frame(
            self.notebook,
            padding=12
        )

        self.forecast_tab = ttk.Frame(
            self.notebook,
            padding=12
        )

        self.notebook.add(
            self.analysis_tab,
            text="  Курс і графік  "
        )

        self.notebook.add(
            self.converter_tab,
            text="  Конвертер  "
        )

        self.notebook.add(
            self.forecast_tab,
            text="  Прогноз  "
        )

        self.create_analysis_tab()
        self.create_converter_tab()
        self.create_forecast_tab()

        # ----------------------------------------------------
        # Статус
        # ----------------------------------------------------

        status_frame = ttk.Frame(main_frame)

        status_frame.pack(
            fill="x",
            pady=(10, 0)
        )

        self.progress = ttk.Progressbar(
            status_frame,
            mode="indeterminate",
            length=180
        )

        self.progress.pack(
            side="right"
        )

        ttk.Label(
            status_frame,
            textvariable=self.status_var
        ).pack(
            side="left"
        )

    # ========================================================
    # ВКЛАДКА КУРСУ
    # ========================================================

    def create_analysis_tab(self):

        tab = self.analysis_tab

        controls = ttk.Frame(tab)

        controls.pack(
            fill="x",
            pady=(0, 10)
        )

        ttk.Label(
            controls,
            text="Валюта:"
        ).pack(
            side="left"
        )

        self.currency_combo = ttk.Combobox(
            controls,
            textvariable=self.currency_var,
            state="readonly",
            width=15
        )

        self.currency_combo.pack(
            side="left",
            padx=(8, 20)
        )

        self.currency_combo.bind(
            "<<ComboboxSelected>>",
            self.on_currency_changed
        )

        self.info_label = ttk.Label(
            controls,
            text="Завантажте або відкрийте дані"
        )

        self.info_label.pack(
            side="left"
        )

        # ----------------------------------------------------
        # Графік
        # ----------------------------------------------------

        graph_frame = ttk.LabelFrame(
            tab,
            text="Графік курсу",
            style="Section.TLabelframe"
        )

        graph_frame.pack(
            fill="both",
            expand=True
        )

        self.figure = Figure(
            figsize=(9, 5),
            dpi=100
        )

        self.ax = self.figure.add_subplot(111)

        self.canvas = FigureCanvasTkAgg(
            self.figure,
            master=graph_frame
        )

        self.canvas.get_tk_widget().pack(
            fill="both",
            expand=True,
            padx=5,
            pady=5
        )

        buttons = ttk.Frame(tab)

        buttons.pack(
            fill="x",
            pady=(10, 0)
        )

        ttk.Button(
            buttons,
            text="Оновити графік",
            command=self.plot_history
        ).pack(
            side="left"
        )

        ttk.Button(
            buttons,
            text="Інформація",
            command=self.show_history_info
        ).pack(
            side="left",
            padx=8
        )

        ttk.Button(
            buttons,
            text="Зберегти JSON",
            command=self.save_json
        ).pack(
            side="left"
        )

    # ========================================================
    # ВКЛАДКА КОНВЕРТЕРА
    # ========================================================

    def create_converter_tab(self):

        tab = self.converter_tab

        converter_frame = ttk.LabelFrame(
            tab,
            text="Конвертер валют",
            style="Section.TLabelframe",
            padding=25
        )

        converter_frame.pack(
            fill="x",
            pady=30
        )

        converter_frame.columnconfigure(
            1,
            weight=1
        )

        converter_frame.columnconfigure(
            3,
            weight=1
        )

        # Сума

        ttk.Label(
            converter_frame,
            text="Сума:"
        ).grid(
            row=0,
            column=0,
            padx=8,
            pady=12,
            sticky="w"
        )

        ttk.Entry(
            converter_frame,
            textvariable=self.amount_var,
            width=18
        ).grid(
            row=0,
            column=1,
            padx=8,
            pady=12,
            sticky="ew"
        )

        # З якої

        ttk.Label(
            converter_frame,
            text="З:"
        ).grid(
            row=1,
            column=0,
            padx=8,
            pady=12,
            sticky="w"
        )

        self.from_combo = ttk.Combobox(
            converter_frame,
            textvariable=self.from_var,
            state="readonly",
            width=15
        )

        self.from_combo.grid(
            row=1,
            column=1,
            padx=8,
            pady=12,
            sticky="ew"
        )

        # У яку

        ttk.Label(
            converter_frame,
            text="У:"
        ).grid(
            row=1,
            column=2,
            padx=8,
            pady=12,
            sticky="w"
        )

        self.to_combo = ttk.Combobox(
            converter_frame,
            textvariable=self.to_var,
            state="readonly",
            width=15
        )

        self.to_combo.grid(
            row=1,
            column=3,
            padx=8,
            pady=12,
            sticky="ew"
        )

        # Поміняти

        ttk.Button(
            converter_frame,
            text="↔  Поміняти місцями",
            command=self.swap_converter
        ).grid(
            row=2,
            column=0,
            columnspan=4,
            pady=15
        )

        # Конвертувати

        ttk.Button(
            converter_frame,
            text="Конвертувати",
            command=self.convert,
            style="Big.TButton"
        ).grid(
            row=3,
            column=0,
            columnspan=4,
            pady=10
        )

        # Результат

        self.convert_result = ttk.Label(
            converter_frame,
            text="—",
            font=("Segoe UI", 18, "bold"),
            anchor="center"
        )

        self.convert_result.grid(
            row=4,
            column=0,
            columnspan=4,
            pady=(20, 5)
        )

        ttk.Label(
            tab,
            text=(
                "Для конвертації використовується "
                "останній доступний курс у завантажених даних."
            ),
            foreground="#666666"
        ).pack(
            anchor="w"
        )

    # ========================================================
    # ВКЛАДКА ПРОГНОЗУ
    # ========================================================

    def create_forecast_tab(self):

        tab = self.forecast_tab

        options = ttk.LabelFrame(
            tab,
            text="Параметри прогнозу",
            style="Section.TLabelframe",
            padding=15
        )

        options.pack(
            fill="x",
            pady=(0, 10)
        )

        ttk.Label(
            options,
            text="Валюта:"
        ).grid(
            row=0,
            column=0,
            padx=8,
            pady=8
        )

        self.forecast_currency = ttk.Combobox(
            options,
            textvariable=self.currency_var,
            state="readonly",
            width=15
        )

        self.forecast_currency.grid(
            row=0,
            column=1,
            padx=8,
            pady=8
        )

        ttk.Label(
            options,
            text="Робочих днів:"
        ).grid(
            row=0,
            column=2,
            padx=(25, 8),
            pady=8
        )

        ttk.Entry(
            options,
            textvariable=self.days_var,
            width=10
        ).grid(
            row=0,
            column=3,
            padx=8,
            pady=8
        )

        ttk.Button(
            options,
            text="Запустити прогноз",
            command=self.start_prediction,
            style="Big.TButton"
        ).grid(
            row=0,
            column=4,
            padx=(20, 8),
            pady=8
        )

        self.forecast_info = ttk.Label(
            options,
            text="Прогноз ще не створено"
        )

        self.forecast_info.grid(
            row=1,
            column=0,
            columnspan=5,
            padx=8,
            pady=(5, 0),
            sticky="w"
        )

        # ----------------------------------------------------
        # Графік прогнозу
        # ----------------------------------------------------

        graph_frame = ttk.LabelFrame(
            tab,
            text="Історія + прогноз",
            style="Section.TLabelframe"
        )

        graph_frame.pack(
            fill="both",
            expand=True
        )

        self.forecast_figure = Figure(
            figsize=(9, 5),
            dpi=100
        )

        self.forecast_ax = (
            self.forecast_figure.add_subplot(111)
        )

        self.forecast_canvas = FigureCanvasTkAgg(
            self.forecast_figure,
            master=graph_frame
        )

        self.forecast_canvas.get_tk_widget().pack(
            fill="both",
            expand=True,
            padx=5,
            pady=5
        )

        # ----------------------------------------------------
        # Список прогнозу
        # ----------------------------------------------------

        bottom = ttk.Frame(tab)

        bottom.pack(
            fill="x",
            pady=(10, 0)
        )

        ttk.Button(
            bottom,
            text="Зберегти прогноз JSON",
            command=self.save_forecast
        ).pack(
            side="left"
        )

        self.forecast_text = tk.Text(
            bottom,
            height=6,
            state="disabled",
            font=("Consolas", 9)
        )

        self.forecast_text.pack(
            side="right",
            fill="x",
            expand=True,
            padx=(15, 0)
        )

    # ========================================================
    # ПІДГОТОВКА DATAFRAME
    # ========================================================

    @staticmethod
    def prepare_dataframe(df):

        df = df.copy()

        # Наш власний формат JSON

        if {
            "Дата",
            "Код",
            "Курс"
        }.issubset(df.columns):

            df["Дата"] = pd.to_datetime(
                df["Дата"],
                errors="coerce"
            )

            df["Курс"] = pd.to_numeric(
                df["Курс"],
                errors="coerce"
            )

            if "Валюта" not in df.columns:
                df["Валюта"] = df["Код"]

            if "Кількість одиниць" not in df.columns:
                df["Кількість одиниць"] = 1

            df["Кількість одиниць"] = pd.to_numeric(
                df["Кількість одиниць"],
                errors="coerce"
            ).fillna(1)

            return (
                df
                .dropna(
                    subset=[
                        "Дата",
                        "Код",
                        "Курс"
                    ]
                )
                .sort_values("Дата")
                .reset_index(drop=True)
            )

        # Формат безпосередньо від API НБУ

        if {
            "exchangedate",
            "cc",
            "txt",
            "rate"
        }.issubset(df.columns):

            result = pd.DataFrame()

            result["Дата"] = pd.to_datetime(
                df["exchangedate"],
                format="%d.%m.%Y",
                errors="coerce"
            )

            result["Код"] = (
                df["cc"]
                .astype(str)
                .str.upper()
            )

            result["Валюта"] = (
                df["txt"]
                .astype(str)
            )

            result["Курс"] = pd.to_numeric(
                df["rate"],
                errors="coerce"
            )

            if "units" in df.columns:

                result["Кількість одиниць"] = (
                    pd.to_numeric(
                        df["units"],
                        errors="coerce"
                    )
                    .fillna(1)
                )

            else:
                result["Кількість одиниць"] = 1

            return (
                result
                .dropna(
                    subset=[
                        "Дата",
                        "Курс"
                    ]
                )
                .sort_values("Дата")
                .reset_index(drop=True)
            )

        raise ValueError(
            "Невідомий формат JSON."
        )

    # ========================================================
    # ВСТАНОВЛЕННЯ ДАНИХ
    # ========================================================

    def set_data(
        self,
        df,
        filename=""
    ):

        self.df = self.prepare_dataframe(df)

        currencies = sorted(
            self.df["Код"]
            .astype(str)
            .str.upper()
            .unique()
        )

        self.currency_combo["values"] = currencies
        self.forecast_currency["values"] = currencies

        if currencies:
            self.currency_var.set(
                currencies[0]
            )

        converter_codes = ["UAH"]

        for currency in currencies:

            if currency != "UAH":
                converter_codes.append(
                    currency
                )

        self.from_combo["values"] = converter_codes
        self.to_combo["values"] = converter_codes

        if "USD" in converter_codes:
            self.to_var.set("USD")

        elif len(converter_codes) > 1:
            self.to_var.set(
                converter_codes[1]
            )

        if filename:

            self.file_label.config(
                text=filename,
                foreground="#222222"
            )

        self.status_var.set(
            f"Завантажено {len(self.df)} записів"
        )

        self.on_currency_changed()

    # ========================================================
    # ЗМІНА ВАЛЮТИ
    # ========================================================

    def on_currency_changed(
        self,
        event=None
    ):

        if self.df is None:
            return

        currency = (
            self.currency_var
            .get()
            .upper()
        )

        self.selected_df = self.df[
            self.df["Код"]
            .astype(str)
            .str.upper()
            == currency
        ].copy()

        if self.selected_df.empty:
            return

        start = (
            self.selected_df["Дата"]
            .min()
            .strftime("%d.%m.%Y")
        )

        end = (
            self.selected_df["Дата"]
            .max()
            .strftime("%d.%m.%Y")
        )

        self.info_label.config(
            text=(
                f"{start} — {end} "
                f"• {len(self.selected_df)} записів"
            )
        )

        self.plot_history()

    # ========================================================
    # ВІДКРИТТЯ JSON
    # ========================================================

    def open_json(self):

        filename = filedialog.askopenfilename(
            title="Виберіть JSON-файл",
            filetypes=[
                ("JSON files", "*.json"),
                ("All files", "*.*")
            ]
        )

        if not filename:
            return

        try:

            with open(
                filename,
                "r",
                encoding="utf-8"
            ) as file:

                data = json.load(file)

            df = pd.DataFrame(data)

            self.set_data(
                df,
                filename
            )

        except Exception as error:

            messagebox.showerror(
                "Помилка",
                f"Не вдалося прочитати JSON:\n\n{error}"
            )

    # ========================================================
    # ЗБЕРЕЖЕННЯ JSON
    # ========================================================

    def save_json(self):

        if self.df is None:

            messagebox.showwarning(
                "Немає даних",
                "Спочатку завантажте дані."
            )

            return

        filename = filedialog.asksaveasfilename(
            title="Зберегти дані",
            defaultextension=".json",
            filetypes=[
                ("JSON files", "*.json")
            ]
        )

        if not filename:
            return

        records = []

        for _, row in self.df.iterrows():

            records.append({
                "Дата": row["Дата"].strftime(
                    "%Y-%m-%d"
                ),
                "Код": str(row["Код"]),
                "Валюта": str(row["Валюта"]),
                "Курс": float(row["Курс"]),
                "Кількість одиниць": int(
                    row["Кількість одиниць"]
                )
            })

        with open(
            filename,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                records,
                file,
                ensure_ascii=False,
                indent=4
            )

        self.status_var.set(
            "Дані збережено"
        )

        messagebox.showinfo(
            "Готово",
            "Дані успішно збережено."
        )

    # ========================================================
    # ДІАЛОГ НБУ
    # ========================================================

    def download_nbu_dialog(self):

        dialog = tk.Toplevel(
            self.root
        )

        dialog.title(
            "Завантаження даних НБУ"
        )

        dialog.geometry(
            "440x250"
        )

        dialog.resizable(
            False,
            False
        )

        dialog.transient(
            self.root
        )

        dialog.grab_set()

        frame = ttk.Frame(
            dialog,
            padding=20
        )

        frame.pack(
            fill="both",
            expand=True
        )

        start_var = tk.StringVar(
            value=(
                pd.Timestamp.today()
                - pd.Timedelta(days=365)
            ).strftime("%Y-%m-%d")
        )

        end_var = tk.StringVar(
            value=pd.Timestamp.today().strftime(
                "%Y-%m-%d"
            )
        )

        ttk.Label(
            frame,
            text="Початкова дата (РРРР-ММ-ДД)"
        ).pack(
            anchor="w"
        )

        ttk.Entry(
            frame,
            textvariable=start_var
        ).pack(
            fill="x",
            pady=(4, 12)
        )

        ttk.Label(
            frame,
            text="Кінцева дата (РРРР-ММ-ДД)"
        ).pack(
            anchor="w"
        )

        ttk.Entry(
            frame,
            textvariable=end_var
        ).pack(
            fill="x",
            pady=(4, 15)
        )

        def start_download():

            try:

                start_date = pd.to_datetime(
                    start_var.get(),
                    format="%Y-%m-%d"
                )

                end_date = pd.to_datetime(
                    end_var.get(),
                    format="%Y-%m-%d"
                )

                if start_date > end_date:
                    raise ValueError(
                        "Початкова дата пізніша за кінцеву."
                    )

            except ValueError as error:

                messagebox.showerror(
                    "Помилка",
                    str(error),
                    parent=dialog
                )

                return

            dialog.destroy()

            self.download_nbu(
                start_date,
                end_date
            )

        ttk.Button(
            frame,
            text="Завантажити",
            command=start_download,
            style="Big.TButton"
        ).pack(
            fill="x"
        )

    # ========================================================
    # ЗАВАНТАЖЕННЯ НБУ
    # ========================================================

    def download_nbu(
        self,
        start_date,
        end_date
    ):

        self.set_busy(True)

        self.status_var.set(
            "Завантаження даних НБУ..."
        )

        def worker():

            try:

                params = {
                    "start": start_date.strftime(
                        "%Y%m%d"
                    ),
                    "end": end_date.strftime(
                        "%Y%m%d"
                    ),
                    "sort": "exchangedate",
                    "order": "asc",
                    "json": ""
                }

                response = requests.get(
                    NBU_URL,
                    params=params,
                    timeout=30
                )

                response.raise_for_status()

                data = response.json()

                if not data:

                    raise ValueError(
                        "НБУ не повернув даних."
                    )

                df = pd.DataFrame(
                    data
                )

                self.root.after(
                    0,
                    lambda: self.download_finished(
                        df
                    )
                )

            except Exception as error:

                self.root.after(
                    0,
                    lambda: self.download_failed(
                        error
                    )
                )

        threading.Thread(
            target=worker,
            daemon=True
        ).start()

    def download_finished(
        self,
        df
    ):

        self.set_busy(False)

        self.set_data(df)

        answer = messagebox.askyesno(
            "Дані завантажено",
            (
                f"Отримано {len(df)} записів.\n\n"
                "Зберегти їх у JSON?"
            )
        )

        if answer:
            self.save_json()

    def download_failed(
        self,
        error
    ):

        self.set_busy(False)

        self.status_var.set(
            "Помилка завантаження"
        )

        messagebox.showerror(
            "Помилка НБУ",
            str(error)
        )

    # ========================================================
    # РОЗРАХУНОК КУРСУ ЗА ОДИНИЦЮ
    # ========================================================

    def rate_per_unit(
        self,
        df
    ):

        units = (
            df["Кількість одиниць"]
            .astype(float)
            .to_numpy()
            .copy()
        )

        units[units == 0] = 1

        rates = (
            df["Курс"]
            .astype(float)
            .to_numpy()
        )

        return rates / units

    # ========================================================
    # ГРАФІК ІСТОРІЇ
    # ========================================================

    def plot_history(self):

        if (
            self.selected_df is None
            or self.selected_df.empty
        ):
            return

        rates = self.rate_per_unit(
            self.selected_df
        )

        self.ax.clear()

        self.ax.plot(
            self.selected_df["Дата"],
            rates,
            linewidth=1.8,
            label="Курс"
        )

        currency = (
            self.currency_var
            .get()
        )

        self.ax.set_title(
            f"Курс {currency}",
            fontsize=13,
            fontweight="bold"
        )

        self.ax.set_xlabel(
            "Дата"
        )

        self.ax.set_ylabel(
            "UAH за 1 одиницю"
        )

        self.ax.grid(
            True,
            alpha=0.25
        )

        self.ax.legend()

        self.figure.autofmt_xdate()

        self.figure.tight_layout()

        self.canvas.draw()

    # ========================================================
    # ІНФОРМАЦІЯ ПРО КУРС
    # ========================================================

    def show_history_info(self):

        if self.selected_df is None:
            return

        rates = self.rate_per_unit(
            self.selected_df
        )

        messagebox.showinfo(
            "Інформація",
            (
                f"Валюта: {self.currency_var.get()}\n\n"
                f"Початок: "
                f"{self.selected_df['Дата'].min().date()}\n"
                f"Кінець: "
                f"{self.selected_df['Дата'].max().date()}\n"
                f"Записів: {len(self.selected_df)}\n\n"
                f"Мінімум: {rates.min():.6f} UAH\n"
                f"Максимум: {rates.max():.6f} UAH\n"
                f"Останній курс: {rates[-1]:.6f} UAH"
            )
        )

    # ========================================================
    # ОСТАННІ КУРСИ ДЛЯ КОНВЕРТЕРА
    # ========================================================

    def get_latest_rates(self):

        if self.df is None:
            return {}

        latest = (
            self.df
            .sort_values("Дата")
            .groupby(
                "Код",
                as_index=False
            )
            .tail(1)
        )

        rates = {
            "UAH": 1.0
        }

        for _, row in latest.iterrows():

            units = float(
                row["Кількість одиниць"]
            )

            if units == 0:
                units = 1

            rates[
                str(row["Код"]).upper()
            ] = (
                float(row["Курс"])
                / units
            )

        return rates

    # ========================================================
    # КОНВЕРТЕР
    # ========================================================

    def swap_converter(self):

        first = self.from_var.get()
        second = self.to_var.get()

        self.from_var.set(
            second
        )

        self.to_var.set(
            first
        )

    def convert(self):

        rates = self.get_latest_rates()

        if not rates:

            messagebox.showwarning(
                "Немає даних",
                (
                    "Спочатку завантажте "
                    "або відкрийте JSON."
                )
            )

            return

        try:

            amount = float(
                self.amount_var
                .get()
                .replace(",", ".")
            )

        except ValueError:

            messagebox.showerror(
                "Помилка",
                "Введіть правильну суму."
            )

            return

        source = self.from_var.get()
        target = self.to_var.get()

        if (
            source not in rates
            or target not in rates
        ):

            messagebox.showerror(
                "Помилка",
                "Оберіть доступні валюти."
            )

            return

        result = (
            amount
            * rates[source]
            / rates[target]
        )

        self.convert_result.config(
            text=(
                f"{amount:,.2f} {source}"
                f"  =  "
                f"{result:,.6f} {target}"
            )
        )

    # ========================================================
    # ЗАПУСК ПРОГНОЗУ
    # ========================================================

    def start_prediction(self):

        if self.df is None:

            messagebox.showwarning(
                "Немає даних",
                (
                    "Спочатку завантажте "
                    "або відкрийте JSON."
                )
            )

            return

        currency = (
            self.currency_var
            .get()
            .upper()
        )

        self.selected_df = self.df[
            self.df["Код"]
            .astype(str)
            .str.upper()
            == currency
        ].copy()

        if len(self.selected_df) < WINDOW + 20:

            messagebox.showwarning(
                "Недостатньо даних",
                (
                    f"Для прогнозу потрібно "
                    f"щонайменше {WINDOW + 20} записів."
                )
            )

            return

        try:

            days = int(
                self.days_var.get()
            )

            if days <= 0:
                raise ValueError

        except ValueError:

            messagebox.showerror(
                "Помилка",
                (
                    "Кількість днів повинна "
                    "бути додатним цілим числом."
                )
            )

            return

        self.set_busy(True)

        self.status_var.set(
            "Навчання нейромережі..."
        )

        data_copy = (
            self.selected_df.copy()
        )

        def worker():

            try:

                result = self.make_prediction(
                    data_copy,
                    days
                )

                self.root.after(
                    0,
                    lambda: self.prediction_finished(
                        result
                    )
                )

            except Exception as error:

                self.root.after(
                    0,
                    lambda: self.prediction_failed(
                        error
                    )
                )

        threading.Thread(
            target=worker,
            daemon=True
        ).start()

    # ========================================================
    # НЕЙРОМЕРЕЖА
    # ========================================================

    def make_prediction(
        self,
        df,
        days
    ):

        work = (
            df
            .sort_values("Дата")
            .reset_index(drop=True)
        )

        rates = self.rate_per_unit(
            work
        )

        X = []
        y = []

        for i in range(
            WINDOW,
            len(rates)
        ):

            X.append(
                rates[
                    i - WINDOW:i
                ]
            )

            y.append(
                rates[i]
            )

        X = np.asarray(X)
        y = np.asarray(y)

        split = int(
            len(X) * 0.8
        )

        if (
            split <= 0
            or split >= len(X)
        ):

            raise ValueError(
                "Недостатньо даних для навчання."
            )

        scaler_x = StandardScaler()
        scaler_y = StandardScaler()

        X_train = scaler_x.fit_transform(
            X[:split]
        )

        X_test = scaler_x.transform(
            X[split:]
        )

        y_train = scaler_y.fit_transform(
            y[:split].reshape(-1, 1)
        ).ravel()

        model = MLPRegressor(
            hidden_layer_sizes=(64, 32),
            activation="relu",
            solver="adam",
            max_iter=2000,
            early_stopping=True,
            random_state=42
        )

        model.fit(
            X_train,
            y_train
        )

        test_scaled = model.predict(
            X_test
        )

        test_prediction = (
            scaler_y
            .inverse_transform(
                test_scaled.reshape(-1, 1)
            )
            .ravel()
        )

        mae = mean_absolute_error(
            y[split:],
            test_prediction
        )

        history = list(
            rates
        )

        future = []

        for _ in range(days):

            last_values = (
                np.asarray(
                    history[-WINDOW:]
                )
                .reshape(1, -1)
            )

            scaled_input = (
                scaler_x.transform(
                    last_values
                )
            )

            predicted_scaled = (
                model.predict(
                    scaled_input
                )[0]
            )

            predicted = (
                scaler_y
                .inverse_transform(
                    np.array(
                        [[predicted_scaled]]
                    )
                )[0, 0]
            )

            predicted = max(
                float(predicted),
                0.000001
            )

            future.append(
                predicted
            )

            history.append(
                predicted
            )

        future_dates = pd.date_range(
            start=work["Дата"].iloc[-1],
            periods=days + 1,
            freq="B"
        )[1:]

        return {
            "currency": str(
                work["Код"].iloc[0]
            ),
            "mae": float(mae),
            "last_date": work["Дата"].iloc[-1],
            "history_dates": (
                work["Дата"].to_numpy()
            ),
            "history_rates": rates,
            "future_dates": (
                future_dates.to_numpy()
            ),
            "future": future
        }

    # ========================================================
    # ПРОГНОЗ ГОТОВИЙ
    # ========================================================

    def prediction_finished(
        self,
        result
    ):

        self.set_busy(False)

        self.prediction = result

        self.forecast_info.config(
            text=(
                f"MAE: {result['mae']:.6f}"
                f"   •   "
                f"Останній курс: "
                f"{result['history_rates'][-1]:.6f} UAH"
                f"   •   "
                f"Прогнозів: "
                f"{len(result['future'])}"
            )
        )

        self.forecast_text.config(
            state="normal"
        )

        self.forecast_text.delete(
            "1.0",
            "end"
        )

        for date, value in zip(
            result["future_dates"],
            result["future"]
        ):

            date_string = (
                pd.Timestamp(date)
                .strftime("%d.%m.%Y")
            )

            self.forecast_text.insert(
                "end",
                f"{date_string}  "
                f"{value:.6f} UAH\n"
            )

        self.forecast_text.config(
            state="disabled"
        )

        self.plot_forecast()

        self.status_var.set(
            "Прогноз готовий"
        )

        self.notebook.select(
            self.forecast_tab
        )

    # ========================================================
    # ПОМИЛКА ПРОГНОЗУ
    # ========================================================

    def prediction_failed(
        self,
        error
    ):

        self.set_busy(False)

        self.status_var.set(
            "Помилка прогнозу"
        )

        messagebox.showerror(
            "Помилка прогнозу",
            str(error)
        )

    # ========================================================
    # ГРАФІК ПРОГНОЗУ
    # ========================================================

    def plot_forecast(self):

        if self.prediction is None:
            return

        prediction = self.prediction

        self.forecast_ax.clear()

        self.forecast_ax.plot(
            prediction["history_dates"],
            prediction["history_rates"],
            label="Історичний курс",
            linewidth=1.8
        )

        self.forecast_ax.plot(
            prediction["future_dates"],
            prediction["future"],
            label="Прогноз",
            linewidth=2.0
        )

        self.forecast_ax.axvline(
            prediction["last_date"],
            linestyle="--",
            linewidth=1,
            label="Початок прогнозу"
        )

        self.forecast_ax.set_title(
            (
                f"{prediction['currency']}: "
                "історія + прогноз"
            ),
            fontsize=13,
            fontweight="bold"
        )

        self.forecast_ax.set_xlabel(
            "Дата"
        )

        self.forecast_ax.set_ylabel(
            "UAH за 1 одиницю"
        )

        self.forecast_ax.grid(
            True,
            alpha=0.25
        )

        self.forecast_ax.legend()

        self.forecast_figure.autofmt_xdate()

        self.forecast_figure.tight_layout()

        self.forecast_canvas.draw()

    # ========================================================
    # ЗБЕРЕЖЕННЯ ПРОГНОЗУ
    # ========================================================

    def save_forecast(self):

        if self.prediction is None:

            messagebox.showwarning(
                "Немає прогнозу",
                "Спочатку запустіть прогноз."
            )

            return

        prediction = self.prediction

        filename = filedialog.asksaveasfilename(
            title="Зберегти прогноз",
            defaultextension=".json",
            initialfile=(
                f"{prediction['currency']}_forecast.json"
            ),
            filetypes=[
                ("JSON files", "*.json")
            ]
        )

        if not filename:
            return

        records = []

        for index, (
            date,
            value
        ) in enumerate(
            zip(
                prediction["future_dates"],
                prediction["future"]
            ),
            start=1
        ):

            records.append({
                "Дата": (
                    pd.Timestamp(date)
                    .strftime("%Y-%m-%d")
                ),
                "Крок": index,
                "Прогноз": round(
                    float(value),
                    6
                )
            })

        with open(
            filename,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                records,
                file,
                ensure_ascii=False,
                indent=4
            )

        self.status_var.set(
            "Прогноз збережено"
        )

        messagebox.showinfo(
            "Готово",
            "Прогноз успішно збережено."
        )

    # ========================================================
    # ІНДИКАТОР ЗАВАНТАЖЕННЯ
    # ========================================================

    def set_busy(
        self,
        busy
    ):

        if busy:
            self.progress.start(10)
        else:
            self.progress.stop()


# ============================================================
# ЗАПУСК
# ============================================================

def main():

    root = tk.Tk()

    app = CurrencyApp(
        root
    )

    root.mainloop()


if __name__ == "__main__":
    main()
