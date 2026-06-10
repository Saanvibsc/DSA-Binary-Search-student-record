import tkinter as tk
from tkinter import font as tkfont
from tkinter import filedialog, messagebox, ttk

from bst_core import BST
from bst_operations import (
    COURSES,
    DEFAULT_STUDENTS,
    find_max,
    find_min,
    load_students_from_file,
    parse_students,
    path_to_node,
    range_search,
)
from validator import validate_id, validate_marks, validate_required


class GUI:
    def __init__(self, root):
        self.root = root
        self.root.title("BST Student Records")
        self.root.geometry("1450x920")
        self.root.minsize(1200, 800)

        # Remove OS title bar so our custom bar shows cleanly
        self.root.overrideredirect(True)
        self._is_maximized = False
        self._restore_geometry = "1450x920"
        self._drag_start_x = 0
        self._drag_start_y = 0

        self.bst = BST()
        self.visible_prns = set()
        self.operation_highlight_prns = set()
        self.operation_highlight_color = "#f59e0b"
        self.tree_view_label = "Full BST"
        self.status_var = tk.StringVar(value="Ready. Load a dataset or add a student manually.")
        self.tree_zoom = 1.0
        self._tree_origin_pending = True

        self._build_ui()
        self._load_default_students()

    def _build_ui(self):
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(2, weight=1)  # body row (was 1, shifted by title bar)

        # ── Custom title bar ──────────────────────────────────────────────────
        title_bar = tk.Frame(self.root, bg="#1e293b", height=36)
        title_bar.grid(row=0, column=0, sticky="ew")
        title_bar.columnconfigure(1, weight=1)
        title_bar.grid_propagate(False)

        # App icon / title
        tk.Label(
            title_bar, text="  🌳  BST Student Records",
            bg="#1e293b", fg="#f1f5f9",
            font=("Segoe UI", 10, "bold"),
        ).grid(row=0, column=0, sticky="w", padx=(4, 0))

        # Window-control buttons on the right
        btn_cfg = dict(bg="#1e293b", relief="flat", bd=0, width=4,
                       font=("Segoe UI", 11), cursor="hand2")
        btn_frame = tk.Frame(title_bar, bg="#1e293b")
        btn_frame.grid(row=0, column=2, sticky="e")

        self._min_btn = tk.Button(
            btn_frame, text="─", fg="#94a3b8",
            activebackground="#334155", activeforeground="#f1f5f9",
            command=self._minimize_window, **btn_cfg,
        )
        self._min_btn.pack(side="left")

        self._max_btn = tk.Button(
            btn_frame, text="□", fg="#94a3b8",
            activebackground="#334155", activeforeground="#f1f5f9",
            command=self._toggle_maximize, **btn_cfg,
        )
        self._max_btn.pack(side="left")

        tk.Button(
            btn_frame, text="✕", fg="#94a3b8",
            activebackground="#ef4444", activeforeground="#ffffff",
            command=self.root.destroy, **btn_cfg,
        ).pack(side="left", padx=(0, 2))

        # Drag-to-move (only works when not maximized)
        for widget in (title_bar,):
            widget.bind("<ButtonPress-1>",   self._drag_start)
            widget.bind("<B1-Motion>",        self._drag_motion)
            widget.bind("<Double-Button-1>",  lambda _e: self._toggle_maximize())
        # ─────────────────────────────────────────────────────────────────────

        form = ttk.Frame(self.root, padding=10)
        form.grid(row=1, column=0, sticky="ew")
        form.columnconfigure(0, weight=1)

        fields = ttk.Frame(form)
        fields.grid(row=0, column=0, sticky="ew")
        for column in range(4):
            fields.columnconfigure(column, weight=1)

        ttk.Label(fields, text="PRN").grid(row=0, column=0, sticky="w")
        self.prn_var = tk.StringVar()
        self.prn_entry = ttk.Combobox(fields, textvariable=self.prn_var, width=12)
        self.prn_entry.grid(row=1, column=0, padx=(0, 8), sticky="ew")
        self.prn_entry.bind("<<ComboboxSelected>>", self.fill_form_from_prn)
        self.prn_entry.bind("<FocusOut>", self.fill_form_from_prn)
        self.name_entry = self._add_entry(fields, "Name", 0, 1, width=14)
        ttk.Label(fields, text="Course").grid(row=0, column=2, sticky="w")
        self.course_var = tk.StringVar(value=COURSES[0])
        self.course_combo = ttk.Combobox(
            fields, textvariable=self.course_var, values=COURSES, width=8, state="readonly"
        )
        self.course_combo.grid(row=1, column=2, padx=(0, 8), sticky="ew")
        self.dob_entry = self._add_entry(fields, "Date of Birth", 0, 3, width=12)

        more_fields = ttk.Frame(form)
        more_fields.grid(row=1, column=0, sticky="ew", pady=(6, 0))
        for column in range(4):
            more_fields.columnconfigure(column, weight=1)
        self.city_entry = self._add_entry(more_fields, "City", 0, 0, width=12)
        self.dsa_entry = self._add_entry(more_fields, "DSA", 0, 1, width=8)
        self.os_entry = self._add_entry(more_fields, "Basics of OS", 0, 2, width=10)
        self.stats_entry = self._add_entry(more_fields, "Statistics and ML", 0, 3, width=12)

        action_row = ttk.Frame(form)
        action_row.grid(row=2, column=0, sticky="ew", pady=(8, 0))
        action_row.columnconfigure(1, weight=1)
        ttk.Button(action_row, text="Insert / Update", command=self.insert).grid(
            row=0, column=0, padx=(0, 6), sticky="w"
        )
        ttk.Button(action_row, text="Search", command=self.search).grid(row=0, column=1, sticky="w")

        actions = ttk.Frame(form)
        actions.grid(row=3, column=0, sticky="ew", pady=(8, 0))
        for column in range(3):
            actions.columnconfigure(column, weight=1)
        ttk.Button(actions, text="Delete by PRN", command=self.delete).grid(row=0, column=0, padx=(0, 6), sticky="ew")
        ttk.Button(actions, text="Clear Tree", command=self.clear).grid(row=0, column=1, padx=(0, 6), sticky="ew")
        ttk.Button(actions, text="Load Dataset File", command=self.load_dataset).grid(row=0, column=2, sticky="ew")

        range_row = ttk.Frame(form)
        range_row.grid(row=4, column=0, sticky="ew", pady=(8, 0))
        range_row.columnconfigure(5, weight=1)
        ttk.Label(range_row, text="Range PRN").grid(row=0, column=0, padx=(0, 4), sticky="w")
        self.range_low_entry = ttk.Entry(range_row, width=10)
        self.range_low_entry.grid(row=0, column=1, padx=(0, 4), sticky="w")
        self.range_high_entry = ttk.Entry(range_row, width=10)
        self.range_high_entry.grid(row=0, column=2, padx=(0, 6), sticky="w")
        ttk.Button(range_row, text="Range Search", command=self.range_search_ui).grid(
            row=0, column=3, padx=(0, 6), sticky="w"
        )
        ttk.Button(range_row, text="Display Sorted", command=self.display).grid(row=0, column=4, sticky="w")

        body = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        body.grid(row=2, column=0, padx=10, pady=(0, 10), sticky="nsew")

        left = ttk.Frame(body, padding=8)
        right = ttk.Frame(body, padding=8)
        body.add(left, weight=2)
        body.add(right, weight=3)

        left.columnconfigure(0, weight=1)
        left.rowconfigure(1, weight=1)
        right.columnconfigure(0, weight=1)
        right.rowconfigure(1, weight=6, minsize=430)
        right.rowconfigure(3, weight=1, minsize=160)

        ttk.Label(left, text="Editable Dataset (PRN is the BST key)").grid(row=0, column=0, sticky="w")

        # Dataset text area with scrollbars
        ds_frame = ttk.Frame(left)
        ds_frame.grid(row=1, column=0, sticky="nsew", pady=(6, 8))
        ds_frame.columnconfigure(0, weight=1)
        ds_frame.rowconfigure(0, weight=1)

        self.dataset_input = tk.Text(ds_frame, height=14, wrap="none")
        self.dataset_input.grid(row=0, column=0, sticky="nsew")

        ds_yscroll = ttk.Scrollbar(ds_frame, orient="vertical", command=self.dataset_input.yview)
        ds_yscroll.grid(row=0, column=1, sticky="ns")
        ds_xscroll = ttk.Scrollbar(ds_frame, orient="horizontal", command=self.dataset_input.xview)
        ds_xscroll.grid(row=1, column=0, sticky="ew")
        self.dataset_input.configure(yscrollcommand=ds_yscroll.set, xscrollcommand=ds_xscroll.set)

        self.dataset_input.insert("1.0", self._students_to_csv(DEFAULT_STUDENTS))
        ttk.Button(left, text="Add / Update Dataset Rows", command=self.load_pasted_dataset).grid(
            row=2, column=0, sticky="ew"
        )

        result_box = ttk.LabelFrame(left, text="Operation Result", padding=8)
        result_box.grid(row=3, column=0, sticky="ew", pady=(10, 0))
        result_box.columnconfigure(0, weight=1)
        self.result_text = tk.Text(result_box, height=8, wrap="word", state="disabled")
        self.result_text.grid(row=0, column=0, sticky="ew")
        res_scroll = ttk.Scrollbar(result_box, orient="vertical", command=self.result_text.yview)
        res_scroll.grid(row=0, column=1, sticky="ns")
        self.result_text.configure(yscrollcommand=res_scroll.set)

        compare = ttk.LabelFrame(left, text="Core BST Operations: PRN is the key", padding=8)
        compare.grid(row=4, column=0, sticky="ew", pady=(10, 0))
        compare.columnconfigure((0, 1, 2), weight=1)
        ttk.Button(compare, text="Find Min PRN", command=self.show_min).grid(row=0, column=0, padx=(0, 5), sticky="ew")
        ttk.Button(compare, text="Find Max PRN", command=self.show_max).grid(row=0, column=1, padx=5, sticky="ew")
        ttk.Button(compare, text="Path to PRN", command=self.path_ui).grid(row=0, column=2, padx=(5, 0), sticky="ew")
        ttk.Button(compare, text="Tree Height", command=self.show_height).grid(
            row=1, column=0, padx=(0, 5), pady=(8, 0), sticky="ew"
        )
        ttk.Button(compare, text="Node Count", command=self.show_node_count).grid(
            row=1, column=1, padx=5, pady=(8, 0), sticky="ew"
        )
        ttk.Button(compare, text="Show Full Tree", command=self.reset_tree_view).grid(
            row=1, column=2, padx=(5, 0), pady=(8, 0), sticky="ew"
        )

        data_ops = ttk.LabelFrame(left, text="Secondary Analytics (not BST-key operations)", padding=8)
        data_ops.grid(row=5, column=0, sticky="ew", pady=(10, 0))
        data_ops.columnconfigure((0, 1, 2), weight=1)
        ttk.Button(data_ops, text="Max Subject Marks", command=self.show_max_subject_marks).grid(
            row=0, column=0, padx=(0, 5), sticky="ew"
        )
        ttk.Button(data_ops, text="Min Subject Marks", command=self.show_min_subject_marks).grid(
            row=0, column=1, padx=5, sticky="ew"
        )
        ttk.Button(data_ops, text="Sort by City", command=self.sort_by_city).grid(
            row=0, column=2, padx=(5, 0), sticky="ew"
        )

        tree_header = ttk.Frame(right)
        tree_header.grid(row=0, column=0, sticky="ew")
        tree_header.columnconfigure(0, weight=1)

        self.key_label = ttk.Label(
            tree_header, text="BST Key: PRN | Left subtree has smaller PRNs, right subtree has larger PRNs"
        )
        self.key_label.grid(row=0, column=0, sticky="w")

        zoom_frame = ttk.Frame(tree_header)
        zoom_frame.grid(row=0, column=1, sticky="e")
        ttk.Button(zoom_frame, text="-", width=3, command=self.zoom_out).pack(side="left", padx=(0, 4))
        ttk.Button(zoom_frame, text="+", width=3, command=self.zoom_in).pack(side="left")
        ttk.Button(zoom_frame, text="Reset", command=self.reset_zoom).pack(side="left", padx=(8, 0))

        # ── Canvas + scrollbars (FIX: scrollbars were missing) ────────────────
        canvas_frame = ttk.Frame(right)
        canvas_frame.grid(row=1, column=0, sticky="nsew", pady=(6, 10))
        canvas_frame.columnconfigure(0, weight=1)
        canvas_frame.columnconfigure(2, minsize=190)
        canvas_frame.rowconfigure(0, weight=1)

        self.tree_canvas = tk.Canvas(
            canvas_frame, bg="#ffffff", highlightthickness=1, highlightbackground="#cbd5e1"
        )
        self.tree_canvas.grid(row=0, column=0, sticky="nsew")

        canvas_y_scroll = ttk.Scrollbar(canvas_frame, orient="vertical", command=self.tree_canvas.yview)
        canvas_y_scroll.grid(row=0, column=1, sticky="ns")
        canvas_x_scroll = ttk.Scrollbar(canvas_frame, orient="horizontal", command=self.tree_canvas.xview)
        canvas_x_scroll.grid(row=1, column=0, sticky="ew")

        sidebar = ttk.LabelFrame(canvas_frame, text="Figure Sidebar", padding=8)
        sidebar.grid(row=0, column=2, rowspan=2, sticky="ns", padx=(10, 0))
        sidebar.columnconfigure(0, weight=1)

        ttk.Label(sidebar, text="Current view", font=("Segoe UI", 9, "bold")).grid(
            row=0, column=0, sticky="w"
        )
        self.sidebar_view_label = ttk.Label(sidebar, text="Full BST", wraplength=170, justify="left")
        self.sidebar_view_label.grid(row=1, column=0, sticky="ew", pady=(2, 10))

        ttk.Label(sidebar, text="Legend", font=("Segoe UI", 9, "bold")).grid(row=2, column=0, sticky="w")
        ttk.Label(
            sidebar,
            text="Blue: BSc record\nTeal: other course\nOrange: search path\nPurple: miss/path",
            justify="left",
        ).grid(row=3, column=0, sticky="w", pady=(2, 10))

        ttk.Label(sidebar, text="Tree controls", font=("Segoe UI", 9, "bold")).grid(
            row=4, column=0, sticky="w"
        )
        ttk.Label(
            sidebar,
            text="Use + / - to zoom\nReset returns the default view\nScroll bars move the tree",
            justify="left",
        ).grid(row=5, column=0, sticky="w", pady=(2, 10))

        ttk.Button(sidebar, text="Fit Tree", command=self.reset_tree_view).grid(row=6, column=0, sticky="ew")

        self.tree_canvas.configure(
            yscrollcommand=canvas_y_scroll.set,
            xscrollcommand=canvas_x_scroll.set,
        )
        self.tree_canvas.bind("<Configure>", lambda _event: self.draw_tree())

        # Mouse-wheel scrolling on the canvas (cross-platform)
        self.tree_canvas.bind("<MouseWheel>", self._canvas_mousewheel)          # Windows / macOS
        self.tree_canvas.bind("<Button-4>", self._canvas_mousewheel)            # Linux scroll up
        self.tree_canvas.bind("<Button-5>", self._canvas_mousewheel)            # Linux scroll down
        self.tree_canvas.bind("<Shift-MouseWheel>", self._canvas_shift_mousewheel)
        # ─────────────────────────────────────────────────────────────────────

        ttk.Label(right, text="Dataset Records (Inorder: Sorted by PRN)").grid(row=2, column=0, sticky="w")
        table_frame = ttk.Frame(right)
        table_frame.grid(row=3, column=0, sticky="nsew", pady=(6, 0))
        table_frame.columnconfigure(0, weight=1)
        table_frame.rowconfigure(0, weight=1)

        table_style = ttk.Style(self.root)
        table_style.configure("Small.Treeview", font=("Segoe UI", 8), rowheight=20)
        table_style.configure("Small.Treeview.Heading", font=("Segoe UI", 8, "bold"))

        columns = ("prn", "name", "course", "dob", "city", "dsa", "os", "stats_ml", "avg")
        self.records_table = ttk.Treeview(
            table_frame, columns=columns, show="headings", height=12, style="Small.Treeview"
        )
        headings = {
            "prn": "PRN",
            "name": "Name",
            "course": "Course",
            "dob": "Date of Birth",
            "city": "City",
            "dsa": "DSA",
            "os": "Basics of OS",
            "stats_ml": "Statistics and ML",
            "avg": "Average",
        }
        widths = {
            "prn": 72,
            "name": 86,
            "course": 64,
            "dob": 104,
            "city": 96,
            "dsa": 60,
            "os": 92,
            "stats_ml": 118,
            "avg": 72,
        }
        for column in columns:
            self.records_table.heading(column, text=headings[column])
            self.records_table.column(
                column, width=widths[column], anchor="center", stretch=column in {"name", "city"}
            )

        y_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.records_table.yview)
        x_scroll = ttk.Scrollbar(table_frame, orient="horizontal", command=self.records_table.xview)
        self.records_table.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)
        self.records_table.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")

        ttk.Label(self.root, textvariable=self.status_var, padding=(10, 0, 10, 10)).grid(
            row=3, column=0, sticky="ew"
        )

    # ── Mouse-wheel handler ───────────────────────────────────────────────────
    def _canvas_mousewheel(self, event):
        if event.num == 4:
            self.tree_canvas.yview_scroll(-1, "units")
        elif event.num == 5:
            self.tree_canvas.yview_scroll(1, "units")
        else:
            delta = -1 if event.delta > 0 else 1
            self.tree_canvas.yview_scroll(delta, "units")

    def _canvas_shift_mousewheel(self, event):
        if event.num == 4:
            self.tree_canvas.xview_scroll(-1, "units")
        elif event.num == 5:
            self.tree_canvas.xview_scroll(1, "units")
        else:
            delta = -1 if event.delta > 0 else 1
            self.tree_canvas.xview_scroll(delta, "units")

    def zoom_in(self):
        self.tree_zoom = min(2.5, round(self.tree_zoom + 0.15, 2))
        self.status_var.set(f"Tree zoom set to {self.tree_zoom:.2f}x.")
        self.draw_tree()

    def zoom_out(self):
        self.tree_zoom = max(0.6, round(self.tree_zoom - 0.15, 2))
        self.status_var.set(f"Tree zoom set to {self.tree_zoom:.2f}x.")
        self.draw_tree()

    def reset_zoom(self):
        self.tree_zoom = 1.0
        self.status_var.set("Tree zoom reset to 1.00x.")
        self.draw_tree()

    # ── Custom title-bar window controls ─────────────────────────────────────
    def _drag_start(self, event):
        if self._is_maximized:
            return
        self._drag_start_x = event.x_root - self.root.winfo_x()
        self._drag_start_y = event.y_root - self.root.winfo_y()

    def _drag_motion(self, event):
        if self._is_maximized:
            return
        x = event.x_root - self._drag_start_x
        y = event.y_root - self._drag_start_y
        self.root.geometry(f"+{x}+{y}")

    def _minimize_window(self):
        # Temporarily restore OS decorations so iconify works, then hide again
        self.root.overrideredirect(False)
        self.root.iconify()
        self.root.bind("<Map>", self._on_restore_from_minimize)

    def _on_restore_from_minimize(self, _event):
        self.root.unbind("<Map>")
        self.root.overrideredirect(True)
        self.root.lift()

    def _toggle_maximize(self):
        if self._is_maximized:
            self._is_maximized = False
            self.root.geometry(self._restore_geometry)
            self._max_btn.config(text="□")
        else:
            self._restore_geometry = self.root.geometry()
            # Keep it as a large normal window instead of full screen
            sw = min(self.root.winfo_screenwidth() - 120, 1600)
            sh = min(self.root.winfo_screenheight() - 120, 1000)
            self.root.geometry(f"{max(1200, sw)}x{max(800, sh)}+60+40")
            self._is_maximized = True
            self._max_btn.config(text="❐")

    def _add_entry(self, parent, label, row, column, width):
        ttk.Label(parent, text=label).grid(row=row, column=column, sticky="w")
        entry = ttk.Entry(parent, width=width)
        entry.grid(row=row + 1, column=column, padx=(0, 8), sticky="ew")
        return entry

    def _load_default_students(self):
        for student in DEFAULT_STUDENTS:
            self.bst.root = self.bst.insert(self.bst.root, *student)
        self.display()
        self.status_var.set("Pre-loaded 100 records with PRN, course, DOB, city, and subject marks.")

    def _students_to_csv(self, students):
        lines = ["prn,name,course,dob,city,dsa,basics_of_os,statistics_and_ml"]
        lines.extend(
            f"{prn},{name},{course},{dob},{city},{dsa:g},{os:g},{stats_ml:g}"
            for prn, name, course, dob, city, dsa, os, stats_ml in students
        )
        return "\n".join(lines)

    def _student_from_form(self):
        prn = validate_id(self.prn_var.get())
        name = validate_required(self.name_entry.get())
        course = self.course_var.get()
        dob = validate_required(self.dob_entry.get())
        city = validate_required(self.city_entry.get())
        dsa = validate_marks(self.dsa_entry.get())
        os_mark = validate_marks(self.os_entry.get())
        stats_ml = validate_marks(self.stats_entry.get())

        if None in (prn, name, dob, city, dsa, os_mark, stats_ml) or course not in COURSES:
            return None
        return prn, name, course, dob, city, dsa, os_mark, stats_ml

    def fill_form_from_prn(self, _event=None):
        prn = validate_id(self.prn_var.get())
        if prn is None:
            return

        node = self.bst.search(self.bst.root, prn)
        if node is None:
            return

        self.name_entry.delete(0, tk.END)
        self.name_entry.insert(0, node.name)
        self.course_var.set(node.course)
        self.dob_entry.delete(0, tk.END)
        self.dob_entry.insert(0, node.dob)
        self.city_entry.delete(0, tk.END)
        self.city_entry.insert(0, node.city)
        self.dsa_entry.delete(0, tk.END)
        self.dsa_entry.insert(0, f"{node.dsa:g}")
        self.os_entry.delete(0, tk.END)
        self.os_entry.insert(0, f"{node.os:g}")
        self.stats_entry.delete(0, tk.END)
        self.stats_entry.insert(0, f"{node.stats_ml:g}")
        self.status_var.set(f"Loaded PRN {node.prn} into the form for editing.")

    def insert(self):
        student = self._student_from_form()
        if student is None:
            messagebox.showerror(
                "Error", "Enter valid PRN, name, course, DOB, city, and marks from 0 to 100."
            )
            return

        prn = student[0]
        path, found = self._traversal_path(prn)
        existed = self.bst.search(self.bst.root, prn) is not None
        self.bst.root = self.bst.insert(self.bst.root, *student)
        self.status_var.set(f"{'Updated' if existed else 'Inserted'} PRN {prn}.")
        self.display()
        path_text = self._format_path(path) if path else f"{prn}"
        action = "updated existing node" if found else "inserted where traversal stopped"
        self._show_side_result(
            f"BST Insert / Update\nKey used: PRN {prn}\nTraversal path: {path_text}\nResult: {action}."
        )

    def search(self):
        prn = validate_id(self.prn_var.get())
        if prn is None:
            messagebox.showerror("Error", "Enter a valid PRN.")
            return

        path, found = self._traversal_path(prn)
        node = self.bst.search(self.bst.root, prn)
        if node:
            self.tree_view_label = f"Found PRN {node.prn}"
            self.operation_highlight_prns = set(path)
            self.operation_highlight_color = "#f59e0b"
            self.draw_tree()
            self._show_side_result(
                f"BST Search\nKey used: PRN {prn}\nTraversal path: {self._format_path(path)}\nResult: found."
            )
            messagebox.showinfo(
                "Found",
                (
                    f"PRN: {node.prn}\nName: {node.name}\nCourse: {node.course}\n"
                    f"DOB: {node.dob}\nCity: {node.city}\nDSA: {node.dsa:g}\n"
                    f"Basics of OS: {node.os:g}\nStatistics and ML: {node.stats_ml:g}\n"
                    f"Average: {node.average:.2f}"
                ),
            )
        else:
            self.tree_view_label = f"Search Miss for PRN {prn}"
            self.operation_highlight_prns = set(path)
            self.operation_highlight_color = "#f59e0b"
            self.draw_tree()
            self._show_side_result(
                f"BST Search\nKey used: PRN {prn}\nTraversal path: {self._format_path(path)}\nResult: not found."
            )
            messagebox.showwarning("Not Found", "No record found for that PRN.")

    def delete(self):
        prn = validate_id(self.prn_var.get())
        if prn is None:
            messagebox.showerror("Error", "Enter a valid PRN.")
            return

        path, found = self._traversal_path(prn)
        if self.bst.search(self.bst.root, prn) is None:
            self.operation_highlight_prns = set(path)
            self.operation_highlight_color = "#f59e0b"
            self.tree_view_label = f"Delete Miss for PRN {prn}"
            self.draw_tree()
            self._show_side_result(
                f"BST Delete\nKey used: PRN {prn}\nTraversal path: {self._format_path(path)}\nResult: not found."
            )
            messagebox.showwarning("Not Found", "No record found for that PRN.")
            return

        self.bst.root = self.bst.delete(self.bst.root, prn)
        self.status_var.set(f"Deleted PRN {prn}.")
        self.display()
        self._show_side_result(
            f"BST Delete\nKey used: PRN {prn}\nTraversal path: {self._format_path(path)}\n"
            f"Result: deleted node and relinked subtree if needed."
        )

    def clear(self):
        self.bst.root = None
        self._set_table_rows([])
        self._refresh_prn_dropdown([])
        self.draw_tree()
        self.status_var.set("All records cleared.")

    def load_dataset(self):
        file_path = filedialog.askopenfilename(
            title="Choose student dataset",
            filetypes=[
                ("Dataset files", "*.csv *.txt *.json"),
                ("CSV files", "*.csv"),
                ("Text files", "*.txt"),
                ("JSON files", "*.json"),
                ("All files", "*.*"),
            ],
        )
        if not file_path:
            return

        try:
            students, invalid = load_students_from_file(file_path)
        except OSError as exc:
            messagebox.showerror("Load Failed", str(exc))
            return

        self._load_students(students, invalid, file_path)

    def load_pasted_dataset(self):
        students, invalid = parse_students(self.dataset_input.get("1.0", tk.END))
        self._load_students(students, invalid, "editable dataset")

    def _load_students(self, students, invalid, source):
        if not students and invalid:
            messagebox.showerror(
                "No Valid Records",
                "Dataset must contain rows like: PRN, Name, Course, DOB, City, DSA, Basics of OS, Statistics and ML",
            )
            return

        inserted = 0
        updated = 0
        for student in students:
            prn = student[0]
            if self.bst.search(self.bst.root, prn):
                updated += 1
            else:
                inserted += 1
            self.bst.root = self.bst.insert(self.bst.root, *student)

        self.display()
        self.status_var.set(
            f"Loaded {len(students)} record(s) from {source}. "
            f"Inserted {inserted}, updated {updated}, skipped {len(invalid)}."
        )
        if invalid:
            messagebox.showwarning("Skipped Rows", "Skipped invalid rows:\n" + "\n".join(invalid[:15]))

    def display(self):
        result = []
        self.bst.inorder(self.bst.root, result)
        self.tree_view_label = "Full BST"
        self.operation_highlight_prns = set()
        self.operation_highlight_color = "#f59e0b"
        self._set_table_rows(result)
        self._tree_origin_pending = True
        self.draw_tree()

    def reset_tree_view(self):
        self.display()
        self._tree_origin_pending = True
        self.tree_canvas.xview_moveto(0)
        self.tree_canvas.yview_moveto(0)
        self.status_var.set("Showing the full BST and all records sorted by PRN.")

    def show_min(self):
        node = find_min(self.bst.root)
        if node:
            path = self._edge_path("left")
            self.tree_view_label = f"Minimum PRN: {node.prn}"
            self.operation_highlight_prns = set(path)
            self.operation_highlight_color = "#22c55e"
            self.draw_tree()
            self._show_side_result(
                f"BST Min\nRule: keep following left child from root.\n"
                f"Traversal path: {self._format_path(path)}\nMinimum PRN: {node.prn}"
            )
            messagebox.showinfo("Min PRN", f"PRN: {node.prn}\nName: {node.name}\nCourse: {node.course}")
        else:
            messagebox.showwarning("Empty Tree", "No records are loaded.")

    def show_max(self):
        node = find_max(self.bst.root)
        if node:
            path = self._edge_path("right")
            self.tree_view_label = f"Maximum PRN: {node.prn}"
            self.operation_highlight_prns = set(path)
            self.operation_highlight_color = "#ef4444"
            self.draw_tree()
            self._show_side_result(
                f"BST Max\nRule: keep following right child from root.\n"
                f"Traversal path: {self._format_path(path)}\nMaximum PRN: {node.prn}"
            )
            messagebox.showinfo("Max PRN", f"PRN: {node.prn}\nName: {node.name}\nCourse: {node.course}")
        else:
            messagebox.showwarning("Empty Tree", "No records are loaded.")

    def show_height(self):
        height = self.bst.height(self.bst.root)
        count = self._count_nodes(self.bst.root)
        balance_status = self._balance_status()
        self.tree_view_label = f"Tree Height: {height}"
        self.operation_highlight_prns = {self.bst.root.prn} if self.bst.root else set()
        self.operation_highlight_color = "#8b5cf6"
        self.draw_tree()
        self._show_side_result(
            f"BST Height / Balance\nNodes: {count}\nHeight: {height}\nBalance status: {balance_status}"
        )
        messagebox.showinfo("Tree Height", f"BST height is {height}.\nBalance status: {balance_status}")

    def show_node_count(self):
        count = self._count_nodes(self.bst.root)
        self.tree_view_label = f"Node Count: {count}"
        self.operation_highlight_prns = set()
        self.operation_highlight_color = "#f59e0b"
        self.draw_tree()
        self._show_side_result(f"BST Node Count\nTotal nodes currently stored by PRN key: {count}")
        messagebox.showinfo("Node Count", f"BST contains {count} node(s).")

    def show_max_subject_marks(self):
        rows = self._all_rows()
        if not rows:
            self._show_side_result("No records are available.")
            return

        subject_indexes = [
            ("DSA", 5),
            ("Basics of Operating System", 6),
            ("Statistics and Machine Learning", 7),
        ]
        result_lines = ["Maximum marks in each subject:"]
        highlighted_prns = set()
        for subject, index in subject_indexes:
            best = max(rows, key=lambda row, idx=index: row[idx])
            highlighted_prns.add(best[0])
            result_lines.append(f"{subject}: {best[index]:g} by {best[1]} (PRN {best[0]})")

        self.operation_highlight_prns = highlighted_prns
        self.operation_highlight_color = "#ef4444"
        self.tree_view_label = "Maximum Subject Marks"
        self._set_table_rows([row for row in rows if row[0] in highlighted_prns])
        self.draw_tree()
        self._show_side_result("\n".join(result_lines))
        self.status_var.set("Showing students with maximum marks in each subject.")

    def show_min_subject_marks(self):
        rows = self._all_rows()
        if not rows:
            self._show_side_result("No records are available.")
            return

        subject_indexes = [
            ("DSA", 5),
            ("Basics of Operating System", 6),
            ("Statistics and Machine Learning", 7),
        ]
        result_lines = ["Minimum marks in each subject:"]
        highlighted_prns = set()
        for subject, index in subject_indexes:
            lowest = min(rows, key=lambda row, idx=index: row[idx])
            highlighted_prns.add(lowest[0])
            result_lines.append(f"{subject}: {lowest[index]:g} by {lowest[1]} (PRN {lowest[0]})")

        self.operation_highlight_prns = highlighted_prns
        self.operation_highlight_color = "#22c55e"
        self.tree_view_label = "Minimum Subject Marks"
        self._set_table_rows([row for row in rows if row[0] in highlighted_prns])
        self.draw_tree()
        self._show_side_result("\n".join(result_lines))
        self.status_var.set("Showing students with minimum marks in each subject.")

    def sort_by_city(self):
        rows = self._all_rows()
        if not rows:
            self._show_side_result("No records are available.")
            return

        sorted_rows = sorted(rows, key=lambda row: (row[4].lower(), row[0]))
        self.tree_view_label = "Records Sorted by City"
        self.operation_highlight_prns = set(row[0] for row in sorted_rows)
        self.operation_highlight_color = "#8b5cf6"
        self._set_table_rows(sorted_rows)
        self.draw_tree()
        city_count = len(set(row[4] for row in sorted_rows))
        self._show_side_result(f"Sorted {len(sorted_rows)} records by city.\nCities found: {city_count}")
        self.status_var.set("Table sorted by city. BST diagram still shows PRN-based structure.")

    def range_search_ui(self):
        low = validate_id(self.range_low_entry.get())
        high = validate_id(self.range_high_entry.get())
        if low is None or high is None:
            messagebox.showerror("Error", "Enter valid low and high PRN values.")
            return
        if low > high:
            low, high = high, low

        result = []
        range_search(self.bst.root, low, high, result)
        visited = []
        self._range_visit_path(self.bst.root, low, high, visited)
        self.tree_view_label = f"Range PRNs {low} to {high}"
        self.operation_highlight_prns = set(visited)
        self.operation_highlight_color = "#f59e0b"
        self._set_table_rows(result)
        self.draw_tree()
        if not result:
            self.status_var.set(f"No records found between PRNs {low} and {high}.")
            self._show_side_result(
                f"BST Range Search\nRange: {low} to {high}\n"
                f"Visited PRNs: {self._format_path(visited)}\nResult: no matching records."
            )
            return
        result_prns = " -> ".join(str(row[0]) for row in result)
        self._show_side_result(
            f"BST Range Search\nRange: {low} to {high}\n"
            f"Visited PRNs: {self._format_path(visited)}\nMatching PRNs: {result_prns}"
        )
        self.status_var.set(f"Showing {len(result)} record(s) between PRNs {low} and {high}.")

    def _all_rows(self):
        rows = []
        self.bst.inorder(self.bst.root, rows)
        return rows

    def _show_side_result(self, text):
        self.result_text.configure(state="normal")
        self.result_text.delete("1.0", tk.END)
        self.result_text.insert(tk.END, text)
        self.result_text.configure(state="disabled")

    def _traversal_path(self, prn):
        path = []
        current = self.bst.root
        while current is not None:
            path.append(current.prn)
            if prn == current.prn:
                return path, True
            current = current.left if prn < current.prn else current.right
        return path, False

    def _edge_path(self, direction):
        path = []
        current = self.bst.root
        while current is not None:
            path.append(current.prn)
            current = current.left if direction == "left" else current.right
        return path

    def _range_visit_path(self, node, low, high, visited):
        stack = [node] if node is not None else []
        while stack:
            current = stack.pop()
            if current is None:
                continue
            visited.append(current.prn)
            if current.prn < low:
                stack.append(current.right)
            elif current.prn > high:
                stack.append(current.left)
            else:
                stack.append(current.right)
                stack.append(current.left)

    def _format_path(self, path):
        if not path:
            return "(empty tree)"
        return " -> ".join(str(prn) for prn in path)

    def _balance_status(self):
        count = self._count_nodes(self.bst.root)
        height = self.bst.height(self.bst.root)
        if count == 0:
            return "empty"
        ideal_height = 1
        capacity = 1
        while capacity < count:
            ideal_height += 1
            capacity = capacity * 2 + 1
        if height <= ideal_height + 1:
            return f"balanced enough for this dataset (ideal height about {ideal_height})"
        return f"height-heavy / less balanced (ideal height about {ideal_height})"

    def _set_table_rows(self, rows):
        for item in self.records_table.get_children():
            self.records_table.delete(item)

        prns = []
        for prn, name, course, dob, city, dsa, os_mark, stats_ml, average in rows:
            prns.append(prn)
            self.records_table.insert(
                "",
                tk.END,
                values=(
                    prn, name, course, dob, city,
                    f"{dsa:g}", f"{os_mark:g}", f"{stats_ml:g}", f"{average:.2f}",
                ),
            )
        self.visible_prns = set(prns)
        self._refresh_prn_dropdown(prns)

    def _refresh_prn_dropdown(self, prns):
        current = self.prn_var.get()
        all_rows = []
        self.bst.inorder(self.bst.root, all_rows)
        all_prns = [row[0] for row in all_rows] if all_rows else prns
        values = [str(prn) for prn in sorted(all_prns)]
        self.prn_entry.configure(values=values)
        if current in values:
            self.prn_var.set(current)

    def path_ui(self):
        prn = validate_id(self.prn_var.get())
        if prn is None:
            messagebox.showerror("Error", "Enter a valid PRN.")
            return

        path = []
        if path_to_node(self.bst.root, prn, path):
            self.tree_view_label = f"Search Path to PRN {prn}"
            self.operation_highlight_prns = set(path)
            self.operation_highlight_color = "#8b5cf6"
            self.draw_tree()
            self._show_side_result(
                f"BST Search Path\nKey used: PRN {prn}\nTraversal path: {self._format_path(path)}"
            )
            messagebox.showinfo("BST Search Path", " -> ".join(map(str, path)))
        else:
            path, _found = self._traversal_path(prn)
            self.operation_highlight_prns = set(path)
            self.operation_highlight_color = "#8b5cf6"
            self.tree_view_label = f"Search Path Miss for PRN {prn}"
            self.draw_tree()
            self._show_side_result(
                f"BST Search Path\nKey used: PRN {prn}\nTraversal path: {self._format_path(path)}\n"
                f"Result: not found."
            )
            messagebox.showwarning("Not Found", "No record found for that PRN.")

    def draw_tree(self):
        if not hasattr(self, "tree_canvas"):
            return

        self.tree_canvas.delete("all")
        visible_width = max(self.tree_canvas.winfo_width(), 560)
        visible_height = max(self.tree_canvas.winfo_height(), 250)

        if self.bst.root is None:
            self.tree_canvas.create_text(
                visible_width / 2,
                visible_height / 2,
                text="BST is empty",
                fill="#64748b",
                font=("Segoe UI", 14, "bold"),
            )
            self.tree_canvas.configure(scrollregion=(0, 0, visible_width, visible_height))
            return

        total_nodes = self._count_nodes(self.bst.root)
        tree_height = self.bst.height(self.bst.root)
        margin_x = 44
        margin_top = 76
        margin_bottom = 44
        node_radius = 14 if total_nodes <= 25 else 11 if total_nodes <= 60 else 8
        zoom = self.tree_zoom
        layout_node_radius = node_radius
        level_height = max(118, layout_node_radius * 6 + 42)
        positions, node_widths, layout_width = self._layout_tree(self.bst.root, layout_node_radius)
        self._resolve_level_collisions(self.bst.root, positions, node_widths, layout_node_radius)

        min_x = min(x - node_widths[prn] / 2 for prn, (x, _y) in positions.items())
        max_x = max(x + node_widths[prn] / 2 for prn, (x, _y) in positions.items())
        min_y = min(y for _prn, (_x, y) in positions.items())
        max_y = max(y for _prn, (_x, y) in positions.items())
        content_width = max_x - min_x + margin_x * 2
        label_band = layout_node_radius * 3 + 48
        content_height = (max_y - min_y) + margin_top + margin_bottom + label_band
        shift_x = margin_x - min_x
        fit_scale_x = min(1.0, (visible_width - 32) / max(content_width, 1))
        display_scale_x = fit_scale_x * zoom
        display_scale_y = zoom
        for prn, (x, depth) in positions.items():
            positions[prn] = (
                (x + shift_x) * display_scale_x,
                (margin_top + depth * level_height) * display_scale_y,
            )

        canvas_width = max(
            visible_width,
            int(content_width * display_scale_x),
        )
        canvas_height = max(
            visible_height,
            int(content_height * display_scale_y),
        )
        self.tree_canvas.configure(scrollregion=(0, 0, canvas_width, canvas_height))

        if self._tree_origin_pending:
            self.tree_canvas.xview_moveto(0)
            self.tree_canvas.yview_moveto(0)
            self._tree_origin_pending = False

        status_font_size = 9 if total_nodes <= 40 else 8
        self.tree_canvas.create_text(
            12, 14,
            anchor="w",
            text=f"BST view: {self.tree_view_label} | zoom {zoom:.2f}x",
            fill="#334155",
            font=("Segoe UI", status_font_size + 1, "bold"),
        )
        self.tree_canvas.create_text(
            12, 32,
            anchor="w",
            text=f"PRN key traversal | {self._balance_status()} | green=min, red=max, purple/orange=path",
            fill="#64748b",
            font=("Segoe UI", status_font_size),
        )
        self.tree_canvas.create_text(
            canvas_width - 12, 14,
            anchor="e",
            text=f"{total_nodes} nodes displayed",
            fill="#64748b",
            font=("Segoe UI", status_font_size),
        )
        if hasattr(self, "sidebar_view_label"):
            self.sidebar_view_label.config(
                text=(
                    f"{self.tree_view_label}\n"
                    f"Zoom: {zoom:.2f}x\n"
                    f"Nodes: {total_nodes}"
                )
            )

        self._draw_edges(self.bst.root, positions)
        scaled_radius = max(6, int(layout_node_radius * min(display_scale_x, display_scale_y)))
        self._draw_nodes(self.bst.root, positions, scaled_radius, total_nodes)
        self._draw_node_labels(self.bst.root, positions, scaled_radius, total_nodes, canvas_height, zoom)

    def _layout_tree(self, root, node_radius):
        positions = {}
        node_widths = {}
        label_font = tkfont.Font(family="Segoe UI", size=8, weight="bold")
        subtree_padding = max(112, node_radius * 7)

        def label_width(node):
            return max(node_radius * 2 + 22, label_font.measure(str(node.prn)) + 18)

        if root is None:
            return positions, node_widths, 0

        subtree_widths = {}
        postorder = []
        stack = [(root, 0, 0)]
        while stack:
            node, depth, state = stack.pop()
            if node is None:
                continue
            if state == 0:
                stack.append((node, depth, 1))
                stack.append((node.right, depth + 1, 0))
                stack.append((node.left, depth + 1, 0))
            else:
                postorder.append((node, depth))

        for node, _depth in postorder:
            own_width = label_width(node)
            node_widths[node.prn] = own_width
            left_width = subtree_widths.get(node.left.prn, 0) if node.left else 0
            right_width = subtree_widths.get(node.right.prn, 0) if node.right else 0
            left_gap = subtree_padding if node.left else 0
            right_gap = subtree_padding if node.right else 0
            subtree_widths[node.prn] = max(
                left_width + left_gap + own_width + right_gap + right_width,
                own_width,
            )

        layout_width = subtree_widths[root.prn]
        stack = [(root, 0, 0)]
        while stack:
            node, depth, origin_x = stack.pop()
            if node is None:
                continue

            own_width = node_widths[node.prn]
            left_width = subtree_widths.get(node.left.prn, 0) if node.left else 0
            left_gap = subtree_padding if node.left else 0
            right_gap = subtree_padding if node.right else 0
            center_x = origin_x + left_width + left_gap + own_width / 2
            positions[node.prn] = (center_x, depth)

            right_origin = center_x + own_width / 2 + right_gap
            stack.append((node.right, depth + 1, right_origin))
            stack.append((node.left, depth + 1, origin_x))

        return positions, node_widths, layout_width

    def _resolve_level_collisions(self, root, positions, node_widths, node_radius):
        rows = {}

        stack = [(root, 0)] if root is not None else []
        while stack:
            node, depth = stack.pop()
            if node is None:
                continue
            rows.setdefault(depth, []).append(node)
            stack.append((node.right, depth + 1))
            stack.append((node.left, depth + 1))

        def shift_subtree(node, delta):
            if node is None or delta <= 0:
                return
            stack = [node]
            while stack:
                current = stack.pop()
                x, depth = positions[current.prn]
                positions[current.prn] = (x + delta, depth)
                if current.right is not None:
                    stack.append(current.right)
                if current.left is not None:
                    stack.append(current.left)

        padding = max(76, node_radius * 5)
        for depth in sorted(rows):
            right_edge = None
            for node in sorted(rows[depth], key=lambda item: positions[item.prn][0]):
                x, _depth = positions[node.prn]
                half_width = node_widths[node.prn] / 2
                left_edge = x - half_width
                if right_edge is not None and left_edge < right_edge + padding:
                    delta = right_edge + padding - left_edge
                    shift_subtree(node, delta)
                    x += delta
                    left_edge += delta
                right_edge = x + half_width

    def _draw_edges(self, node, positions):
        stack = [node] if node is not None else []
        while stack:
            current = stack.pop()
            if current is None:
                continue

            x, y = positions[current.prn]
            for child in (current.left, current.right):
                if child is None:
                    continue
                child_x, child_y = positions[child.prn]
                line_fill = (
                    self.operation_highlight_color
                    if current.prn in self.operation_highlight_prns
                    and child.prn in self.operation_highlight_prns
                    else "#94a3b8"
                )
                line_width = 2.5 if line_fill == self.operation_highlight_color else 1
                self.tree_canvas.create_line(x, y, child_x, child_y, fill=line_fill, width=line_width)
                stack.append(child)

    def _draw_nodes(self, node, positions, node_radius, total_nodes):
        stack = []
        current = node

        while stack or current is not None:
            while current is not None:
                stack.append(current)
                current = current.left

            current = stack.pop()
            x, y = positions[current.prn]
            radius = node_radius
            is_visible_record = not self.visible_prns or current.prn in self.visible_prns
            is_operation_match = current.prn in self.operation_highlight_prns
            fill = "#2563eb" if current.course == "BSc" else "#0f766e"
            outline = "#1d4ed8" if current.course == "BSc" else "#115e59"
            text_fill = "#ffffff"
            subtext_fill = "#ecfeff"
            outline_width = 2
            if not is_visible_record:
                fill = "#cbd5e1"
                outline = "#94a3b8"
                text_fill = "#334155"
                subtext_fill = "#475569"
            if is_operation_match:
                fill = self.operation_highlight_color
                outline = "#111827"
                text_fill = "#111827" if self.operation_highlight_color != "#8b5cf6" else "#ffffff"
                subtext_fill = text_fill
                outline_width = 3
                radius = max(radius + 5, 12)
            self.tree_canvas.create_oval(
                x - radius, y - radius, x + radius, y + radius,
                fill=fill, outline=outline, width=outline_width,
            )
            should_label = total_nodes <= 8
            if should_label:
                font_size = 6 if total_nodes > 35 else 7
                self.tree_canvas.create_text(
                    x, y, text=str(current.prn), fill=text_fill, font=("Segoe UI", font_size, "bold")
                )
            current = current.right

    def _draw_node_labels(self, node, positions, node_radius, total_nodes, canvas_height, zoom):
        rows = []
        self.bst.inorder(self.bst.root, rows)
        names_by_prn = {row[0]: row[1] for row in rows}
        label_font = tkfont.Font(family="Segoe UI", size=7, weight="bold")
        show_all_labels = zoom >= 1.15 or total_nodes <= 25
        if not show_all_labels and not self.operation_highlight_prns:
            return

        stack = [node] if node is not None else []
        while stack:
            current = stack.pop()
            if current is None:
                continue

            x, y = positions[current.prn]
            name = names_by_prn.get(current.prn, "").strip()
            short_name = name[:8].rstrip()
            is_operation_match = current.prn in self.operation_highlight_prns

            if not show_all_labels and not is_operation_match:
                stack.append(current.left)
                stack.append(current.right)
                continue

            label_y = y + node_radius + max(14, int(10 * zoom))
            label_lines = [str(current.prn)]
            if short_name:
                label_lines.append(short_name)
            label_text = "\n".join(label_lines)
            font_size = 6 if total_nodes > 40 else 7
            line_height = 10 if total_nodes > 40 else 11
            label_font.config(size=font_size)
            label_width = max(34, min(84, max(label_font.measure(line) for line in label_lines) + 12))
            label_height = line_height * len(label_lines) + 4
            if label_y + label_height / 2 > canvas_height - 10:
                label_y = y - node_radius - max(14, int(10 * zoom)) - label_height / 2

            fill = "#ffffff"
            outline = self.operation_highlight_color if is_operation_match else "#cbd5e1"
            text_fill = "#111827" if is_operation_match else "#334155"

            self.tree_canvas.create_rectangle(
                x - label_width / 2, label_y - label_height / 2,
                x + label_width / 2, label_y + label_height / 2,
                fill=fill, outline=outline,
            )
            self.tree_canvas.create_text(
                x, label_y, text=label_text, fill=text_fill, font=("Segoe UI", font_size, "bold"), justify="center"
            )

            stack.append(current.left)
            stack.append(current.right)

    def _count_nodes(self, node):
        if node is None:
            return 0

        count = 0
        stack = [node]
        while stack:
            current = stack.pop()
            count += 1
            if current.left is not None:
                stack.append(current.left)
            if current.right is not None:
                stack.append(current.right)
        return count
