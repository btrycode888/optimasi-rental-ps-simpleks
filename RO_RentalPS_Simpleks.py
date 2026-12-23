import sys
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QGridLayout, QLabel, QDoubleSpinBox, QPushButton, QTableWidget,
    QTableWidgetItem, QTabWidget, QGroupBox, QMessageBox, QHeaderView,
    QTextEdit, QFrame, QProgressBar
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QColor


# =====================================================================
# BAGIAN 1: LOGIKA MURNI METODE SIMPLEKS PRIMAL (FROM SCRATCH)
# =====================================================================
class SimplexSolver:
    def __init__(self, c, A, b, var_names, constraint_names):
        self.c = c
        self.A = A
        self.b = b
        self.var_names = var_names
        self.constraint_names = constraint_names
        self.num_vars = len(c)
        self.num_constraints = len(A)
        self.iterations = []

    def solve(self):
        slack_names = [f"S{i+1}" for i in range(self.num_constraints)]
        headers = self.var_names + slack_names + ["RHS"]
        basis = slack_names.copy()

        tableau = []
        for i in range(self.num_constraints):
            row = list(self.A[i])
            slack_row = [1.0 if i == j else 0.0 for j in range(self.num_constraints)]
            row.extend(slack_row)
            row.append(float(self.b[i]))
            tableau.append(row)

        z_row = [-float(val) for val in self.c] + [0.0] * self.num_constraints + [0.0]
        tableau.append(z_row)

        self.iterations.append({
            "step": 0,
            "desc": "Tabel Awal (Iterasi 0)",
            "headers": headers,
            "basis": basis.copy(),
            "tableau": [r[:] for r in tableau],
            "pivot_col": None,
            "pivot_row": None,
            "pivot_val": None
        })

        step = 1
        max_iter = 50
        while step <= max_iter:
            z_row = tableau[-1][:-1]
            min_val = min(z_row)

            if min_val >= -1e-9:
                break

            pivot_col = z_row.index(min_val)
            entering_var = headers[pivot_col]

            min_ratio = float("inf")
            pivot_row = -1
            for i in range(self.num_constraints):
                col_val = tableau[i][pivot_col]
                if col_val > 1e-9:
                    ratio = tableau[i][-1] / col_val
                    if ratio < min_ratio:
                        min_ratio = ratio
                        pivot_row = i

            if pivot_row == -1:
                return None, "Solusi tidak terbatas (Unbounded). Periksa kembali nilai kendala."

            leaving_var = basis[pivot_row]
            pivot_val = tableau[pivot_row][pivot_col]

            self.iterations[-1]["pivot_col"] = pivot_col
            self.iterations[-1]["pivot_row"] = pivot_row
            self.iterations[-1]["pivot_val"] = pivot_val

            tableau[pivot_row] = [x / pivot_val for x in tableau[pivot_row]]

            for i in range(len(tableau)):
                if i != pivot_row:
                    factor = tableau[i][pivot_col]
                    tableau[i] = [
                        tableau[i][j] - factor * tableau[pivot_row][j]
                        for j in range(len(tableau[i]))
                    ]

            basis[pivot_row] = entering_var

            self.iterations.append({
                "step": step,
                "desc": f"Iterasi {step}: {entering_var} masuk basis, menggantikan {leaving_var} (Pivot = {pivot_val:.2f})",
                "headers": headers,
                "basis": basis.copy(),
                "tableau": [r[:] for r in tableau],
                "pivot_col": None,
                "pivot_row": None,
                "pivot_val": None
            })
            step += 1

        result = {var: 0.0 for var in self.var_names}
        for i, b_var in enumerate(basis):
            if b_var in result:
                result[b_var] = max(0.0, tableau[i][-1])

        z_max = tableau[-1][-1]
        return {"variables": result, "z_max": z_max, "iterations": self.iterations}, None


# =====================================================================
# BAGIAN 2: ANTARMUKA PENGGUNA (GUI PySide6)
# =====================================================================
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Rental PS Smart - Pencatat Harian & Optimasi Simpleks")
        self.resize(1120, 740)

        self.jam_ps3 = 0.0
        self.jam_ps4 = 0.0
        self.jam_ps5 = 0.0
        self.last_z_max = 0.0

        self.apply_dark_theme()
        self.init_ui()
        self.update_kasir_ui()

    def apply_dark_theme(self):
        self.setStyleSheet("""
            QMainWindow { background-color: #181825; }
            QWidget { color: #cdd6f4; font-family: 'Segoe UI', Arial, sans-serif; font-size: 13px; }
            QGroupBox {
                background-color: #1e1e2e;
                border: 1px solid #313244;
                border-radius: 8px;
                margin-top: 12px;
                padding: 14px;
                font-weight: bold;
                color: #89b4fa;
            }
            QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 6px; }
            QDoubleSpinBox {
                background-color: #313244;
                border: 1px solid #45475a;
                border-radius: 5px;
                padding: 5px 8px;
                color: #ffffff;
                font-weight: bold;
            }
            QDoubleSpinBox:focus { border: 1px solid #89b4fa; }
            QPushButton#btnPrimary {
                background-color: #89b4fa;
                color: #11111b;
                border: none;
                border-radius: 6px;
                padding: 10px 20px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton#btnPrimary:hover { background-color: #b4befe; }
            QPushButton#btnAdd {
                background-color: #a6e3a1;
                color: #11111b;
                border: none;
                border-radius: 5px;
                padding: 7px 11px;
                font-weight: bold;
                font-size: 12px;
            }
            QPushButton#btnAdd:hover { background-color: #94e2d5; }
            QPushButton#btnSub {
                background-color: #f38ba8;
                color: #11111b;
                border: none;
                border-radius: 5px;
                padding: 7px 11px;
                font-weight: bold;
                font-size: 12px;
            }
            QPushButton#btnSub:hover { background-color: #eba0ac; }
            QPushButton#btnReset {
                background-color: #45475a;
                color: #cdd6f4;
                border: none;
                border-radius: 6px;
                padding: 10px 18px;
                font-weight: bold;
            }
            QPushButton#btnReset:hover { background-color: #585b70; }
            QTabWidget::pane {
                border: 1px solid #313244;
                background-color: #1e1e2e;
                border-radius: 6px;
            }
            QTabBar::tab {
                background-color: #181825;
                color: #a6adc8;
                padding: 9px 18px;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                margin-right: 4px;
            }
            QTabBar::tab:selected {
                background-color: #1e1e2e;
                color: #89b4fa;
                font-weight: bold;
                border: 1px solid #313244;
                border-bottom: none;
            }
            QTableWidget {
                background-color: #181825;
                gridline-color: #313244;
                border: 1px solid #313244;
                border-radius: 5px;
            }
            QHeaderView::section {
                background-color: #313244;
                color: #cdd6f4;
                padding: 6px;
                border: 1px solid #45475a;
                font-weight: bold;
            }
            QTextEdit {
                background-color: #181825;
                border: 1px solid #313244;
                border-radius: 6px;
                padding: 10px;
                font-size: 13px;
            }
            QFrame#card {
                background-color: #313244;
                border-radius: 8px;
                padding: 12px;
            }
            QProgressBar {
                border: 1px solid #45475a;
                border-radius: 6px;
                text-align: center;
                background-color: #181825;
                color: #ffffff;
                font-weight: bold;
                height: 24px;
            }
            QProgressBar::chunk {
                background-color: #a6e3a1;
                border-radius: 5px;
            }
        """)

    def init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(18, 16, 18, 16)
        main_layout.setSpacing(12)

        title = QLabel("🎮 Rental PS Smart - Catatan Harian & Optimasi Simpleks")
        title.setFont(QFont("Segoe UI", 16, QFont.Bold))
        subtitle = QLabel("Atur tarif & kapasitas sekali di awal, catat jam main konsumen harian, lalu bandingkan dengan target optimal Simpleks.")
        subtitle.setStyleSheet("color: #a6adc8;")
        main_layout.addWidget(title)
        main_layout.addWidget(subtitle)

        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)

        self.tab_setup = QWidget()
        self.setup_config_tab()
        self.tabs.addTab(self.tab_setup, "1. Pengaturan Awal")

        self.tab_kasir = QWidget()
        self.setup_kasir_tab()
        self.tabs.addTab(self.tab_kasir, "2. Catat Main Harian")

        self.tab_result = QWidget()
        self.setup_result_tab()
        self.tabs.addTab(self.tab_result, "3. Hasil Optimasi Simpleks")

        self.tab_steps = QWidget()
        self.setup_steps_tab()
        self.tabs.addTab(self.tab_steps, "4. Tabel Iterasi Simpleks")

    def make_spin(self, val, max_val=1000000, step=1, suffix=""):
        sb = QDoubleSpinBox()
        sb.setRange(0, max_val)
        sb.setSingleStep(step)
        sb.setValue(val)
        sb.setDecimals(2 if step < 1 else 0)
        if suffix:
            sb.setSuffix(suffix)
        return sb

    def format_durasi(self, jam_float):
        total_menit = int(round(jam_float * 60))
        jam = total_menit // 60
        menit = total_menit % 60
        if menit == 0:
            return f"{jam} Jam"
        elif jam == 0:
            return f"{menit} Menit"
        return f"{jam} Jam {menit} Menit"

    # ---------------- TAB 1: PENGATURAN AWAL ----------------
    def setup_config_tab(self):
        layout = QVBoxLayout(self.tab_setup)
        layout.setSpacing(14)

        gb_z = QGroupBox("Tarif Sewa per Jam (Fungsi Tujuan: Maksimasi Pendapatan Z)")
        grid_z = QGridLayout(gb_z)
        self.z1 = self.make_spin(5000, 1000000, 500, " Rp/jam")
        self.z2 = self.make_spin(10000, 1000000, 500, " Rp/jam")
        self.z3 = self.make_spin(30000, 1000000, 500, " Rp/jam")

        for w in (self.z1, self.z2, self.z3):
            w.valueChanged.connect(self.update_kasir_ui)

        grid_z.addWidget(QLabel("PS3 (x₁) :"), 0, 0)
        grid_z.addWidget(self.z1, 0, 1)
        grid_z.addWidget(QLabel("PS4 (x₂) :"), 0, 2)
        grid_z.addWidget(self.z2, 0, 3)
        grid_z.addWidget(QLabel("PS5 (x₃) :"), 0, 4)
        grid_z.addWidget(self.z3, 0, 5)
        layout.addWidget(gb_z)

        gb_c = QGroupBox("Kendala / Batasan Operasional Harian (Sesuai Perhitungan Folio)")
        grid_c = QGridLayout(gb_c)

        headers = ["Kendala", "PS3 (x₁)", "PS4 (x₂)", "PS5 (x₃)", "Tanda", "Batas Maksimal (RHS)"]
        for col, h in enumerate(headers):
            lbl = QLabel(h)
            lbl.setStyleSheet("color: #f9e2af; font-weight: bold;")
            grid_c.addWidget(lbl, 0, col)

        # Kendala 1: Daya Listrik (Watt)
        self.a11 = self.make_spin(120, 10000, 10)
        self.a12 = self.make_spin(180, 10000, 10)
        self.a13 = self.make_spin(250, 10000, 10)
        self.b1 = self.make_spin(1800, 100000, 100, " Watt")
        grid_c.addWidget(QLabel("Daya Listrik (Watt)"), 1, 0)
        grid_c.addWidget(self.a11, 1, 1)
        grid_c.addWidget(self.a12, 1, 2)
        grid_c.addWidget(self.a13, 1, 3)
        grid_c.addWidget(QLabel("≤"), 1, 4, Qt.AlignCenter)
        grid_c.addWidget(self.b1, 1, 5)

        # Kendala 2, 3, 4: Batas Ketersediaan Unit Masing-Masing PS
        self.max_ps3 = self.make_spin(8, 100, 1, " Unit")
        self.max_ps4 = self.make_spin(4, 100, 1, " Unit")
        self.max_ps5 = self.make_spin(2, 100, 1, " Unit")
        lbl_unit = QLabel("Batas maksimal unit per konsol (x₁ ≤ 8, x₂ ≤ 4, x₃ ≤ 2)")
        lbl_unit.setStyleSheet("color: #a6adc8; font-style: italic;")
        lbl_unit.setAlignment(Qt.AlignCenter)

        grid_c.addWidget(QLabel("Kapasitas Unit PS"), 2, 0)
        grid_c.addWidget(self.max_ps3, 2, 1)
        grid_c.addWidget(self.max_ps4, 2, 2)
        grid_c.addWidget(self.max_ps5, 2, 3)
        grid_c.addWidget(QLabel("≤"), 2, 4, Qt.AlignCenter)
        grid_c.addWidget(QLabel("Masing-masing"), 2, 5, Qt.AlignCenter)

        # Kendala 5: Jam Operasional Buka (Sama rata untuk ketiga PS)
        self.b5 = self.make_spin(12, 500, 1, " Jam")
        lbl_same = QLabel("Sama rata untuk PS3, PS4, & PS5 (x₁ + x₂ + x₃)")
        lbl_same.setStyleSheet("color: #a6adc8; font-style: italic;")
        lbl_same.setAlignment(Qt.AlignCenter)
        grid_c.addWidget(QLabel("Batas Total Jam Buka"), 3, 0)
        grid_c.addWidget(lbl_same, 3, 1, 1, 3)
        grid_c.addWidget(QLabel("≤"), 3, 4, Qt.AlignCenter)
        grid_c.addWidget(self.b5, 3, 5)

        layout.addWidget(gb_c)

        btn_layout = QHBoxLayout()
        btn_reset = QPushButton("Reset Default")
        btn_reset.setObjectName("btnReset")
        btn_reset.clicked.connect(self.reset_defaults)

        btn_solve = QPushButton("Simpan & Hitung Target Simpleks")
        btn_solve.setObjectName("btnPrimary")
        btn_solve.clicked.connect(self.calculate_simplex)

        btn_layout.addStretch()
        btn_layout.addWidget(btn_reset)
        btn_layout.addWidget(btn_solve)
        layout.addLayout(btn_layout)
        layout.addStretch()

    # ---------------- TAB 2: CATAT MAIN HARIAN ----------------
    def setup_kasir_tab(self):
        layout = QVBoxLayout(self.tab_kasir)
        layout.setSpacing(14)

        gb_input = QGroupBox("Tambah / Kurangi Jam Main Konsumen Hari Ini")
        grid = QGridLayout(gb_input)
        grid.setSpacing(12)

        for col, h in enumerate(["Jenis Konsol", "Tarif / Jam", "Total Jam Main", "Subtotal Pendapatan", "Aksi Cepat"]):
            lbl = QLabel(h)
            lbl.setStyleSheet("color: #f9e2af; font-weight: bold;")
            grid.addWidget(lbl, 0, col)

        self.lbl_rate_ps3 = QLabel()
        self.lbl_jam_ps3 = QLabel()
        self.lbl_sub_ps3 = QLabel()
        grid.addWidget(QLabel("PS3 (x₁)"), 1, 0)
        grid.addWidget(self.lbl_rate_ps3, 1, 1)
        grid.addWidget(self.lbl_jam_ps3, 1, 2)
        grid.addWidget(self.lbl_sub_ps3, 1, 3)
        grid.addLayout(self.make_btn_group("ps3"), 1, 4)

        self.lbl_rate_ps4 = QLabel()
        self.lbl_jam_ps4 = QLabel()
        self.lbl_sub_ps4 = QLabel()
        grid.addWidget(QLabel("PS4 (x₂)"), 2, 0)
        grid.addWidget(self.lbl_rate_ps4, 2, 1)
        grid.addWidget(self.lbl_jam_ps4, 2, 2)
        grid.addWidget(self.lbl_sub_ps4, 2, 3)
        grid.addLayout(self.make_btn_group("ps4"), 2, 4)

        self.lbl_rate_ps5 = QLabel()
        self.lbl_jam_ps5 = QLabel()
        self.lbl_sub_ps5 = QLabel()
        grid.addWidget(QLabel("PS5 (x₃)"), 3, 0)
        grid.addWidget(self.lbl_rate_ps5, 3, 1)
        grid.addWidget(self.lbl_jam_ps5, 3, 2)
        grid.addWidget(self.lbl_sub_ps5, 3, 3)
        grid.addLayout(self.make_btn_group("ps5"), 3, 4)

        layout.addWidget(gb_input)

        cards = QHBoxLayout()
        self.lbl_total_now = self.create_card(cards, "Total Pendapatan Saat Ini", "Rp 0", "#a6e3a1")
        self.lbl_target_ref = self.create_card(cards, "Target Optimal Simpleks (Z)", "Belum Dihitung", "#89b4fa")
        layout.addLayout(cards)

        gb_prog = QGroupBox("Pencapaian Hari Ini vs Potensi Maksimal Simpleks")
        vp = QVBoxLayout(gb_prog)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        vp.addWidget(self.progress)
        layout.addWidget(gb_prog)

        btn_row = QHBoxLayout()
        btn_clear = QPushButton("Reset Jam Hari Ini (Tutup Buku)")
        btn_clear.setObjectName("btnReset")
        btn_clear.clicked.connect(self.reset_kasir)
        btn_row.addStretch()
        btn_row.addWidget(btn_clear)
        layout.addLayout(btn_row)
        layout.addStretch()

    def make_btn_group(self, konsol):
        h = QHBoxLayout()
        h.setSpacing(6)

        b_min1 = QPushButton("-1 Jam")
        b_min1.setObjectName("btnSub")
        b_min1.clicked.connect(lambda: self.ubah_jam(konsol, -1.0))

        b_min30 = QPushButton("-30 m")
        b_min30.setObjectName("btnSub")
        b_min30.clicked.connect(lambda: self.ubah_jam(konsol, -0.5))

        b_plus30 = QPushButton("+30 m")
        b_plus30.setObjectName("btnAdd")
        b_plus30.clicked.connect(lambda: self.ubah_jam(konsol, 0.5))

        b_plus1 = QPushButton("+1 Jam")
        b_plus1.setObjectName("btnAdd")
        b_plus1.clicked.connect(lambda: self.ubah_jam(konsol, 1.0))

        b_plus2 = QPushButton("+2 Jam")
        b_plus2.setObjectName("btnAdd")
        b_plus2.clicked.connect(lambda: self.ubah_jam(konsol, 2.0))

        h.addWidget(b_min1)
        h.addWidget(b_min30)
        h.addWidget(b_plus30)
        h.addWidget(b_plus1)
        h.addWidget(b_plus2)
        return h

    def ubah_jam(self, konsol, delta):
        if konsol == "ps3":
            self.jam_ps3 = max(0.0, self.jam_ps3 + delta)
        elif konsol == "ps4":
            self.jam_ps4 = max(0.0, self.jam_ps4 + delta)
        elif konsol == "ps5":
            self.jam_ps5 = max(0.0, self.jam_ps5 + delta)
        self.update_kasir_ui()

    def reset_kasir(self):
        self.jam_ps3 = 0.0
        self.jam_ps4 = 0.0
        self.jam_ps5 = 0.0
        self.update_kasir_ui()

    def update_kasir_ui(self):
        r1, r2, r3 = self.z1.value(), self.z2.value(), self.z3.value()
        s1, s2, s3 = self.jam_ps3 * r1, self.jam_ps4 * r2, self.jam_ps5 * r3
        total = s1 + s2 + s3

        self.lbl_rate_ps3.setText(f"Rp {r1:,.0f}".replace(",", "."))
        self.lbl_rate_ps4.setText(f"Rp {r2:,.0f}".replace(",", "."))
        self.lbl_rate_ps5.setText(f"Rp {r3:,.0f}".replace(",", "."))

        self.lbl_jam_ps3.setText(self.format_durasi(self.jam_ps3))
        self.lbl_jam_ps4.setText(self.format_durasi(self.jam_ps4))
        self.lbl_jam_ps5.setText(self.format_durasi(self.jam_ps5))

        self.lbl_sub_ps3.setText(f"Rp {s1:,.0f}".replace(",", "."))
        self.lbl_sub_ps4.setText(f"Rp {s2:,.0f}".replace(",", "."))
        self.lbl_sub_ps5.setText(f"Rp {s3:,.0f}".replace(",", "."))

        self.lbl_total_now.setText(f"Rp {total:,.0f}".replace(",", "."))

        if self.last_z_max > 0:
            self.lbl_target_ref.setText(f"Rp {self.last_z_max:,.0f}".replace(",", "."))
            pct = min(100, int((total / self.last_z_max) * 100))
            self.progress.setValue(pct)
            self.progress.setFormat(f"{pct}% dari Target Optimal Simpleks")
        else:
            self.progress.setValue(0)
            self.progress.setFormat("Hitung Target Simpleks di Tab 1 terlebih dahulu")

    # ---------------- TAB 3: HASIL OPTIMASI ----------------
    def setup_result_tab(self):
        layout = QVBoxLayout(self.tab_result)
        layout.setSpacing(14)

        cards_layout = QHBoxLayout()
        self.lbl_zmax = self.create_card(cards_layout, "Potensi Maksimal (Z)", "Rp 0", "#a6e3a1")
        self.lbl_x1 = self.create_card(cards_layout, "Saran PS3 (x₁)", "0", "#89b4fa")
        self.lbl_x2 = self.create_card(cards_layout, "Saran PS4 (x₂)", "0", "#f9e2af")
        self.lbl_x3 = self.create_card(cards_layout, "Saran PS5 (x₃)", "0", "#f38ba8")
        layout.addLayout(cards_layout)

        self.txt_summary = QTextEdit()
        self.txt_summary.setReadOnly(True)
        self.txt_summary.setPlaceholderText("Klik 'Simpan & Hitung Target Simpleks' di Tab 1 untuk melihat analisis...")
        layout.addWidget(self.txt_summary)

    def create_card(self, parent_layout, title, value, color):
        frame = QFrame()
        frame.setObjectName("card")
        v = QVBoxLayout(frame)
        lbl_t = QLabel(title)
        lbl_t.setStyleSheet("color: #a6adc8; font-size: 12px;")
        lbl_v = QLabel(value)
        lbl_v.setFont(QFont("Segoe UI", 17, QFont.Bold))
        lbl_v.setStyleSheet(f"color: {color};")
        v.addWidget(lbl_t)
        v.addWidget(lbl_v)
        parent_layout.addWidget(frame)
        return lbl_v

    # ---------------- TAB 4: TABEL ITERASI ----------------
    def setup_steps_tab(self):
        layout = QVBoxLayout(self.tab_steps)
        self.steps_tabs = QTabWidget()
        layout.addWidget(self.steps_tabs)

        note = QLabel("💡 Tips Belajar: Sel hijau adalah Elemen Pivot, baris/kolom abu-abu adalah Baris & Kolom Pivot untuk proses OBE ke iterasi berikutnya.")
        note.setStyleSheet("color: #f9e2af; font-size: 12px;")
        layout.addWidget(note)

    def reset_defaults(self):
        self.z1.setValue(5000); self.z2.setValue(10000); self.z3.setValue(30000)
        self.a11.setValue(120); self.a12.setValue(180);  self.a13.setValue(250); self.b1.setValue(1800)
        self.max_ps3.setValue(8); self.max_ps4.setValue(4); self.max_ps5.setValue(2)
        self.b5.setValue(12)

    def calculate_simplex(self):
        c = [self.z1.value(), self.z2.value(), self.z3.value()]
        A = [
            [self.a11.value(), self.a12.value(), self.a13.value()],  # S1: Daya Listrik
            [1.0, 0.0, 0.0],                                         # S2: Kapasitas PS3
            [0.0, 1.0, 0.0],                                         # S3: Kapasitas PS4
            [0.0, 0.0, 1.0],                                         # S4: Kapasitas PS5
            [1.0, 1.0, 1.0],                                         # S5: Batas Jam Buka
        ]
        b = [
            self.b1.value(),
            self.max_ps3.value(),
            self.max_ps4.value(),
            self.max_ps5.value(),
            self.b5.value(),
        ]

        solver = SimplexSolver(
            c, A, b,
            ["x1", "x2", "x3"],
            ["Listrik", "Kapasitas PS3", "Kapasitas PS4", "Kapasitas PS5", "Jam Buka"]
        )
        res, err = solver.solve()

        if err:
            QMessageBox.warning(self, "Peringatan", err)
            return

        v = res["variables"]
        z_max = res["z_max"]
        self.last_z_max = z_max

        self.lbl_zmax.setText(f"Rp {z_max:,.0f}".replace(",", "."))
        self.lbl_x1.setText(f"{v['x1']:.2f} Unit/Jam")
        self.lbl_x2.setText(f"{v['x2']:.2f} Unit/Jam")
        self.lbl_x3.setText(f"{v['x3']:.2f} Unit/Jam")

        sisa_listrik = b[0] - (A[0][0]*v['x1'] + A[0][1]*v['x2'] + A[0][2]*v['x3'])
        sisa_jam = b[4] - (v['x1'] + v['x2'] + v['x3'])

        summary = (
            f"=== MODEL MATEMATIKA (SESUAI FOLIO) ===\n"
            f"Fungsi Tujuan (Max Z) : {c[0]:,.0f}x₁ + {c[1]:,.0f}x₂ + {c[2]:,.0f}x₃\n"
            f"1. Kendala Listrik    : {A[0][0]:.0f}x₁ + {A[0][1]:.0f}x₂ + {A[0][2]:.0f}x₃ ≤ {b[0]:.0f} Watt\n"
            f"2. Kapasitas PS3      : x₁ ≤ {b[1]:.0f} unit\n"
            f"3. Kapasitas PS4      : x₂ ≤ {b[2]:.0f} unit\n"
            f"4. Kapasitas PS5      : x₃ ≤ {b[3]:.0f} unit\n"
            f"5. Batas Jam Buka     : x₁ + x₂ + x₃ ≤ {b[4]:.0f} Jam\n\n"
            f"=== KESIMPULAN OPTIMAL ===\n"
            f"Pendapatan maksimal optimal sebesar Rp {z_max:,.0f} dengan kombinasi:\n"
            f"• PS3 (x₁) : {v['x1']:.2f} Unit/Jam\n"
            f"• PS4 (x₂) : {v['x2']:.2f} Unit/Jam\n"
            f"• PS5 (x₃) : {v['x3']:.2f} Unit/Jam\n"
            f"• Sisa Daya Listrik (S₁) : {max(0.0, sisa_listrik):.2f} Watt\n"
            f"• Sisa Jam Buka (S₅)     : {max(0.0, sisa_jam):.2f} Jam\n\n"
            f"Total iterasi hingga optimal: {len(res['iterations']) - 1} iterasi."
        )
        self.txt_summary.setText(summary)

        # Render Tabel Iterasi di Tab 4
        self.steps_tabs.clear()
        for it in res["iterations"]:
            page = QWidget()
            v_layout = QVBoxLayout(page)
            lbl_desc = QLabel(it["desc"])
            lbl_desc.setStyleSheet("font-weight: bold; color: #89b4fa;")
            v_layout.addWidget(lbl_desc)

            headers = ["Basis"] + it["headers"]
            tableau = it["tableau"]
            table = QTableWidget(len(tableau), len(headers))
            table.setHorizontalHeaderLabels(headers)
            table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
            table.verticalHeader().setVisible(False)

            for r_idx, row in enumerate(tableau):
                basis_name = it["basis"][r_idx] if r_idx < len(it["basis"]) else "Z"
                b_item = QTableWidgetItem(basis_name)
                b_item.setTextAlignment(Qt.AlignCenter)
                b_item.setFlags(b_item.flags() & ~Qt.ItemIsEditable)
                table.setItem(r_idx, 0, b_item)

                for c_idx, val in enumerate(row):
                    item = QTableWidgetItem(f"{val:.2f}")
                    item.setTextAlignment(Qt.AlignCenter)
                    item.setFlags(item.flags() & ~Qt.ItemIsEditable)

                    if it["pivot_row"] == r_idx and it["pivot_col"] == c_idx:
                        item.setBackground(QColor("#a6e3a1"))
                        item.setForeground(QColor("#11111b"))
                    elif it["pivot_row"] == r_idx or it["pivot_col"] == c_idx:
                        item.setBackground(QColor("#45475a"))

                    table.setItem(r_idx, c_idx + 1, item)

            v_layout.addWidget(table)
            tab_label = "Iterasi 0 (Awal)" if it["step"] == 0 else f"Iterasi {it['step']}"
            self.steps_tabs.addTab(page, tab_label)

        self.update_kasir_ui()
        self.tabs.setCurrentIndex(2)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
