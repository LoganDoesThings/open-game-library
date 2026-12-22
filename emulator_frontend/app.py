"""A small native desktop interface for the game library."""
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import subprocess
import queue
import threading
import os
import sys
import json
import tempfile
from datetime import datetime
from pathlib import Path
from .core import SYSTEMS, CONSOLE_NOTES, LIBRARY_ONLY, PERFORMANCE_DEFAULTS, PERFORMANCE_VALUES, ScanCancelled, data_dir, game_name, game_save_directory, is_game_file, load_config, machine_info, recommendation, save_config, scan_folder
from .library_cards import GameCard
from .modern_inspection import inspect_game
from .wii_sd import create_homebrew_sd, import_wii_sd, wii_sd_path
from .three_ds_audio import create_homebrew_audio_marker
from .save_backup import create_backup, recover_backup
from .controllers import (
    ControllerError,
    ControllerMonitor,
    DEFAULT_BTN_MAP,
    DEFAULT_KEYBOARD_MAP,
    GamepadInput,
    KEYBOARD_BUTTON_NAMES,
    SDL_SCANCODES,
    normalize_input_bindings,
)
from .console_setup import DIRECTORIES, NOTES, import_file, prepare_directories, safe_destination, slots_for, system_root


def launch_failure_detail(log_path):
    """Return a concise core error from a bounded tail of a launch log."""
    try:
        with log_path.open('rb') as log:
            log.seek(0, os.SEEK_END)
            log.seek(max(0, log.tell() - 65536))
            lines = log.read().decode('utf-8', errors='replace').splitlines()
    except OSError:
        return None
    for prefix in ('Core message: ', 'Host error: '):
        for line in reversed(lines):
            if line.startswith(prefix) and line[len(prefix):].strip():
                return line[len(prefix):].strip()[:240]
    return None


def selected_game_diagnostics(game, active_cores, last_log):
    """Describe basic launch prerequisites without claiming compatibility."""
    if not game:
        return "Select a game in Library to check its launch prerequisites."
    system = game.get("system", "")
    path = game.get("path", "")
    core = active_cores.get(system)
    lines = [f"Game: {game.get('name', 'Unknown')}", f"System: {system or 'Unknown'}",
             f"Game file: {'found' if path and Path(path).is_file() else 'missing or unavailable'}"]
    if system in LIBRARY_ONLY:
        lines.append("Launching: this system is currently library-only.")
    if not core:
        lines.append("Core: none selected. Choose one under Cores.")
    else:
        lines.append(f"Selected core: {core}")
        lines.append(f"Core file: {'found' if Path(core).is_file() else 'missing or unavailable'}")
    lines.append(f"Latest session log: {last_log}" if last_log else "Latest session log: no game launched this session.")
    lines.append("File presence does not establish compatibility or confirm required firmware. "
                 "See the launch log for core, video and audio details; review it for private information before sharing.")
    return "\n".join(lines)


COLORS = {
    "background": "#0d1015",
    "sidebar": "#141820",
    "surface": "#20252d",
    "surface_hover": "#2b3239",
    "border": "#39434a",
    "text": "#e6edf3",
    "muted": "#9aabb8",
    "accent": "#b6f072",
    "accent_hover": "#d0ff9f",
    "accent_ink": "#151b0d",
    "selected": "#304238",
}


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Savepoint")
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        width = min(1120, max(480, screen_width - 48))
        height = min(760, max(360, screen_height - 80))
        self.geometry(
            f"{width}x{height}+{max(0, (screen_width - width) // 2)}"
            f"+{max(0, (screen_height - height) // 2)}"
        )
        self.minsize(min(480, width), min(360, height))
        try:
            self.config_data = load_config()
        except ValueError as exc:
            messagebox.showerror("Configuration error", str(exc), parent=self)
            self.destroy()
            return
        self.system = tk.StringVar(value=list(SYSTEMS)[0])
        self.system_note = tk.StringVar(value="")
        self.status = tk.StringVar(value="Add a game, then choose a core for its system.")
        self.scan_cancel = None
        self.scan_results = queue.Queue()
        self.last_log = None
        self.save_job_busy = False
        self.save_job_results = queue.Queue()
        self.save_job_timer = None
        self.active_game_processes = []
        self.vulkan_results = queue.Queue()
        self.vulkan_busy = False
        self.setup_busy = False
        self.setup_results = queue.Queue()
        self.inspect_busy = False
        self.inspect_results = queue.Queue()
        self.inspect_timer = None
        self.computer_info = machine_info()
        self._build()
        self.change_system()
        self.refresh()

    def destroy(self):
        if getattr(self, "input_timer", None) is not None:
            self.after_cancel(self.input_timer)
            self.input_timer = None
        if getattr(self, "input_monitor", None) is not None:
            self.input_monitor.close()
            self.input_monitor = None
        if getattr(self, "inspect_timer", None) is not None:
            self.after_cancel(self.inspect_timer)
            self.inspect_timer = None
        if getattr(self, "save_job_timer", None) is not None:
            self.after_cancel(self.save_job_timer)
            self.save_job_timer = None
        super().destroy()

    def _build(self):
        self.configure(bg=COLORS["background"])
        menu = tk.Menu(
            self, bg=COLORS["sidebar"], fg=COLORS["text"],
            activebackground=COLORS["surface_hover"], activeforeground=COLORS["accent"],
            relief="flat", borderwidth=0,
        )
        diagnostics = tk.Menu(
            menu, tearoff=False, bg=COLORS["sidebar"], fg=COLORS["text"],
            activebackground=COLORS["surface_hover"], activeforeground=COLORS["accent"],
            relief="flat", borderwidth=0,
        )
        diagnostics.add_command(label="Check selected game", command=self.show_selected_diagnostics)
        diagnostics.add_command(label="Open selected game save folder", command=self.open_selected_save_folder)
        diagnostics.add_command(label="Open selected 3DS texture folder", command=self.open_selected_3ds_texture_folder)
        diagnostics.add_command(label="Back up selected game saves…", command=self.backup_selected_saves)
        diagnostics.add_command(label="Recover save backup to new folder…", command=self.recover_save_backup)
        diagnostics.add_command(label="View latest launch log", command=self.show_log)
        diagnostics.add_command(label="Prepare selected 3DS homebrew audio…", command=self.prepare_3ds_homebrew_audio)
        menu.add_cascade(label="Diagnostics", menu=diagnostics)
        self.configure(menu=menu)
        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("TFrame", background=COLORS["background"])
        style.configure("Card.TFrame", background=COLORS["surface"])
        style.configure("Sidebar.TFrame", background=COLORS["sidebar"])
        style.configure(
            "TLabel", background=COLORS["background"], foreground=COLORS["text"],
            font=("TkDefaultFont", 10),
        )
        style.configure("Muted.TLabel", foreground=COLORS["muted"])
        style.configure("Heading.TLabel", font=("TkDefaultFont", 24, "bold"))
        style.configure("Section.TLabel", font=("TkDefaultFont", 13, "bold"))
        style.configure("CardTitle.TLabel", background=COLORS["surface"], foreground=COLORS["text"], font=("TkDefaultFont", 12, "bold"))
        style.configure("CardMuted.TLabel", background=COLORS["surface"], foreground=COLORS["muted"], font=("TkDefaultFont", 9))
        style.configure(
            "BrandMark.TLabel", background=COLORS["accent"], foreground=COLORS["accent_ink"],
            padding=(10, 5), font=("TkDefaultFont", 17, "bold"),
        )
        style.configure(
            "Brand.TLabel", background=COLORS["sidebar"], foreground=COLORS["text"],
            font=("TkDefaultFont", 11, "bold"),
        )
        style.configure(
            "BrandSub.TLabel", background=COLORS["sidebar"], foreground=COLORS["muted"],
            font=("TkDefaultFont", 9),
        )
        style.configure(
            "NavSection.TLabel", background=COLORS["sidebar"], foreground=COLORS["muted"],
            font=("TkDefaultFont", 8, "bold"),
        )
        style.configure(
            "Nav.TButton", anchor="w", padding=(14, 6), background=COLORS["sidebar"],
            foreground=COLORS["muted"], borderwidth=0, font=("TkDefaultFont", 10, "bold"),
        )
        style.map(
            "Nav.TButton",
            background=[("active", COLORS["surface_hover"]), ("focus", COLORS["surface_hover"])],
            foreground=[("active", COLORS["text"]), ("focus", COLORS["text"])],
        )
        style.configure(
            "NavSelected.TButton", anchor="w", padding=(14, 6),
            background=COLORS["selected"], foreground=COLORS["accent"],
            borderwidth=0, font=("TkDefaultFont", 10, "bold"),
        )
        style.map(
            "NavSelected.TButton",
            background=[("active", COLORS["selected"]), ("focus", COLORS["selected"])],
        )
        for name, selected in (("CompactNav.TButton", False), ("CompactNavSelected.TButton", True)):
            style.configure(
                name, anchor="center", padding=(2, 7), borderwidth=0,
                background=COLORS["selected"] if selected else COLORS["sidebar"],
                foreground=COLORS["accent"] if selected else COLORS["muted"],
                font=("TkDefaultFont", 9, "bold"),
            )
            style.map(name, background=[("active", COLORS["selected"] if selected else COLORS["surface_hover"])],
                      foreground=[("active", COLORS["accent"] if selected else COLORS["text"])])
        style.configure("SidebarToggle.TButton", padding=(6, 4), borderwidth=0,
                        background=COLORS["sidebar"], foreground=COLORS["muted"],
                        font=("TkDefaultFont", 12, "bold"))
        style.map("SidebarToggle.TButton", background=[("active", COLORS["surface_hover"])],
                  foreground=[("active", COLORS["text"])])
        style.configure(
            "SidebarFooter.TLabel", background=COLORS["sidebar"], foreground=COLORS["muted"],
            font=("TkDefaultFont", 8, "bold"),
        )
        style.configure(
            "TButton", padding=(12, 8), background=COLORS["surface"],
            borderwidth=0, foreground=COLORS["text"],
        )
        style.map(
            "TButton",
            background=[("active", COLORS["surface_hover"]), ("disabled", COLORS["sidebar"])],
            foreground=[("disabled", COLORS["muted"])],
        )
        style.configure("TMenubutton", background=COLORS["surface"], foreground=COLORS["text"], padding=(10, 8), borderwidth=0, arrowcolor=COLORS["text"])
        style.map("TMenubutton", background=[("active", COLORS["surface_hover"])])
        style.configure(
            "Accent.TButton", background=COLORS["accent"], foreground=COLORS["accent_ink"],
            padding=(18, 9), font=("TkDefaultFont", 10, "bold"),
        )
        style.map(
            "Accent.TButton",
            background=[("active", COLORS["accent_hover"]), ("disabled", COLORS["surface_hover"])],
            foreground=[("disabled", COLORS["muted"])],
        )
        style.configure(
            "Treeview", background=COLORS["surface"], fieldbackground=COLORS["surface"],
            foreground=COLORS["text"], rowheight=36, borderwidth=0,
            font=("TkDefaultFont", 10),
        )
        style.configure(
            "Treeview.Heading", background=COLORS["sidebar"], foreground=COLORS["muted"],
            padding=(8, 8), font=("TkDefaultFont", 9, "bold"), relief="flat",
        )
        style.map(
            "Treeview", background=[("selected", COLORS["selected"])],
            foreground=[("selected", COLORS["accent"])],
        )
        style.configure(
            "TEntry", padding=7, fieldbackground=COLORS["surface"],
            foreground=COLORS["text"],
        )
        style.configure(
            "TCombobox", padding=6, fieldbackground=COLORS["surface"],
            foreground=COLORS["text"], arrowcolor=COLORS["accent"],
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", COLORS["surface"])],
            foreground=[("readonly", COLORS["text"])],
        )
        style.configure(
            "TCheckbutton", background=COLORS["background"], foreground=COLORS["text"],
            focuscolor=COLORS["accent"],
        )
        style.map(
            "TCheckbutton",
            background=[("active", COLORS["background"])],
            foreground=[("disabled", COLORS["muted"])],
        )
        style.configure(
            "TLabelframe", background=COLORS["background"], bordercolor=COLORS["border"],
        )
        style.configure(
            "TLabelframe.Label", background=COLORS["background"],
            foreground=COLORS["accent"], font=("TkDefaultFont", 9, "bold"),
        )
        style.configure(
            "TScrollbar", background=COLORS["surface"], troughcolor=COLORS["background"],
            bordercolor=COLORS["background"], arrowcolor=COLORS["muted"],
        )

        shell = ttk.Frame(self)
        shell.pack(fill="both", expand=True)
        self.sidebar = ttk.Frame(shell, style="Sidebar.TFrame", width=202)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        self.sidebar.grid_propagate(False)
        self.sidebar.grid_columnconfigure(0, weight=1)
        self.sidebar_collapsed = False
        self.current_page = "library"
        self.nav_tooltip = None
        self.sidebar_brand = ttk.Label(self.sidebar, text="SAVEPOINT", style="Brand.TLabel")
        self.sidebar_brand.grid(row=0, column=0, sticky="w", padx=(18, 0), pady=(16, 10))
        self.sidebar_toggle = ttk.Button(self.sidebar, text="‹", width=2, style="SidebarToggle.TButton",
                                         command=self.toggle_sidebar, takefocus=True)
        self.sidebar_toggle.grid(row=0, column=1, padx=(0, 12), pady=(16, 10))
        self.sidebar_toggle.bind("<Enter>", self.show_sidebar_toggle_tooltip)
        self.sidebar_toggle.bind("<FocusIn>", self.show_sidebar_toggle_tooltip)
        self.sidebar_toggle.bind("<Leave>", self.hide_nav_tooltip)
        self.sidebar_toggle.bind("<FocusOut>", self.hide_nav_tooltip)
        self.sidebar_sections = []
        self.nav_buttons = {}
        self.nav_labels = {"library": ("Game library", "LB"), "cores": ("Cores & engines", "EN"),
                           "setup": ("Console files", "CF"), "input": ("Controllers", "IN"),
                           "performance": ("Performance", "PF"), "computer": ("This computer", "PC")}
        for row, (key, label) in enumerate(((None, "PLAY"), ("library", "Game library"),
                           (None, "SETUP"), ("cores", "Cores & engines"), ("setup", "Console files"),
                           ("input", "Controllers"), (None, "SYSTEM"),
                           ("performance", "Performance"), ("computer", "This computer")), start=1):
            if key is None:
                section = ttk.Label(self.sidebar, text=label, style="NavSection.TLabel")
                section.grid(row=row, column=0, columnspan=2, sticky="ew", padx=22, pady=(6, 0))
                self.sidebar_sections.append(section)
                continue
            button = ttk.Button(self.sidebar, text=label, width=18, style="Nav.TButton", command=lambda page=key: self.show_page(page))
            button.grid(row=row, column=0, columnspan=2, sticky="ew", padx=10, pady=1)
            button.bind("<Enter>", lambda event, page=key: self.show_nav_tooltip(page, event.widget))
            button.bind("<FocusIn>", lambda event, page=key: self.show_nav_tooltip(page, event.widget))
            button.bind("<Leave>", self.hide_nav_tooltip)
            button.bind("<FocusOut>", self.hide_nav_tooltip)
            self.nav_buttons[key] = button
        self.sidebar.grid_rowconfigure(10, weight=1)
        self.sidebar_footer = ttk.Label(self.sidebar, text="YOUR GAMES. YOUR SPACE.", style="SidebarFooter.TLabel")
        self.sidebar_footer.grid(row=11, column=0, columnspan=2, sticky="sw", padx=18, pady=16)

        content = ttk.Frame(shell, padding=(32, 28))
        self.content = content
        content.pack(side="left", fill="both", expand=True)
        self.pages = {}
        for key in ("library", "cores", "setup", "input", "performance", "computer"):
            page = ttk.Frame(content)
            page.grid(row=0, column=0, sticky="nsew")
            self.pages[key] = page
        content.rowconfigure(0, weight=1)
        content.columnconfigure(0, weight=1)

        page = self.pages["library"]
        top = ttk.Frame(page)
        top.pack(fill="x")
        self.library_heading = tk.StringVar(value="Your games, together.")
        ttk.Label(top, textvariable=self.library_heading, style="Heading.TLabel").pack(side="left")
        self.add_folder_button = ttk.Button(top, text="+  Add folder", style="Accent.TButton", command=self.add_folder)
        self.add_folder_button.pack(side="right")
        ttk.Button(top, text="Add game", command=self.add_game).pack(side="right", padx=(0, 8))
        self.library_subtitle = ttk.Label(page, text="Choose a game to start playing, or add one to your library.", style="Muted.TLabel")
        self.library_subtitle.pack(anchor="w", pady=(4, 18))
        tools = ttk.Frame(page)
        self.library_tools = tools
        tools.pack(fill="x", pady=(0, 12))
        self.folder_system_label = ttk.Label(tools, text="System for new folder", style="Muted.TLabel")
        self.folder_system_label.pack(side="left")
        self.library_system = ttk.Combobox(tools, textvariable=self.system, values=list(SYSTEMS), state="readonly", width=19)
        self.library_system.pack(side="left", padx=(8, 0))
        self.library_system.bind("<<ComboboxSelected>>", lambda _: self.change_system())
        self.refresh_library_button = ttk.Button(tools, text="Refresh", command=self.refresh_folders)
        self.refresh_library_button.pack(side="right", padx=(6, 0))
        self.cancel_scan_button = ttk.Button(tools, text="Cancel scan", command=self.cancel_scan)
        self.cancel_scan_button.pack(side="right")
        ttk.Label(page, textvariable=self.system_note, style="Muted.TLabel", wraplength=560).pack(anchor="w", pady=(0, 6))
        searchrow = ttk.Frame(page)
        searchrow.pack(fill="x", pady=(0, 10))
        self.search = tk.StringVar()
        ttk.Label(searchrow, text="Search", style="Muted.TLabel").pack(side="left", padx=(0, 8))
        ttk.Entry(searchrow, textvariable=self.search).pack(side="left", fill="x", expand=True)
        self.favorites_only = tk.BooleanVar(value=False)
        self.favorites_check = ttk.Checkbutton(searchrow, text="Favorites", variable=self.favorites_only, command=self.refresh)
        self.favorites_check.pack(side="left", padx=(10, 0))
        self.search.trace_add("write", lambda *_: self.refresh())
        self.library_view = tk.StringVar(value="cards")
        self.view_toggle_button = ttk.Button(searchrow, text="Cards / list", command=self.toggle_library_view)
        self.view_toggle_button.pack(side="left", padx=(10, 0))
        self.library_area = ttk.Frame(page)
        self.card_canvas = tk.Canvas(self.library_area, bg=COLORS["background"], highlightthickness=0)
        self.card_scroll = ttk.Scrollbar(self.library_area, orient="vertical", command=self.card_canvas.yview)
        self.card_canvas.configure(yscrollcommand=self.card_scroll.set)
        self.card_frame = ttk.Frame(self.card_canvas)
        self.empty_library = ttk.Label(self.card_frame, text="No games match. Add a game or adjust your search.", style="Muted.TLabel", wraplength=380)
        self.card_window = self.card_canvas.create_window((0, 0), window=self.card_frame, anchor="nw")
        self.card_frame.bind("<Configure>", lambda _: self.card_canvas.configure(scrollregion=self.card_canvas.bbox("all")))
        self.card_canvas.bind("<Configure>", self.layout_cards)
        self.bind_card_scroll(self.card_canvas)
        self.bind_card_scroll(self.card_frame)
        self.cards = {}
        table = ttk.Frame(self.library_area, style="Card.TFrame")
        self.library_table = table
        self.tree = ttk.Treeview(table, columns=("system", "path"), show="tree headings", selectmode="browse")
        self.tree.heading("#0", text="GAME")
        self.tree.heading("system", text="SYSTEM")
        self.tree.heading("path", text="FILE")
        self.tree.column("#0", width=220, minwidth=120)
        self.tree.column("system", width=130, minwidth=100)
        self.tree.column("path", width=240, minwidth=100)
        scroll = ttk.Scrollbar(table, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree.bind("<Double-1>", lambda _: self.launch())
        self.tree.bind("<<TreeviewSelect>>", lambda _: self.update_card_selection())
        actions = ttk.Frame(page)
        ttk.Button(actions, text="Play selected", style="Accent.TButton", command=self.launch).pack(side="right")
        self.game_options_button = ttk.Button(actions, text="Game options", command=self.game_options)
        self.game_options_button.pack(side="left")
        more = ttk.Menubutton(actions, text="More…", width=7)
        more_menu = tk.Menu(more, tearoff=False)
        self.library_more_menu = more_menu
        more_menu.add_command(label="Add folder…", command=self.add_folder)
        more_menu.add_command(label="Manage folders…", command=self.manage_folders)
        more_menu.add_command(label="Refresh library", command=self.refresh_folders)
        more_menu.add_command(label="Cards / list", command=self.toggle_library_view)
        more_menu.add_checkbutton(label="Favorites only", variable=self.favorites_only, command=self.refresh)
        more_menu.add_command(label="Game options…", command=self.game_options)
        more_menu.add_command(label="Cancel scan", command=self.cancel_scan)
        more_menu.add_separator()
        more_menu.add_command(label="Open save folder", command=self.open_selected_save_folder)
        more_menu.add_command(label="Open 3DS texture folder", command=self.open_selected_3ds_texture_folder)
        more_menu.add_command(label="Back up saves…", command=self.backup_selected_saves)
        more_menu.add_command(label="Inspect game", command=self.inspect_selected)
        more_menu.add_command(label="Wii SD (optional)…", command=self.import_selected_wii_sd)
        more_menu.add_separator()
        more_menu.add_command(label="Remove from library", command=self.remove)
        more.configure(menu=more_menu)
        more.pack(side="left", padx=(6, 0))
        self.library_status_label = ttk.Label(page, textvariable=self.status, style="Muted.TLabel", wraplength=600)
        self.library_status_label.pack(side="bottom", anchor="w", pady=(10, 0))
        actions.pack(side="bottom", fill="x", pady=(10, 0))
        selected_panel = ttk.Frame(page, style="Card.TFrame", padding=(16, 12))
        self.library_selected_panel = selected_panel
        self.selected_title = tk.StringVar(value="Select a game")
        self.selected_detail = tk.StringVar(value="Choose a card to see its system and selected core.")
        ttk.Label(selected_panel, textvariable=self.selected_title, style="CardTitle.TLabel", wraplength=550).pack(anchor="w")
        self.selected_detail_label = ttk.Label(selected_panel, textvariable=self.selected_detail, style="CardMuted.TLabel", wraplength=550)
        self.selected_detail_label.pack(anchor="w", pady=(3, 0))
        selected_panel.pack(side="bottom", fill="x", pady=(10, 0))
        self.library_area.pack(fill="both", expand=True)
        self.card_scroll.pack(side="right", fill="y")
        self.card_canvas.pack(side="left", fill="both", expand=True)
        self.bind("<Configure>", self.resize_library_header, add="+")

        page = self.pages["cores"]
        ttk.Label(page, text="Cores", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(page, text="Choose a core for each system. You can switch cores anytime.", style="Muted.TLabel", wraplength=560).pack(anchor="w", pady=(4, 18))
        core_selector = ttk.Combobox(page, textvariable=self.system, values=list(SYSTEMS), state="readonly", width=28)
        core_selector.pack(anchor="w")
        core_selector.bind("<<ComboboxSelected>>", lambda _: self.change_system())
        self.core_status = tk.StringVar()
        ttk.Label(page, textvariable=self.core_status, style="Muted.TLabel", wraplength=560).pack(anchor="w", pady=(10, 8))
        ttk.Label(page, textvariable=self.system_note, style="Muted.TLabel", wraplength=560).pack(anchor="w", pady=(0, 6))
        core_buttons = ttk.Frame(page)
        core_buttons.pack(side="bottom", fill="x", pady=(12, 0))
        ttk.Button(core_buttons, text="Add core…", style="Accent.TButton", command=self.add_core).pack(side="left")
        ttk.Button(core_buttons, text="Use selected", command=self.select_core).pack(side="left", padx=6)
        ttk.Button(core_buttons, text="Remove", command=self.remove_core).pack(side="left")
        ttk.Button(page, text="Clear selected core", command=self.clear_core).pack(side="bottom", anchor="w", pady=(6, 0))
        ttk.Label(page, text="Experimental standalone core hosting. Compatibility varies by core and game.", style="Muted.TLabel", wraplength=560).pack(side="bottom", anchor="w", pady=(8, 0))
        self.core_list = tk.Listbox(
            page, activestyle="none", selectmode="browse", relief="flat",
            highlightthickness=1, highlightbackground=COLORS["border"],
            bg=COLORS["surface"], fg=COLORS["text"],
            selectbackground=COLORS["selected"], selectforeground=COLORS["accent"],
            font=("TkDefaultFont", 10),
        )
        self.core_list.pack(fill="both", expand=True)
        self.core_list.bind("<Double-1>", lambda _: self.select_core())

        page = self.pages["setup"]
        ttk.Label(page, text="Console setup", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(page, text="Prepare system folders and add your own required files.", style="Muted.TLabel", wraplength=560).pack(anchor="w", pady=(4, 14))
        setup_system = ttk.Combobox(page, textvariable=self.system, values=list(SYSTEMS), state="readonly", width=28)
        setup_system.pack(anchor="w")
        setup_system.bind("<<ComboboxSelected>>", lambda _: self.change_system())
        self.setup_note = tk.StringVar()
        ttk.Label(page, textvariable=self.setup_note, style="Muted.TLabel", wraplength=560).pack(anchor="w", pady=(10, 8))
        ttk.Label(page, text="System files", style="Section.TLabel").pack(anchor="w")
        self.setup_list = tk.Listbox(
            page, activestyle="none", selectmode="browse", height=5, relief="flat",
            highlightthickness=1, highlightbackground=COLORS["border"],
            bg=COLORS["surface"], fg=COLORS["text"],
            selectbackground=COLORS["selected"], selectforeground=COLORS["accent"],
            font=("TkDefaultFont", 10),
        )
        self.setup_list.pack(fill="both", expand=True, pady=(6, 8))
        self.setup_detail = tk.StringVar(value="Select a file to see its purpose.")
        ttk.Label(page, textvariable=self.setup_detail, style="Muted.TLabel", wraplength=560).pack(anchor="w")
        self.setup_list.bind("<<ListboxSelect>>", self.show_setup_detail)
        setup_buttons = ttk.Frame(page)
        setup_buttons.pack(fill="x")
        ttk.Button(setup_buttons, text="Import selected file…", style="Accent.TButton", command=self.import_setup_file).pack(side="left")
        ttk.Button(setup_buttons, text="Prepare folders", command=self.prepare_setup).pack(side="left", padx=6)
        ttk.Button(setup_buttons, text="Open system folder", command=self.open_system_folder).pack(side="left")
        ttk.Button(page, text="Official PS3 update page", command=self.open_ps3_page).pack(anchor="w", pady=(8, 0))
        self.setup_status = tk.StringVar(value="File detection checks presence only; it does not establish compatibility.")
        ttk.Label(page, textvariable=self.setup_status, style="Muted.TLabel", wraplength=560).pack(anchor="w", pady=(6, 0))

        page = self.pages["input"]
        ttk.Label(page, text="Controllers", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(page, text="Test devices and configure keyboard and controller input for libretro games.", style="Muted.TLabel").pack(anchor="w", pady=(4, 18))
        ttk.Label(page, text="System", style="Section.TLabel").pack(anchor="w", pady=(0, 5))
        selector = ttk.Combobox(page, textvariable=self.system, values=list(SYSTEMS), state="readonly", width=28)
        selector.pack(anchor="w")
        selector.bind("<<ComboboxSelected>>", lambda _: self.change_system())
        input_view = ttk.Frame(page)
        input_view.pack(fill="both", expand=True, pady=(12, 0))
        canvas = tk.Canvas(input_view, bg=COLORS["background"], highlightthickness=0)
        scrollbar = ttk.Scrollbar(input_view, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        self.input_container = ttk.Frame(canvas)
        canvas_window = canvas.create_window((0, 0), window=self.input_container, anchor="nw")
        self.input_container.bind("<Configure>", lambda _: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda event: canvas.itemconfigure(canvas_window, width=event.width))
        self.input_monitor = None
        self.input_timer = None
        self.input_ready = False

        page = self.pages["performance"]
        ttk.Label(page, text="Performance", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(page, text="Choose how Savepoint displays games and how DeSmuME runs.", style="Muted.TLabel", wraplength=560).pack(anchor="w", pady=(4, 12))
        settings_view = ttk.Frame(page)
        settings_view.pack(fill="both", expand=True)
        settings_canvas = tk.Canvas(settings_view, bg=COLORS["background"], highlightthickness=0)
        settings_scroll = ttk.Scrollbar(settings_view, orient="vertical", command=settings_canvas.yview)
        settings_canvas.configure(yscrollcommand=settings_scroll.set)
        settings_scroll.pack(side="right", fill="y")
        settings_canvas.pack(side="left", fill="both", expand=True)
        settings_body = ttk.Frame(settings_canvas)
        settings_window = settings_canvas.create_window((0, 0), window=settings_body, anchor="nw")
        settings_body.bind("<Configure>", lambda _: settings_canvas.configure(scrollregion=settings_canvas.bbox("all")))
        settings_canvas.bind("<Configure>", lambda event: settings_canvas.itemconfigure(settings_window, width=event.width))
        saved = self.config_data['performance']
        self.performance_vars = {}
        for key, label in (("renderer", "Display renderer"), ("filter", "Image filter"), ("scale", "Initial window scale"), ("dual_screen_layout", "DS / 3DS screen layout"), ("ds_threads", "DeSmuME 3D renderer threads"), ("ds_resolution", "DeSmuME 3D internal resolution"), ("three_ds_resolution", "Azahar 3DS internal resolution"), ("three_ds_custom_textures", "Azahar 3DS custom textures"), ("ds_external_bios", "DeSmuME external BIOS / firmware"), ("wii_controller", "Wii Dolphin controller mode"), ("dolphin_resolution", "Dolphin internal resolution")):
            ttk.Label(settings_body, text=label, style="Section.TLabel").pack(anchor="w", pady=(7, 2))
            value = saved.get(key, PERFORMANCE_DEFAULTS[key])
            if value not in PERFORMANCE_VALUES[key]:
                value = PERFORMANCE_DEFAULTS[key]
            variable = tk.StringVar(value=value)
            self.performance_vars[key] = variable
            ttk.Combobox(settings_body, textvariable=variable, values=PERFORMANCE_VALUES[key], state="readonly", width=23).pack(anchor="w")
        ttk.Label(settings_body, text="Auto uses accelerated display when available and a conservative DS thread setting based on CPU threads. Higher internal resolution costs performance. Core settings apply only when supported and take effect next launch.", style="Muted.TLabel", wraplength=560).pack(anchor="w", pady=(12, 8))
        row = ttk.Frame(settings_body)
        row.pack(anchor="w", pady=(0, 8))
        ttk.Button(row, text="Save settings", style="Accent.TButton", command=self.save_performance).pack(side="left")
        ttk.Button(row, text="Restore automatic defaults", command=self.reset_performance).pack(side="left", padx=8)
        self.performance_status = tk.StringVar()
        ttk.Label(settings_body, textvariable=self.performance_status, style="Muted.TLabel").pack(anchor="w", pady=(0, 8))

        page = self.pages["computer"]
        ttk.Label(page, text="This computer", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(page, text="A starting point for your setup.", style="Muted.TLabel").pack(anchor="w", pady=(4, 24))
        computer_view = ttk.Frame(page)
        computer_view.pack(fill="both", expand=True)
        computer_canvas = tk.Canvas(computer_view, bg=COLORS["background"], highlightthickness=0)
        computer_scroll = ttk.Scrollbar(computer_view, orient="vertical", command=computer_canvas.yview)
        computer_canvas.configure(yscrollcommand=computer_scroll.set)
        computer_scroll.pack(side="right", fill="y")
        computer_canvas.pack(side="left", fill="both", expand=True)
        computer_body = ttk.Frame(computer_canvas)
        computer_window = computer_canvas.create_window((0, 0), window=computer_body, anchor="nw")
        computer_body.bind("<Configure>", lambda _: computer_canvas.configure(scrollregion=computer_canvas.bbox("all")))
        computer_canvas.bind("<Configure>", lambda event: computer_canvas.itemconfigure(computer_window, width=event.width))
        info = self.computer_info
        ram = f'{info["memory_bytes"] / 1024**3:.1f} GiB' if info["memory_bytes"] else "Unknown"
        for label, value in (("Operating system", info["os"]), ("Architecture", info["architecture"]), ("Processor", info["processor"]), ("CPU threads", str(info["threads"] or "Unknown")), ("Memory", ram), ("Graphics", info["gpu"] or "Not detected")):
            ttk.Label(computer_body, text=label.upper(), style="Muted.TLabel").pack(anchor="w", pady=(12, 2))
            ttk.Label(computer_body, text=value, wraplength=560).pack(anchor="w")
        if info.get('graphics_warning'):
            ttk.Label(computer_body, text=info['graphics_warning'], wraplength=560).pack(anchor='w', pady=(8, 0))
        ttk.Button(computer_body, text="Check Vulkan devices", command=self.check_vulkan).pack(anchor="w", pady=(18, 0))
        ttk.Button(computer_body, text="Test Vulkan graphics queue", command=self.check_vulkan_queue).pack(anchor="w", pady=(8, 0))
        ttk.Button(computer_body, text="Test Vulkan window support", command=self.check_vulkan_surface).pack(anchor="w", pady=(8, 0))
        ttk.Button(computer_body, text="Test Vulkan frame presentation", command=self.check_vulkan_present).pack(anchor="w", pady=(8, 0))
        self.vulkan_status = tk.StringVar(value="Vulkan check has not run.")
        ttk.Label(computer_body, textvariable=self.vulkan_status, style="Muted.TLabel", wraplength=560).pack(anchor="w", pady=(5, 0))
        ttk.Label(computer_body, text="RECOMMENDATION", style="Muted.TLabel").pack(anchor="w", pady=(20, 2))
        ttk.Label(computer_body, text=recommendation(info), wraplength=560).pack(anchor="w")
        ttk.Label(computer_body, text="This is general guidance, not a benchmark.", style="Muted.TLabel", wraplength=560).pack(anchor="w", pady=(8, 0))
        self.show_page("library")

    def check_vulkan(self):
        if self.vulkan_busy:
            return
        self.vulkan_busy = True
        self.vulkan_status.set("Checking Vulkan in a separate process…")
        def worker():
            args = ([sys.executable, "--vulkan-probe"] if getattr(sys, "frozen", False)
                    else [sys.executable, "-m", "emulator_frontend.vulkan_probe"])
            try:
                result = subprocess.run(args, capture_output=True, text=True, timeout=15, check=True)
                report = json.loads(result.stdout)
                if not isinstance(report, dict) or not isinstance(report.get("devices"), list):
                    raise ValueError("Unexpected Vulkan probe result")
                lines = [report.get("message", "Vulkan probe completed.")]
                for device in report["devices"]:
                    kind = " (software device)" if device.get("type") == 4 else ""
                    lines.append(f"• {device.get('name', 'Unknown device')}: Vulkan {device.get('api', 'unknown')}{kind}")
                    queues = device.get("graphics_compute_queues")
                    queue_text = "unknown" if queues is None else ("yes" if queues else "no")
                    swapchain = device.get("swapchain_extension")
                    swapchain_text = "unknown" if swapchain is None else ("yes" if swapchain else "no")
                    api_text = "yes" if device.get("api_1_1") else "no"
                    lines.append(f"  Vulkan 1.1+: {api_text}; combined graphics/compute queue: {queue_text}; swapchain extension: {swapchain_text}")
                lines.append("\nThese are preliminary capability checks, not a compatibility test. The Xbox 360 Vulkan bridge is experimental; gameplay and performance remain unvalidated.")
                self.vulkan_results.put((True, "\n".join(lines)))
            except (OSError, subprocess.SubprocessError, ValueError, TypeError) as exc:
                self.vulkan_results.put((False, f"Vulkan check could not finish: {exc}"))
        threading.Thread(target=worker, daemon=True).start()
        self.after(100, self.poll_vulkan)

    def check_vulkan_queue(self):
        if self.vulkan_busy:
            return
        self.vulkan_busy = True
        self.vulkan_status.set("Testing Vulkan graphics queue in a separate process…")
        def worker():
            args = ([sys.executable, "--vulkan-queue-test"] if getattr(sys, "frozen", False)
                    else [sys.executable, "-m", "emulator_frontend.vulkan_queue"])
            try:
                result = subprocess.run(args, capture_output=True, text=True, timeout=20, check=True)
                report = json.loads(result.stdout)
                if not isinstance(report, dict) or not isinstance(report.get("success"), bool):
                    raise ValueError("Unexpected Vulkan queue test result")
                detail = str(report.get("message", "Test completed."))
                if report.get("device"):
                    detail += "\nDevice: " + str(report["device"])
                detail += "\n\nThis checks a Vulkan image clear, transfer and readback. It does not validate an emulator core or gameplay."
                self.vulkan_results.put((report["success"], detail))
            except (OSError, subprocess.SubprocessError, ValueError, TypeError) as exc:
                self.vulkan_results.put((False, f"Vulkan queue test could not finish: {exc}"))
        threading.Thread(target=worker, daemon=True).start()
        self.after(100, self.poll_vulkan)

    def check_vulkan_surface(self):
        if self.vulkan_busy:
            return
        self.vulkan_busy = True
        self.vulkan_status.set("Testing Vulkan window support in a separate process…")
        def worker():
            args = ([sys.executable, "--vulkan-surface-test"] if getattr(sys, "frozen", False)
                    else [sys.executable, "-m", "emulator_frontend.vulkan_surface"])
            try:
                result = subprocess.run(args, capture_output=True, text=True, timeout=20, check=True)
                report = json.loads(result.stdout)
                if not isinstance(report, dict) or not isinstance(report.get("success"), bool):
                    raise ValueError("Unexpected Vulkan surface test result")
                lines = [str(report.get("message", "Test completed."))]
                for device in report.get("devices", []):
                    queues = device.get("queue_families", [])
                    kind = " (software device)" if device.get("type") == 4 else ""
                    lines.append(f"• {device.get('name', 'Unknown device')}{kind}: " +
                                 ("present-capable queues " + ", ".join(map(str, queues)) if queues else "no matching queue"))
                lines.append("\nThis checks surface support only; it does not render or present a frame. The core Vulkan bridge remains experimental.")
                self.vulkan_results.put((report["success"], "\n".join(lines)))
            except (OSError, subprocess.SubprocessError, ValueError, TypeError) as exc:
                self.vulkan_results.put((False, f"Vulkan surface test could not finish: {exc}"))
        threading.Thread(target=worker, daemon=True).start()
        self.after(100, self.poll_vulkan)

    def check_vulkan_present(self):
        if self.vulkan_busy:
            return
        self.vulkan_busy = True
        self.vulkan_status.set("Testing Vulkan frame presentation in a separate process…")
        def worker():
            args = ([sys.executable, "--vulkan-present-test"] if getattr(sys, "frozen", False)
                    else [sys.executable, "-m", "emulator_frontend.vulkan_surface", "--present"])
            try:
                result = subprocess.run(args, capture_output=True, text=True, timeout=30, check=True)
                report = json.loads(result.stdout)
                if not isinstance(report, dict) or not isinstance(report.get("success"), bool):
                    raise ValueError("Unexpected Vulkan presentation test result")
                detail = str(report.get("message", "Test completed."))
                if report.get("device"):
                    detail += "\nDevice: " + str(report["device"])
                frame = report.get("frame", {})
                if frame.get("swapchain_pixels_verified"):
                    detail += "\nSwapchain image readback matched the synthetic source."
                detail += "\n\nThis submits one test frame to a hidden window; visible screen pixels are not verified. The core Vulkan bridge remains experimental."
                self.vulkan_results.put((report["success"], detail))
            except (OSError, subprocess.SubprocessError, ValueError, TypeError) as exc:
                self.vulkan_results.put((False, f"Vulkan presentation test could not finish: {exc}"))
        threading.Thread(target=worker, daemon=True).start()
        self.after(100, self.poll_vulkan)

    def poll_vulkan(self):
        try:
            success, detail = self.vulkan_results.get_nowait()
        except queue.Empty:
            self.after(100, self.poll_vulkan)
            return
        self.vulkan_busy = False
        self.vulkan_status.set("Vulkan check completed." if success else "Vulkan check failed.")
        if success:
            messagebox.showinfo("Vulkan device check", detail, parent=self)
        else:
            messagebox.showerror("Vulkan device check failed", detail, parent=self)

    def show_page(self, page):
        if page == "input" and not self.input_ready:
            self.input_setup()
        self.current_page = page
        self.pages[page].tkraise()
        for key, button in self.nav_buttons.items():
            prefix = "CompactNav" if self.sidebar_collapsed else "Nav"
            button.configure(style=f"{prefix}Selected.TButton" if key == page else f"{prefix}.TButton")

    def toggle_sidebar(self):
        """Switch navigation width without rebuilding pages or changing selection."""
        self.hide_nav_tooltip()
        self.sidebar_collapsed = not self.sidebar_collapsed
        collapsed = self.sidebar_collapsed
        self.sidebar.configure(width=64 if collapsed else 202)
        self.sidebar_toggle.configure(text="›" if collapsed else "‹")
        for widget in (self.sidebar_brand, self.sidebar_footer, *self.sidebar_sections):
            if collapsed:
                widget.grid_remove()
            else:
                widget.grid()
        for key, button in self.nav_buttons.items():
            button.configure(text=self.nav_labels[key][1 if collapsed else 0], width=2 if collapsed else 18)
        self.show_page(self.current_page)

    def show_nav_tooltip(self, page, widget):
        """Show full names on hover and keyboard focus in compact mode."""
        if not self.sidebar_collapsed:
            return
        self._show_sidebar_tooltip(self.nav_labels[page][0], widget)

    def show_sidebar_toggle_tooltip(self, event):
        self._show_sidebar_tooltip("Expand sidebar" if self.sidebar_collapsed else "Collapse sidebar", event.widget)

    def _show_sidebar_tooltip(self, text, widget):
        self.hide_nav_tooltip()
        tip = tk.Toplevel(self)
        tip.withdraw()
        tip.overrideredirect(True)
        label = tk.Label(tip, text=text, bg=COLORS["surface"],
                         fg=COLORS["text"], padx=10, pady=6, relief="solid", borderwidth=1)
        label.pack()
        tip.update_idletasks()
        x = min(widget.winfo_rootx() + widget.winfo_width() + 8,
                max(0, self.winfo_screenwidth() - tip.winfo_reqwidth()))
        y = min(widget.winfo_rooty(), max(0, self.winfo_screenheight() - tip.winfo_reqheight()))
        tip.geometry(f"+{max(0, x)}+{max(0, y)}")
        tip.deiconify()
        self.nav_tooltip = tip

    def hide_nav_tooltip(self, event=None):
        if self.nav_tooltip is not None:
            self.nav_tooltip.destroy()
            self.nav_tooltip = None

    def change_system(self):
        self.system_note.set(CONSOLE_NOTES.get(self.system.get(), ""))
        self.refresh_cores()
        self.refresh_setup()

    def refresh_setup(self):
        system = self.system.get()
        note = NOTES.get(system, "No managed setup layout yet. Core requirements vary.")
        paths = DIRECTORIES.get(system, ())
        if paths:
            note += "\nFolders under system: " + ", ".join(paths)
        self.setup_note.set(note)
        self.setup_list.delete(0, "end")
        self.setup_detail.set("Select a file to see its purpose.")
        available = slots_for(system)
        if not available:
            self.setup_list.insert("end", "No individual managed file slots for this system.")
        for slot in available:
            try:
                path = safe_destination(data_dir(), slot.relative_path)
                state = "Present (unverified)" if path.is_file() else "Not added"
            except (OSError, ValueError):
                state = "Path unavailable"
            self.setup_list.insert("end", f"{slot.name}  ·  {state}")

    def show_setup_detail(self, _event=None):
        selected = self.setup_list.curselection()
        slots = slots_for(self.system.get())
        if selected and selected[0] < len(slots):
            slot = slots[selected[0]]
            self.setup_detail.set(slot.explanation + " Destination: " + slot.relative_path)
        else:
            self.setup_detail.set("Select a file to see its purpose.")

    def prepare_setup(self):
        system = self.system.get()
        try:
            if system not in DIRECTORIES:
                raise ValueError("No documented managed layout is available for this system yet.")
            prepare_directories(data_dir(), system)
            self.refresh_setup()
            self.setup_status.set("Folders prepared in " + str(system_root(data_dir())))
        except (OSError, ValueError) as exc:
            messagebox.showerror("Could not prepare folders", str(exc), parent=self)

    def open_system_folder(self):
        try:
            folder = system_root(data_dir())
            folder.mkdir(parents=True, exist_ok=True)
            self.open_external(str(folder))
        except OSError as exc:
            messagebox.showerror("Could not open system folder", str(exc), parent=self)

    def open_ps3_page(self):
        try:
            self.open_external('https://www.playstation.com/en-us/support/hardware/ps3/system-software/')
        except OSError as exc:
            messagebox.showerror('Could not open PS3 update page', str(exc), parent=self)

    @staticmethod
    def open_external(target):
        if sys.platform == 'win32':
            os.startfile(target)
            return
        env = os.environ.copy()
        if getattr(sys, 'frozen', False) and sys.platform.startswith('linux'):
            if 'LD_LIBRARY_PATH_ORIG' in env:
                env['LD_LIBRARY_PATH'] = env['LD_LIBRARY_PATH_ORIG']
            else:
                env.pop('LD_LIBRARY_PATH', None)
        subprocess.Popen(['open' if sys.platform == 'darwin' else 'xdg-open', target], env=env)

    def import_setup_file(self):
        if self.setup_busy:
            self.setup_status.set('A file import is already running.')
            return
        selection = self.setup_list.curselection()
        available = slots_for(self.system.get())
        if not selection or selection[0] >= len(available):
            self.setup_status.set('Select a system file from the list first.')
            return
        slot = available[selection[0]]
        path = filedialog.askopenfilename(parent=self, title='Choose ' + slot.name)
        if not path:
            return
        self.setup_busy = True
        self.setup_status.set('Copying ' + slot.name + '…')

        def worker():
            try:
                result = import_file(data_dir(), slot, Path(path))
                self.setup_results.put(('ok', slot.name, str(result)))
            except (OSError, ValueError) as exc:
                self.setup_results.put(('error', slot.name, str(exc)))
        threading.Thread(target=worker, daemon=True).start()
        self.after(100, self.poll_setup_import)

    def poll_setup_import(self):
        try:
            status, name, detail = self.setup_results.get_nowait()
        except queue.Empty:
            self.after(100, self.poll_setup_import)
            return
        self.setup_busy = False
        self.refresh_setup()
        if status == 'ok':
            self.setup_status.set(name + ' copied. File format is not full compatibility verification.')
        else:
            self.setup_status.set('Import failed; the existing file was not replaced.')
            messagebox.showerror('Could not import ' + name, detail, parent=self)

    def save_performance(self):
        self.config_data['performance'] = {key: variable.get() for key, variable in self.performance_vars.items()}
        if self.persist():
            self.performance_status.set('Saved. Changes apply to the next game launch.')

    def reset_performance(self):
        for key, variable in self.performance_vars.items():
            variable.set(PERFORMANCE_DEFAULTS[key])
        self.save_performance()

    def refresh_cores(self):
        system = self.system.get()
        selected = self.config_data["active_cores"].get(system)
        self.core_list.delete(0, "end")
        for profile in self.config_data["core_profiles"].get(system, []):
            marker = "●  " if profile["core"] == selected else "     "
            self.core_list.insert("end", marker + Path(profile["core"]).name + "   —   " + profile["core"])
        self.core_status.set("Active: " + (Path(selected).name if selected else "No core selected"))

    def add_core(self):
        core = filedialog.askopenfilename(parent=self, title="Choose an installed libretro core", filetypes=[("Core libraries", "*.so *.dll *.dylib"), ("All files", "*")])
        if not core:
            return
        if not Path(core).is_file():
            messagebox.showerror("Could not add core", "Core file does not exist.", parent=self)
            return
        system = self.system.get()
        profiles = self.config_data["core_profiles"].setdefault(system, [])
        if any(profile["core"] == core for profile in profiles):
            self.core_status.set("This core is already in the list.")
            return
        profiles.append({"core": core})
        if self.persist():
            self.refresh_cores()
            self.core_status.set("Core added. Select it and choose Use selected.")

    def select_core(self):
        selection = self.core_list.curselection()
        if not selection:
            self.core_status.set("Select a core first.")
            return
        system = self.system.get()
        profile = self.config_data["core_profiles"][system][selection[0]]
        if not Path(profile["core"]).is_file():
            messagebox.showerror("Core unavailable", "The selected core file no longer exists.", parent=self)
            return
        self.config_data["active_cores"][system] = profile["core"]
        if self.persist():
            self.refresh_cores()

    def clear_core(self):
        self.config_data["active_cores"].pop(self.system.get(), None)
        if self.persist():
            self.refresh_cores()

    def remove_core(self):
        selection = self.core_list.curselection()
        if not selection:
            self.core_status.set("Select a core first.")
            return
        system = self.system.get()
        removed = self.config_data["core_profiles"][system].pop(selection[0])
        if self.config_data["active_cores"].get(system) == removed["core"]:
            self.config_data["active_cores"].pop(system)
        if self.persist():
            self.refresh_cores()

    def persist(self):
        try:
            save_config(self.config_data)
            return True
        except OSError as exc:
            messagebox.showerror("Could not save", str(exc), parent=self)
            return False

    def add_folder(self):
        folder = filedialog.askdirectory(parent=self, title="Choose a folder for " + self.system.get())
        if not folder:
            return
        self.start_scan([{"path": folder, "system": self.system.get()}], remember=True)

    def add_game(self):
        system = self.system.get()
        path = filedialog.askopenfilename(parent=self, title="Choose a game for " + system,
                                          filetypes=[("Recognized game files", " ".join([*("*" + suffix for suffix in SYSTEMS[system]), *(["eboot.bin", "EBOOT.BIN"] if system.startswith("PlayStation") else []), *(["AppxManifest.xml", "MicrosoftGame.config"] if system == "Xbox One" else [])])), ("All files", "*")])
        if not path:
            return
        file = Path(path).absolute()
        if not file.is_file() or not is_game_file(file, system):
            messagebox.showerror("Unsupported game", "Choose an existing game file recognized for this system. For extensionless Xbox 360 packages, select All files.", parent=self)
            return
        if any(game["path"] == str(file) and game["system"] == system for game in self.config_data["games"]):
            self.status.set("This game is already in the library.")
            return
        self.config_data["games"].append({"name": game_name(file, system), "system": system, "path": str(file)})
        if self.persist():
            self.refresh()
            self.status.set("Game added to your library.")

    def refresh_folders(self):
        folders = list(self.config_data["folders"])
        if not folders:
            self.status.set("No remembered folders yet. Add a game folder first.")
            return
        self.start_scan(folders, remember=False)

    def manage_folders(self):
        window = tk.Toplevel(self)
        window.title("Remembered game folders")
        window.geometry("650x300")
        ttk.Label(window, text="Removing a folder here stops future refreshes; games already in the library remain.", wraplength=620).pack(padx=10, pady=10)
        listing = tk.Listbox(window)
        listing.pack(fill="both", expand=True, padx=10)

        def redraw():
            listing.delete(0, "end")
            for folder in self.config_data["folders"]:
                listing.insert("end", f'{folder["system"]}: {folder["path"]}')

        def forget():
            selected = listing.curselection()
            if selected:
                self.config_data["folders"].pop(selected[0])
                if self.persist():
                    redraw()
        ttk.Button(window, text="Forget selected folder", command=forget).pack(pady=10)
        redraw()

    def input_setup(self):
        page = self.input_container
        self.input_ready = True
        ttk.Label(page, text="Controller test", style="Section.TLabel").pack(anchor="w", pady=(0, 6))
        device_row = ttk.Frame(page)
        device_row.pack(fill="x")
        device = tk.StringVar()
        selector = ttk.Combobox(device_row, textvariable=device, state="readonly", width=28)
        selector.pack(side="left", fill="x", expand=True)
        reading = tk.StringVar(value="Loading controller support…")
        try:
            self.input_monitor = ControllerMonitor()
        except ControllerError as exc:
            reading.set(str(exc))

        def refresh_devices():
            if self.input_monitor is None:
                return
            try:
                devices = self.input_monitor.refresh()
                selector["values"] = devices
                if devices:
                    selector.current(0)
                    reading.set("Press buttons or move sticks to test.")
                else:
                    device.set("")
                    reading.set("No controllers detected. Connect one and refresh.")
            except ControllerError as exc:
                reading.set(str(exc))

        ttk.Button(device_row, text="Refresh devices", command=refresh_devices).pack(side="left", padx=(8, 0))
        ttk.Label(page, textvariable=reading, style="Muted.TLabel", wraplength=560, justify="left").pack(anchor="w", pady=(6, 10))
        refresh_devices()
        ttk.Label(page, text="Keyboard & mouse test", style="Section.TLabel").pack(anchor="w", pady=(0, 5))
        test = ttk.Entry(page)
        test.pack(fill="x")
        key_reading = tk.StringVar(value="Click the field and press a key or mouse button.")
        ttk.Label(page, textvariable=key_reading, style="Muted.TLabel").pack(anchor="w", pady=(4, 10))
        test.bind("<KeyPress>", lambda event: key_reading.set(f"Key: {event.keysym}"))
        test.bind("<ButtonPress>", lambda event: key_reading.set(f"Mouse button: {event.num}"))
        try:
            bindings = normalize_input_bindings(self.config_data.get("input_bindings", {}))
        except ValueError as exc:
            messagebox.showerror("Input configuration error", str(exc), parent=self)
            bindings = normalize_input_bindings()

        key_by_scancode = {code: name for name, code in SDL_SCANCODES.items()}
        key_choices = list(SDL_SCANCODES)
        keyboard_vars = {}
        keyboard_frame = ttk.LabelFrame(page, text="Keyboard bindings", padding=8)
        keyboard_frame.pack(fill="x", pady=(12, 8))
        ttk.Label(page, text="Wii Dolphin: GameCube mode is available in Performance. Arrows control the main stick; separate D-pad and right-stick bindings are listed below.", style="Muted.TLabel", wraplength=520).pack(anchor="w", before=keyboard_frame, pady=(0, 4))
        ttk.Button(page, text="Brawl keyboard guide…", command=self.show_brawl_keyboard_guide).pack(anchor="w", before=keyboard_frame, pady=(0, 4))
        for row, (button_id, label) in enumerate(KEYBOARD_BUTTON_NAMES.items()):
            ttk.Label(keyboard_frame, text=label).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=2)
            key_name = key_by_scancode.get(bindings["keyboard"][button_id], "")
            if not key_name:
                key_name = f'Scancode {bindings["keyboard"][button_id]}'
            values = key_choices if key_name in key_choices else [key_name, *key_choices]
            variable = tk.StringVar(value=key_name)
            keyboard_vars[button_id] = variable
            ttk.Combobox(keyboard_frame, textvariable=variable, values=values,
                         state="readonly", width=18).grid(row=row, column=1, sticky="w", pady=2)

        controller_frame = ttk.LabelFrame(page, text="Controller bindings", padding=8)
        controller_frame.pack(fill="x", pady=(0, 8))
        ttk.Label(
            controller_frame,
            text="Use the button numbers shown above. D-pad hats and standard stick axes are detected automatically; -1 leaves a button unmapped.",
            style="Muted.TLabel",
            wraplength=520,
        ).grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 6))
        controller_vars = {}
        controller_map = bindings["controller"]["btn"]
        for row, (button_id, label) in enumerate(GamepadInput.libretro_button_names().items(), start=1):
            ttk.Label(controller_frame, text=label).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=2)
            variable = tk.StringVar(value=str(controller_map.get(button_id, -1)))
            controller_vars[button_id] = variable
            ttk.Spinbox(controller_frame, textvariable=variable, from_=-1, to=127,
                        increment=1, width=6).grid(row=row, column=1, sticky="w", pady=2)

        binding_status = tk.StringVar(value="Changes apply to the next game launch.")
        ttk.Label(page, textvariable=binding_status, style="Muted.TLabel", wraplength=560).pack(anchor="w", pady=(0, 6))

        def selected_scancode(name):
            if name in SDL_SCANCODES:
                return SDL_SCANCODES[name]
            if name.startswith("Scancode "):
                return int(name.removeprefix("Scancode "))
            raise ValueError(f"Unknown keyboard key: {name}")

        def save_bindings():
            try:
                keyboard = {
                    str(button_id): selected_scancode(variable.get())
                    for button_id, variable in keyboard_vars.items()
                }
                controller = {
                    str(button_id): int(variable.get())
                    for button_id, variable in controller_vars.items()
                }
                normalized = normalize_input_bindings({
                    "keyboard": keyboard,
                    "controller": {"btn": controller},
                })
            except (KeyError, ValueError) as exc:
                messagebox.showerror("Invalid input binding", str(exc), parent=self)
                return

            self.config_data["input_bindings"] = {
                "keyboard": {str(key): value for key, value in normalized["keyboard"].items()},
                "controller": {
                    "btn": {str(key): value for key, value in normalized["controller"]["btn"].items()},
                    "axis_btn": {
                        str(key): list(value)
                        for key, value in normalized["controller"]["axis_btn"].items()
                    },
                    "analog": {
                        str(key): list(value)
                        for key, value in normalized["controller"]["analog"].items()
                    },
                },
            }
            if self.persist():
                binding_status.set("Input bindings saved. They apply to the next game launch.")

        def reset_bindings():
            for button_id, variable in keyboard_vars.items():
                variable.set(key_by_scancode[DEFAULT_KEYBOARD_MAP[button_id]])
            for button_id, variable in controller_vars.items():
                variable.set(str(DEFAULT_BTN_MAP.get(button_id, -1)))
            save_bindings()

        binding_buttons = ttk.Frame(page)
        binding_buttons.pack(fill="x")
        ttk.Button(binding_buttons, text="Save bindings", style="Accent.TButton",
                   command=save_bindings).pack(side="left")
        ttk.Button(binding_buttons, text="Restore defaults",
                   command=reset_bindings).pack(side="left", padx=(8, 0))

        def poll():
            if self.input_monitor and selector.current() >= 0:
                reading.set(self.input_monitor.read(selector.current()))
            self.input_timer = self.after(100, poll)
        poll()

    def start_scan(self, folders, remember):
        if self.scan_cancel is not None:
            self.status.set("A scan is already running.")
            return
        cancel = self.scan_cancel = threading.Event()
        self.status.set("Scanning game folders…")

        def worker():
            try:
                found = []
                for folder in folders:
                    found.extend(scan_folder(folder["path"], folder["system"], cancel))
                if cancel.is_set():
                    raise ScanCancelled()
                self.scan_results.put(("ok", found, folders if remember else []))
            except ScanCancelled:
                self.scan_results.put(("cancelled", None, None))
            except (OSError, ValueError) as exc:
                self.scan_results.put(("error", str(exc), None))

        threading.Thread(target=worker, daemon=True).start()
        self.after(100, self.poll_scan)

    def poll_scan(self):
        try:
            result, payload, folders = self.scan_results.get_nowait()
        except queue.Empty:
            self.after(100, self.poll_scan)
            return
        cancelled = self.scan_cancel.is_set()
        self.scan_cancel = None
        if result == "cancelled" or cancelled:
            self.status.set("Scan cancelled; the library was not changed.")
        elif result == "error":
            self.status.set("Scan failed; the library was not changed.")
            messagebox.showerror("Scan failed", payload, parent=self)
        else:
            existing = {(g["system"], g["path"]) for g in self.config_data["games"]}
            new = []
            for game in payload:
                key = (game["system"], game["path"])
                if key not in existing:
                    new.append(game)
                    existing.add(key)
            self.config_data["games"].extend(new)
            for folder in folders:
                if folder not in self.config_data["folders"]:
                    self.config_data["folders"].append(folder)
            if self.persist():
                self.refresh()
                self.status.set(f"Scan finished: added {len(new)} games.")

    def cancel_scan(self):
        if self.scan_cancel is not None:
            self.scan_cancel.set()
            self.status.set("Cancelling scan…")

    def refresh(self):
        previous = self.tree.selection()
        previous_values = self.tree.item(previous[0], 'values') if previous else ()
        self.tree.delete(*self.tree.get_children())
        for card in self.cards.values():
            card.destroy()
        self.cards.clear()
        query = self.search.get().strip().casefold()
        for index, game in enumerate(self.config_data["games"]):
            if self.favorites_only.get() and not game.get("favorite", False):
                continue
            if query and query not in " ".join((game["name"], game["system"], game["path"])).casefold():
                continue
            title = ("★  " if game.get("favorite", False) else "") + game["name"]
            self.tree.insert("", "end", iid=str(index), text=title, values=(game["system"], game["path"]))
            self.cards[index] = GameCard(self.card_frame, title, game["system"],
                                         lambda i=index: self.select_card(i), self.launch, COLORS)
            self.bind_card_scroll(self.cards[index])
            if previous_values and tuple(previous_values) == (game["system"], game["path"]):
                self.tree.selection_set(str(index))
        if self.cards:
            self.empty_library.grid_forget()
        else:
            self.empty_library.grid(row=0, column=0, sticky="w", padx=16, pady=24)
        self.layout_cards()
        self.update_card_selection()

    def resize_library_header(self, event):
        if event.widget is not self:
            return
        narrow = event.width < 950
        compact = event.width < 740
        short = getattr(event, "height", self.winfo_height()) < 510
        self.content.configure(padding=(16, 12) if short else (32, 28))
        if short:
            self.library_subtitle.pack_forget()
            self.library_selected_panel.pack_forget()
        else:
            if not self.library_subtitle.winfo_manager():
                self.library_subtitle.pack(anchor="w", pady=(4, 18), before=self.library_tools)
            if not self.library_selected_panel.winfo_manager():
                self.library_selected_panel.pack(side="bottom", fill="x", pady=(10, 0), before=self.library_area)
        self.library_heading.set("Library" if narrow else "Your games, together.")
        self.library_subtitle.configure(wraplength=max(180, event.width - 265))
        self.selected_detail_label.configure(wraplength=max(160, event.width - 300))
        self.library_status_label.configure(wraplength=max(160, event.width - 265))
        self.folder_system_label.configure(text="System" if compact else "System for new folder")
        for widget in (self.refresh_library_button, self.favorites_check, self.view_toggle_button, self.game_options_button):
            if compact:
                widget.pack_forget()
            elif not widget.winfo_manager():
                widget.pack(side="left" if widget in (self.favorites_check, self.view_toggle_button, self.game_options_button) else "right")
        self.library_system.configure(width=14 if compact else 19)
        if event.width < 740:
            self.add_folder_button.pack_forget()
        elif not self.add_folder_button.winfo_manager():
            self.add_folder_button.pack(side="right")
        if narrow:
            self.cancel_scan_button.pack_forget()
        elif not self.cancel_scan_button.winfo_manager():
            self.cancel_scan_button.pack(side="right")

    def bind_card_scroll(self, widget):
        widget.bind("<MouseWheel>", self.scroll_cards)
        widget.bind("<Button-4>", self.scroll_cards)
        widget.bind("<Button-5>", self.scroll_cards)

    def scroll_cards(self, event):
        if getattr(event, "num", None) == 4:
            direction = -1
        elif getattr(event, "num", None) == 5:
            direction = 1
        else:
            direction = -1 if getattr(event, "delta", 0) > 0 else 1
        self.card_canvas.yview_scroll(direction, "units")
        return "break"

    def toggle_library_view(self):
        if self.library_view.get() == "cards":
            self.card_canvas.pack_forget()
            self.card_scroll.pack_forget()
            self.library_table.pack(fill="both", expand=True)
            self.library_view.set("list")
        else:
            self.library_table.pack_forget()
            self.card_scroll.pack(side="right", fill="y")
            self.card_canvas.pack(side="left", fill="both", expand=True)
            self.library_view.set("cards")
            self.layout_cards()

    def layout_cards(self, event=None):
        width = event.width if event is not None else self.card_canvas.winfo_width()
        if width < 2:
            return
        self.card_canvas.itemconfigure(self.card_window, width=width)
        columns = min(12, max(1, width // 235))
        for column in range(12):
            self.card_frame.columnconfigure(column, weight=1 if column < columns else 0, uniform="games" if column < columns else "")
        for offset, card in enumerate(self.cards.values()):
            card.grid(row=offset // columns, column=offset % columns, sticky="ew", padx=(0, 12), pady=(0, 12))

    def select_card(self, index):
        self.tree.selection_set(str(index))
        self.update_card_selection()

    def update_card_selection(self):
        selected = self.tree.selection()
        for index, card in self.cards.items():
            card.set_selected(bool(selected and selected[0] == str(index)))
        if not selected:
            self.selected_title.set("Select a game")
            self.selected_detail.set("Choose a card to see its system and selected core.")
            return
        index = int(selected[0])
        if not 0 <= index < len(self.config_data["games"]):
            return
        game = self.config_data["games"][index]
        core = self.config_data.get("active_cores", {}).get(game["system"])
        core_label = Path(core).name if core else "No core selected"
        if core and not Path(core).is_file():
            core_label += " (file missing)"
        self.selected_title.set(game["name"])
        self.selected_detail.set(f"{game['system']} · {core_label}. Check compatibility before playing.")

    def selected(self):
        selection = self.tree.selection()
        return int(selection[0]) if selection else None

    def prepare_3ds_homebrew_audio(self):
        index = self.selected()
        if index is None or self.config_data["games"][index]["system"] != "Nintendo 3DS":
            self.status.set("Select a Nintendo 3DS homebrew game first.")
            return
        game = self.config_data["games"][index]
        if not messagebox.askyesno(
            "Optional 3DS homebrew audio",
            "Close the game first. Some 3DS homebrew using Azahar's high-level "
            "audio emulation checks for a DSP file on its virtual SD card. "
            "Create a zero-filled placeholder for this game?\n\n"
            "This is not console firmware, does not provide low-level DSP "
            "emulation, and may not help every title. Existing files are never replaced.",
            parent=self,
        ):
            return
        try:
            create_homebrew_audio_marker(data_dir(), game["path"])
        except (OSError, ValueError) as exc:
            messagebox.showerror("Could not prepare 3DS audio", str(exc), parent=self)
            return
        self.status.set("3DS homebrew audio placeholder created. Relaunch the game to test.")

    def show_brawl_keyboard_guide(self):
        messagebox.showinfo('Brawl: default keyboard controls',
            'Move: arrow keys. Up can jump if tap-jump is enabled in Brawl.\n'
            'Jump: S or A.  Attack / select: Z.  Special / cancel: X.\n'
            'Shield: Left Shift or E.  Grab: W.  Pause: Enter.\n'
            'C-stick smash: I / K / J / L = up / down / left / right.\n'
            'Taunts (D-pad): T / G / F / H = up / down / left / right.\n\n'
            'Special moves: X alone or arrow + X; some characters can hold X to charge.\n'
            'Smash charge: tap a direction with Z, keep holding Z, then release.\n'
            'Hold Left Ctrl with an arrow for a gentler stick tilt.\n'
            'Dodge: tap a direction while shielding; shield in the air for an air dodge.\n\n'
            'These are defaults. Custom bindings and Brawl’s own control options can change them.', parent=self)

    def import_selected_wii_sd(self):
        if self.setup_busy:
            self.status.set('A file import is already running.')
            return
        index = self.selected()
        if index is None or self.config_data['games'][index]['system'] != 'Wii':
            self.status.set('Select a Wii game first.')
            return
        game = self.config_data['games'][index]['path']
        try:
            existing = wii_sd_path(data_dir(), game)
        except (OSError, ValueError) as exc:
            messagebox.showerror('Could not locate Wii SD image', str(exc), parent=self)
            return
        if existing.exists() or existing.is_symlink():
            if messagebox.askyesno('Wii SD image already exists',
                f'This game already has an SD image:\n\n{existing}\n\n'
                'Close the game before backing up or editing the image. Open its folder?', parent=self):
                try:
                    self.open_external(str(existing.parent))
                except OSError as exc:
                    messagebox.showerror('Could not open Wii SD folder', str(exc), parent=self)
            return
        choice = messagebox.askyesnocancel('Wii SD setup',
            'Close the game first.\n\nYes: create a new SD image from the selected homebrew folder (requires mtools).\n\nNo: import a prepared SD image.\n\nExisting images are never replaced.', parent=self)
        if choice is None:
            return
        path = None if choice else filedialog.askopenfilename(parent=self, title='Choose a prepared Wii SD image')
        if not choice and not path:
            return
        self.setup_busy = True
        self.status.set('Preparing Wii SD image…')
        def worker():
            try:
                result = create_homebrew_sd(data_dir(), game) if choice else import_wii_sd(data_dir(), game, path)
                self.setup_results.put(('ok', str(result)))
            except (OSError, ValueError) as exc:
                self.setup_results.put(('error', str(exc)))
        threading.Thread(target=worker, daemon=True).start()
        self.after(100, self.poll_wii_sd_import)

    def poll_wii_sd_import(self):
        try:
            status, detail = self.setup_results.get_nowait()
        except queue.Empty:
            self.after(100, self.poll_wii_sd_import)
            return
        self.setup_busy = False
        if status == 'ok':
            self.status.set('Wii SD image is ready. Game compatibility is not guaranteed.')
            if messagebox.askyesno('Wii SD image ready',
                f'The image was saved at:\n\n{detail}\n\n'
                'Close the game before backing up or editing it. Open its folder?', parent=self):
                try:
                    self.open_external(str(Path(detail).parent))
                except OSError as exc:
                    messagebox.showerror('Could not open Wii SD folder', str(exc), parent=self)
        else:
            self.status.set('Wii SD import failed; existing images were not replaced.')
            messagebox.showerror('Could not import Wii SD image', detail, parent=self)

    def remove(self):
        index = self.selected()
        if index is None:
            self.status.set("Select a game first.")
            return
        self.config_data["games"].pop(index)
        if self.persist():
            self.refresh()
            self.status.set("Game removed from the library. Its file was not deleted.")

    def inspect_selected(self):
        if self.inspect_busy:
            self.status.set("A game inspection is already running.")
            return
        index = self.selected()
        if index is None:
            self.status.set("Select a game first.")
            return
        game = self.config_data["games"][index]
        if game["system"] not in {"PlayStation 5", "Xbox One"}:
            messagebox.showinfo("Inspect game", "Inspection is currently available for PlayStation 5 and Xbox One entries.", parent=self)
            return
        self.inspect_busy = True
        self.status.set("Inspecting selected file…")

        def worker():
            try:
                detail = inspect_game(game["system"], game["path"])
                self.inspect_results.put((True, "Game inspection", detail))
            except (OSError, ValueError) as exc:
                self.inspect_results.put((False, "Inspection failed", str(exc)))

        threading.Thread(target=worker, daemon=True).start()
        self.inspect_timer = self.after(100, self.poll_inspection)

    def poll_inspection(self):
        try:
            success, title, detail = self.inspect_results.get_nowait()
        except queue.Empty:
            self.inspect_timer = self.after(100, self.poll_inspection)
            return
        self.inspect_busy = False
        self.inspect_timer = None
        self.status.set("Inspection finished." if success else "Inspection failed.")
        if success:
            messagebox.showinfo(title, detail, parent=self)
        else:
            messagebox.showerror(title, detail, parent=self)

    def game_options(self):
        index = self.selected()
        if index is None:
            self.status.set("Select a game first.")
            return
        game = self.config_data["games"][index]
        window = tk.Toplevel(self)
        window.title("Game options")
        window.geometry("620x300")
        window.transient(self)
        frame = ttk.Frame(window, padding=18)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=game["name"], style="Section.TLabel", wraplength=560).pack(anchor="w")
        ttk.Label(frame, text=game["system"], style="Muted.TLabel").pack(anchor="w", pady=(3, 14))
        favorite = tk.BooleanVar(value=game.get("favorite", False))
        ttk.Checkbutton(frame, text="Add to favorites", variable=favorite).pack(anchor="w", pady=(0, 14))
        def save():
            game["favorite"] = favorite.get()
            if self.persist():
                self.refresh()
                self.status.set("Game options saved.")
                window.destroy()

        ttk.Button(frame, text="Save options", style="Accent.TButton", command=save).pack(anchor="w", pady=(14, 0))

    def launch(self):
        if getattr(self, "save_job_busy", False):
            self.status.set("Wait for the save copy operation to finish before launching a game.")
            return
        index = self.selected()
        if index is None:
            self.status.set("Select a game first.")
            return
        game = self.config_data["games"][index]
        try:
            system = game["system"]
            if system in LIBRARY_ONLY:
                raise ValueError(CONSOLE_NOTES[system])
            selected = self.config_data["active_cores"].get(system)
            profiles = self.config_data["core_profiles"].get(system, [])
            profile = next((item for item in profiles if item["core"] == selected), None)
            if not profile:
                raise ValueError("Choose a core for this system in the Cores section first.")
            if not Path(profile["core"]).is_file() or not Path(game["path"]).is_file():
                raise ValueError("The game or selected core file no longer exists.")
            if getattr(sys, "frozen", False):
                args = [sys.executable, "--host", "--core", profile["core"], "--game", game["path"]]
            else:
                args = [sys.executable, "-m", "emulator_frontend.libretro_host", "--core", profile["core"], "--game", game["path"]]
            args += ['--settings', json.dumps(self.config_data['performance'])]
            args += ['--bindings', json.dumps(self.config_data.get('input_bindings', {}))]
            args += ['--system', system]
            log_dir = data_dir() / "logs"
            log_dir.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", prefix="launch-", suffix=".log", dir=log_dir, delete=False) as log:
                self.last_log = Path(log.name)
                log.write(f"Savepoint launch: {datetime.now().astimezone().isoformat()}\nGame: {game['name']}\nSystem: {game['system']}\nArguments: {args!r}\n\n")
                log.flush()
                env = os.environ.copy()
                if system == 'Xbox 360':
                    env['SAVEPOINT_EXPERIMENTAL_VULKAN'] = '1'
                    log.write('Experimental Vulkan bridge enabled for Xbox 360.\n')
                    log.flush()
                local_lib = data_dir() / "lib"
                if local_lib.is_dir() and sys.platform.startswith("linux"):
                    env["LD_LIBRARY_PATH"] = str(local_lib) + os.pathsep + env.get("LD_LIBRARY_PATH", "")
                process = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT,
                                           cwd=Path(__file__).resolve().parent.parent, env=env)
            if hasattr(self, "active_game_processes"):
                self.active_game_processes = [p for p in self.active_game_processes if p.poll() is None]
                self.active_game_processes.append(process)
            self.status.set("Started " + game["name"] + ". View the launch log under Diagnostics.")
            log_path = self.last_log
            self.after(1000, lambda: self.check_process(process, game["name"], log_path))
        except (OSError, ValueError) as exc:
            messagebox.showerror("Could not launch game", str(exc), parent=self)

    def check_process(self, process, name, log_path):
        code = process.poll()
        if code is None:
            self.after(1000, lambda: self.check_process(process, name, log_path))
            return
        try:
            with log_path.open("a", encoding="utf-8") as log:
                log.write(f"\nProcess exit code: {code}\n")
        except OSError:
            pass
        # A core may report a child-process failure and request normal shutdown,
        # leaving the host with exit code zero (for example shadPS4 on Windows).
        detail = launch_failure_detail(log_path)
        if detail:
            outcome = 'could not start' if code else 'closed with a core message'
            self.status.set(f"{name} {outcome}: {detail} See Diagnostics for the launch log.")
        else:
            self.status.set(f"{name} exited with code {code}. See Diagnostics for the launch log.")

    def _start_save_job(self, operation, source, destination):
        if self.save_job_busy:
            self.status.set("A save copy operation is already running.")
            return
        try:
            if Path(destination).resolve().is_relative_to((data_dir() / "saves").resolve()):
                messagebox.showerror("Choose another destination", "Choose a folder outside Savepoint's live saves directory.", parent=self)
                return
        except OSError as exc:
            messagebox.showerror("Cannot use destination", str(exc), parent=self)
            return
        self.save_job_busy = True
        self.status.set("Copying save data in the background…")
        def work():
            try:
                result = operation(source, destination)
                self.save_job_results.put((True, str(result)))
            except Exception as exc:
                self.save_job_results.put((False, str(exc)))
        threading.Thread(target=work, daemon=True).start()
        self.save_job_timer = self.after(100, self._poll_save_job)

    def _poll_save_job(self):
        self.save_job_timer = None
        try:
            success, detail = self.save_job_results.get_nowait()
        except queue.Empty:
            self.save_job_timer = self.after(100, self._poll_save_job)
            return
        self.save_job_busy = False
        if success:
            self.status.set("Save copy completed.")
            messagebox.showinfo("Save copy completed", f"Saved to:\n{detail}\n\nRecovery creates a separate folder; it does not install files over a live save.", parent=self)
        else:
            self.status.set("Save copy failed. An incomplete folder may remain in the destination.")
            messagebox.showerror("Save copy failed", detail + "\n\nAny incomplete folder is marked INCOMPLETE and must not be used for recovery.", parent=self)

    def _save_copy_ready(self):
        if self.save_job_busy:
            self.status.set("A save copy operation is already running.")
            return False
        if any(process.poll() is None for process in self.active_game_processes):
            messagebox.showinfo("Close running games", "Close all games launched from this Savepoint window before copying save data.", parent=self)
            return False
        return messagebox.askokcancel("Close games before copying", "Close the game in every Savepoint window and other emulator before copying. Savepoint cannot detect other programs. A running game can change its files during copying.", parent=self)

    def backup_selected_saves(self):
        index = self.selected()
        if index is None:
            messagebox.showinfo("Back up saves", "Select a game in Library first.", parent=self)
            return
        try:
            source = game_save_directory(data_dir(), self.config_data["games"][index].get("path", ""))
            if not source.is_dir():
                messagebox.showinfo("Back up saves", "No save folder exists for this game yet.", parent=self)
                return
        except (OSError, ValueError) as exc:
            messagebox.showerror("Cannot back up saves", str(exc), parent=self)
            return
        if not self._save_copy_ready():
            return
        destination = filedialog.askdirectory(parent=self, title="Choose where to create a new save backup")
        if destination:
            self._start_save_job(create_backup, source, Path(destination))

    def recover_save_backup(self):
        if not self._save_copy_ready():
            return
        source = filedialog.askdirectory(parent=self, title="Select a Savepoint backup folder")
        if not source:
            return
        destination = filedialog.askdirectory(parent=self, title="Choose where to create recovered files")
        if destination:
            self._start_save_job(recover_backup, Path(source), Path(destination))

    def open_selected_3ds_texture_folder(self):
        index = self.selected()
        if index is None or self.config_data['games'][index].get('system') != 'Nintendo 3DS':
            messagebox.showinfo('3DS textures', 'Select a Nintendo 3DS game in Library first.', parent=self)
            return
        try:
            save = game_save_directory(data_dir(), self.config_data['games'][index].get('path', ''))
            folder = save / 'Azahar' / 'load' / 'textures'
            if not folder.resolve().is_relative_to(save.resolve()):
                raise ValueError('The texture folder points outside this game’s data folder.')
            folder.mkdir(parents=True, exist_ok=True)
            self.open_external(str(folder))
        except (OSError, ValueError) as exc:
            messagebox.showerror('Could not open 3DS texture folder', str(exc), parent=self)

    def open_selected_save_folder(self):
        index = self.selected()
        if index is None:
            messagebox.showinfo("Save folder", "Select a game in Library first.", parent=self)
            return
        try:
            folder = game_save_directory(data_dir(), self.config_data["games"][index].get("path", ""))
            if not folder.is_dir():
                messagebox.showinfo("Save folder", "No save folder exists for this game yet. "
                                    "It may be created when a compatible core launches the game.", parent=self)
                return
            self.open_external(str(folder))
        except (OSError, ValueError) as exc:
            messagebox.showerror("Could not open save folder", str(exc), parent=self)

    def show_selected_diagnostics(self):
        index = self.selected()
        game = self.config_data["games"][index] if index is not None else None
        summary = selected_game_diagnostics(game, self.config_data.get("active_cores", {}), self.last_log)
        messagebox.showinfo("Game diagnostics", summary, parent=self)

    def show_log(self):
        if self.last_log is None:
            messagebox.showinfo("Launch log", f"No game launched this session. Saved logs are in:\n{data_dir() / 'logs'}", parent=self)
            return
        try:
            with self.last_log.open("r", encoding="utf-8", errors="replace") as file:
                content = file.read(2_000_000)
        except OSError as exc:
            messagebox.showerror("Could not read log", str(exc), parent=self)
            return
        window = tk.Toplevel(self)
        window.title("Latest launch log")
        window.geometry("760x520")
        ttk.Label(window, text=f"{self.last_log}\nLogs may include game and computer details. Review before sharing.", wraplength=720).pack(anchor="w", padx=12, pady=10)
        text = tk.Text(
            window, wrap="none", bg=COLORS["surface"], fg=COLORS["text"],
            insertbackground=COLORS["accent"], selectbackground=COLORS["selected"],
            selectforeground=COLORS["accent"], relief="flat", borderwidth=0,
            font=("TkFixedFont", 10),
        )
        scroll = ttk.Scrollbar(window, orient="vertical", command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        text.pack(fill="both", expand=True, padx=(12, 0), pady=(0, 12))
        text.insert("1.0", content)
        text.configure(state="disabled")


def main():
    App().mainloop()

if __name__ == "__main__":
    main()
