# ========================================================
# ВКЛАДКА КОНВЕРТЕРА
# ========================================================
import tkinter as tk
from tkinter import ttk    

class ConverterTab:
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