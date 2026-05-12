"""
Data Tags Creator Tool — Python/Tkinter version
Generates .cntag filenames from form fields and bundles them into a ZIP archive.

Author: Christo Todorov
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import zipfile


# ── Fugro Brand Colours ────────────────────────────────────────────────────────
C_FUGRO_NAVY   = "#1C355E"   # Primary deep navy
C_FUGRO_NAVY_D = "#142848"   # Darker navy (hover/accent)
C_FUGRO_ORANGE = "#FF6900"   # Fugro signature orange
C_FUGRO_ORANGE_D = "#D95700" # Darker orange (hover)
C_FUGRO_BLUE   = "#00A0DC"   # Fugro light/sky blue
C_FUGRO_BLUE_D = "#0082B5"   # Darker sky blue
C_FUGRO_BLUE_LT= "#E0F4FC"   # Very light blue (input bg, tag bg)
C_FUGRO_NAVY_LT= "#EEF2F8"   # Light navy tint (right panel bg)

C_BG           = "#F2F5FA"   # App background
C_WHITE        = "#FFFFFF"
C_CARD_BORDER  = "#C8D4E8"
C_TEXT         = "#1A1A1A"
C_MUTED        = "#8A9AB5"
C_LABEL        = "#2A3A54"
C_DIVIDER      = "#D0DAEA"

C_HINT_BG      = "#FFF4E6"
C_HINT_BORDER  = "#FF6900"

C_INPUT_BG     = "#E0F4FC"   # Sky-blue tinted inputs
C_TAG_BG       = "#EEF7FD"
C_TAG_ACCENT   = "#FF6900"   # Orange left-bar on tags
C_FOOTER_FG    = "#A0BCDA"


FIELD_KEYS = [
    "client_name", "entity", "project_name", "project_code",
    "program_code", "project_startyear", "project_endyear",
    "business_line", "service_line",
]

FIELD_LABELS = {
    "client_name":       "Client Name",
    "entity":            "Entity",
    "project_name":      "Project Name",
    "project_code":      "Project Code",
    "program_code":      "Program Code",
    "project_startyear": "Project Start Year",
    "project_endyear":   "Project End Year",
    "business_line":     "Business Line",
    "service_line":      "Service Line",
}

FIELD_PLACEHOLDERS = {
    "client_name":       "e.g. SHELL",
    "project_name":      "e.g. SHELL_123",
    "project_code":      "e.g. F123456",
    "program_code":      "e.g. 112233",
    "project_startyear": "e.g. 2024",
    "project_endyear":   "e.g. 2026",
}

ENTITY_OPTIONS = [
    "Netherlands", "Germany", "Norway", "South Africa", "Italy",
    "UK- Wallingford", "UK- Aberdeen", "UK- Portchester",
    "Belgium", "France", "Hungary",
]
BUSINESS_LINE_OPTIONS = ["LAND", "MAI", "MSC"]
SERVICE_LINE_OPTIONS = [
    "Marine Geophysical", "Marine Geotechnical", "Marine Geoconsulting",
    "Metocean", "Positioning Services & Construction Support",
    "Marine Inspection & Monitoring", "Satellite Positioning",
    "USV Services (EUAF Only)", "Land Site Screening & Consulting",
    "Onshore Site Investigation", "Nearshore Site Investigation",
    "Land Inspection & Monitoring",
]

DROPDOWNS = {
    "entity":        ENTITY_OPTIONS,
    "business_line": BUSINESS_LINE_OPTIONS,
    "service_line":  SERVICE_LINE_OPTIONS,
}

# Icon per field group (just decorative label text)
FIELD_ICONS = {
    "client_name":       "🏢",
    "entity":            "🌍",
    "project_name":      "📋",
    "project_code":      "🔖",
    "program_code":      "🗂️",
    "project_startyear": "📅",
    "project_endyear":   "📅",
    "business_line":     "💼",
    "service_line":      "⚙️",
}


class PlaceholderEntry(tk.Entry):
    def __init__(self, master, placeholder="", *args, **kwargs):
        self._ph = placeholder
        self._ph_active = False
        super().__init__(master, *args, **kwargs)
        self._show_placeholder()
        self.bind("<FocusIn>",  self._on_focus_in)
        self.bind("<FocusOut>", self._on_focus_out)

    def _show_placeholder(self):
        if not self.get():
            self._ph_active = True
            self.insert(0, self._ph)
            self.config(foreground=C_MUTED)

    def _on_focus_in(self, _event):
        if self._ph_active:
            self.delete(0, tk.END)
            self.config(foreground=C_TEXT)
            self._ph_active = False

    def _on_focus_out(self, _event):
        if not self.get():
            self._show_placeholder()

    def real_value(self):
        return "" if self._ph_active else self.get().strip()


class DataTagsApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Fugro — Data Tags Creator Tool")
        self.resizable(True, True)
        self.configure(bg=C_BG)
        self.minsize(860, 600)

        self._vars: dict = {}
        self._setup_styles()
        self._build_ui()
        self._update_preview()
        self._center_window(960, 700)

    def _center_window(self, w, h):
        self.update_idletasks()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

    def _setup_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")

        # Combobox — sky blue
        style.configure("Fugro.TCombobox",
            fieldbackground=C_INPUT_BG, background=C_INPUT_BG,
            foreground=C_TEXT, arrowcolor=C_FUGRO_NAVY,
            bordercolor=C_FUGRO_BLUE, lightcolor=C_FUGRO_BLUE_LT,
            darkcolor=C_FUGRO_BLUE, selectbackground=C_INPUT_BG,
            selectforeground=C_TEXT, padding=(6, 5),
        )
        style.map("Fugro.TCombobox",
            fieldbackground=[("readonly", C_INPUT_BG)],
            selectbackground=[("readonly", C_INPUT_BG)],
            selectforeground=[("readonly", C_TEXT)],
            bordercolor=[("focus", C_FUGRO_ORANGE)],
        )

        # Scrollbar
        style.configure("Fugro.Vertical.TScrollbar",
            background=C_FUGRO_NAVY_LT, troughcolor=C_BG,
            arrowcolor=C_FUGRO_NAVY, bordercolor=C_CARD_BORDER,
        )

    # ── Layout ─────────────────────────────────────────────────────────────────

    def _build_ui(self):
        self._build_header()
        self._build_main()
        self._build_footer()

    def _build_header(self):
        hdr = tk.Frame(self, bg=C_FUGRO_NAVY)
        hdr.pack(fill=tk.X)

        # Top content row
        top = tk.Frame(hdr, bg=C_FUGRO_NAVY)
        top.pack(fill=tk.X, padx=28, pady=(18, 6))

        # Logo area (text-based)
        logo_frame = tk.Frame(top, bg=C_FUGRO_NAVY)
        logo_frame.pack(side=tk.LEFT)

        tk.Label(logo_frame, text="FUGRO", bg=C_FUGRO_NAVY, fg=C_FUGRO_ORANGE,
                 font=("Helvetica Neue", 22, "bold"), pady=0).pack(anchor="w")
        tk.Label(logo_frame, text="DATA TAGS CREATOR TOOL",
                 bg=C_FUGRO_NAVY, fg=C_WHITE,
                 font=("Helvetica Neue", 14, "bold"), pady=0).pack(anchor="w")
        tk.Label(logo_frame,
                 text="Fill in the fields below, then download your .cntag files as a ZIP",
                 bg=C_FUGRO_NAVY, fg=C_FOOTER_FG,
                 font=("Helvetica Neue", 10)).pack(anchor="w", pady=(4, 0))

        # Right — author badge
        badge = tk.Frame(top, bg=C_FUGRO_NAVY_D, padx=14, pady=8)
        badge.pack(side=tk.RIGHT, anchor="ne")
        tk.Label(badge, text="Author", bg=C_FUGRO_NAVY_D, fg=C_FUGRO_BLUE,
                 font=("Helvetica Neue", 8, "bold")).pack(anchor="e")
        tk.Label(badge, text="Christo Todorov", bg=C_FUGRO_NAVY_D, fg=C_WHITE,
                 font=("Helvetica Neue", 10, "bold")).pack(anchor="e")

        # Orange accent stripe
        tk.Frame(hdr, bg=C_FUGRO_ORANGE, height=4).pack(fill=tk.X)

    def _build_main(self):
        outer = tk.Frame(self, bg=C_BG)
        outer.pack(fill=tk.BOTH, expand=True, padx=18, pady=16)

        card = tk.Frame(outer, bg=C_WHITE,
                        highlightbackground=C_CARD_BORDER, highlightthickness=1)
        card.pack(fill=tk.BOTH, expand=True)
        card.columnconfigure(0, weight=55, minsize=360)
        card.columnconfigure(1, weight=45, minsize=300)
        card.rowconfigure(0, weight=1)

        # Left panel
        left = tk.Frame(card, bg=C_WHITE, padx=26, pady=22)
        left.grid(row=0, column=0, sticky="nsew")

        # Vertical divider
        tk.Frame(card, bg=C_DIVIDER, width=1).grid(row=0, column=0, sticky="nse")

        # Right panel
        right = tk.Frame(card, bg=C_FUGRO_NAVY_LT, padx=22, pady=22)
        right.grid(row=0, column=1, sticky="nsew")

        self._build_left(left)
        self._build_right(right)

    def _build_left(self, parent):
        self._section_header(parent, "⬛  Input Fields", C_WHITE, C_FUGRO_NAVY)

        for key in FIELD_KEYS:
            row = tk.Frame(parent, bg=C_WHITE)
            row.pack(fill=tk.X, pady=3)
            row.columnconfigure(1, weight=1)

            # Icon + Label
            lbl_frame = tk.Frame(row, bg=C_WHITE)
            lbl_frame.grid(row=0, column=0, sticky="w", padx=(0, 10))

            tk.Label(lbl_frame, text=FIELD_ICONS.get(key, ""), bg=C_WHITE,
                     font=("Helvetica Neue", 11), fg=C_FUGRO_ORANGE).pack(side=tk.LEFT)
            tk.Label(lbl_frame, text=f"  {FIELD_LABELS[key]}",
                     bg=C_WHITE, fg=C_LABEL,
                     font=("Helvetica Neue", 11),
                     width=18, anchor="w").pack(side=tk.LEFT)

            if key in DROPDOWNS:
                var = tk.StringVar(value="")
                self._vars[key] = var
                cb = ttk.Combobox(row, textvariable=var,
                                   values=[""] + DROPDOWNS[key],
                                   state="readonly",
                                   font=("Helvetica Neue", 11),
                                   style="Fugro.TCombobox")
                cb.grid(row=0, column=1, sticky="ew")
                var.trace_add("write", lambda *_: self._update_preview())
            else:
                ph = FIELD_PLACEHOLDERS.get(key, "")
                entry = PlaceholderEntry(
                    row, placeholder=ph,
                    bg=C_INPUT_BG, relief=tk.FLAT,
                    font=("Helvetica Neue", 11),
                    bd=0, highlightthickness=1,
                    highlightbackground=C_FUGRO_BLUE,
                    highlightcolor=C_FUGRO_ORANGE,
                    insertbackground=C_FUGRO_NAVY,
                )
                entry.grid(row=0, column=1, sticky="ew", ipady=5)
                entry.bind("<KeyRelease>", lambda *_: self._update_preview())
                self._vars[key] = entry

        # Divider
        div = tk.Frame(parent, bg=C_FUGRO_ORANGE, height=2)
        div.pack(fill=tk.X, pady=(16, 12))

        # Download button
        self._dl_btn = tk.Button(
            parent,
            text="⬇   Download .cntag Files (ZIP)",
            bg=C_FUGRO_ORANGE, fg=C_WHITE,
            activebackground=C_FUGRO_ORANGE_D, activeforeground=C_WHITE,
            relief=tk.FLAT, font=("Helvetica Neue", 13, "bold"),
            cursor="hand2", pady=12,
            command=self._download_zip,
        )
        self._dl_btn.pack(fill=tk.X)
        self._dl_btn.bind("<Enter>", lambda _: self._dl_btn.config(bg=C_FUGRO_ORANGE_D))
        self._dl_btn.bind("<Leave>", lambda _: self._dl_btn.config(bg=C_FUGRO_ORANGE))

        # Counter label
        self._count_lbl = tk.Label(
            parent, text="0 tags ready", bg=C_WHITE,
            fg=C_MUTED, font=("Helvetica Neue", 9, "italic"),
        )
        self._count_lbl.pack(anchor="e", pady=(4, 0))

    def _build_right(self, parent):
        self._section_header(parent, "🗂  Generated Tag Files", C_FUGRO_NAVY_LT, C_FUGRO_BLUE_D)

        # Scrollable preview
        container = tk.Frame(parent, bg=C_FUGRO_NAVY_LT)
        container.pack(fill=tk.BOTH, expand=True)

        self._canvas = tk.Canvas(container, bg=C_FUGRO_NAVY_LT,
                                  bd=0, highlightthickness=0)
        sb = ttk.Scrollbar(container, orient="vertical",
                            command=self._canvas.yview,
                            style="Fugro.Vertical.TScrollbar")
        self._inner = tk.Frame(self._canvas, bg=C_FUGRO_NAVY_LT)

        self._canvas.create_window((0, 0), window=self._inner, anchor="nw")
        self._canvas.configure(yscrollcommand=sb.set)

        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self._canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self._inner.bind("<Configure>",
            lambda _: self._canvas.configure(
                scrollregion=self._canvas.bbox("all")))

        self._empty_lbl = tk.Label(
            self._inner,
            text="Fill in fields to see tag preview…",
            fg=C_MUTED, bg=C_FUGRO_NAVY_LT,
            font=("Helvetica Neue", 11, "italic"),
        )
        self._empty_lbl.pack(anchor="w", pady=8)

        # Hint box
        hint = tk.Frame(parent, bg=C_HINT_BG,
                        highlightbackground=C_HINT_BORDER, highlightthickness=2)
        hint.pack(fill=tk.X, pady=(14, 0))

        tk.Frame(hint, bg=C_FUGRO_ORANGE, width=5).pack(side=tk.LEFT, fill=tk.Y)
        tk.Label(
            hint,
            text=(
                "Each filled field generates one .cntag file.\n"
                "Click Download to bundle all files in a ZIP.\n"
                "Runs entirely on your machine — no internet needed."
            ),
            bg=C_HINT_BG, fg="#5A4000",
            font=("Helvetica Neue", 10),
            justify=tk.LEFT, padx=10, pady=8,
        ).pack(side=tk.LEFT, anchor="w")

    def _build_footer(self):
        footer = tk.Frame(self, bg=C_FUGRO_NAVY)
        footer.pack(fill=tk.X, side=tk.BOTTOM)
        # Top orange stripe
        tk.Frame(footer, bg=C_FUGRO_ORANGE, height=3).pack(fill=tk.X)
        row = tk.Frame(footer, bg=C_FUGRO_NAVY)
        row.pack(fill=tk.X, padx=20, pady=8)
        tk.Label(row, text="© Fugro  |  Data Tags Creator Tool  |  Works offline",
                 bg=C_FUGRO_NAVY, fg=C_FOOTER_FG,
                 font=("Helvetica Neue", 9)).pack(side=tk.LEFT)
        tk.Label(row, text="Author: Christo Todorov",
                 bg=C_FUGRO_NAVY, fg=C_FUGRO_ORANGE,
                 font=("Helvetica Neue", 9, "bold")).pack(side=tk.RIGHT)

    @staticmethod
    def _section_header(parent, text, bg, fg):
        frame = tk.Frame(parent, bg=bg)
        frame.pack(fill=tk.X, pady=(0, 12))
        tk.Label(frame, text=text, bg=bg, fg=fg,
                 font=("Helvetica Neue", 11, "bold"),
                 pady=4, padx=0).pack(side=tk.LEFT)

    # ── Logic ──────────────────────────────────────────────────────────────────

    def _get_value(self, key):
        w = self._vars[key]
        if isinstance(w, PlaceholderEntry):
            return w.real_value()
        return w.get().strip()

    def _get_tag_names(self):
        return [
            f"{key}.{self._get_value(key).replace(' ', '_')}.cntag"
            for key in FIELD_KEYS
            if self._get_value(key)
        ]

    # Alternating tag row colours for visual richness
    TAG_COLOURS = [
        ("#E8F4FD", C_FUGRO_ORANGE),   # light blue + orange bar
        ("#EEF8F0", C_FUGRO_BLUE),     # light green-tint + blue bar
        ("#FFF4E6", C_FUGRO_NAVY),     # warm tint + navy bar
    ]

    def _update_preview(self):
        for w in self._inner.winfo_children():
            if w is not self._empty_lbl:
                w.destroy()

        tags = self._get_tag_names()
        n = len(tags)

        self._count_lbl.config(
            text=f"{n} tag{'s' if n != 1 else ''} ready",
            fg=C_FUGRO_ORANGE if n else C_MUTED,
        )

        if not tags:
            self._empty_lbl.pack(anchor="w", pady=8)
            return

        self._empty_lbl.pack_forget()

        for i, tag in enumerate(tags):
            bg, accent = self.TAG_COLOURS[i % len(self.TAG_COLOURS)]

            row = tk.Frame(self._inner, bg=bg)
            row.pack(fill=tk.X, pady=2)

            tk.Frame(row, bg=accent, width=5).pack(side=tk.LEFT, fill=tk.Y)

            tk.Label(row, text="📄", bg=bg,
                     font=("Helvetica Neue", 11), padx=6, pady=5).pack(side=tk.LEFT)

            tk.Label(row, text=tag, bg=bg, fg=C_FUGRO_NAVY,
                     font=("Courier New", 10, "bold"),
                     anchor="w", pady=5, padx=4).pack(side=tk.LEFT, fill=tk.X, expand=True)

        # Resize canvas scroll region
        self._inner.update_idletasks()
        self._canvas.configure(scrollregion=self._canvas.bbox("all"))

    def _download_zip(self):
        tags = self._get_tag_names()
        if not tags:
            messagebox.showwarning(
                "Nothing to download",
                "Please fill in at least one field before downloading.",
            )
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".zip",
            filetypes=[("ZIP archive", "*.zip")],
            initialfile="data_tags.zip",
            title="Save ZIP archive",
        )
        if not path:
            return

        with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for tag in tags:
                zf.writestr(tag, "")

        messagebox.showinfo(
            "Done!",
            f"✅  Saved {len(tags)} .cntag file(s) to:\n{path}",
        )


def main():
    app = DataTagsApp()
    app.mainloop()


if __name__ == "__main__":
    main()
