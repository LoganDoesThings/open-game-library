"""A small native desktop interface for the game library."""
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import subprocess
import queue
import threading
import shutil
import tempfile
from datetime import datetime
from pathlib import Path
from .core import SYSTEMS, ScanCancelled, build_command, command_for_game, data_dir, discover_emulator, load_config, machine_info, parse_command, recommendation, retroarch_command, save_config, scan_folder
from .controllers import ControllerError, ControllerMonitor


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Open Game Library")
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.geometry("1060x720")
        self.minsize(800, 560)
        try:
            self.config_data = load_config()
        except ValueError as exc:
            messagebox.showerror("Configuration error", str(exc), parent=self)
            self.destroy()
            return
        self.system = tk.StringVar(value=list(SYSTEMS)[0])
        self.command = tk.StringVar()
        self.status = tk.StringVar(value="Choose a system, configure its emulator, then add a game folder.")
        self.scan_cancel = None
        self.scan_results = queue.Queue()
        self.last_log = None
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
        super().destroy()

    def _build(self):
        self.configure(bg="#f5f5f7")
        menu = tk.Menu(self)
        diagnostics = tk.Menu(menu, tearoff=False)
        diagnostics.add_command(label="View latest launch log", command=self.show_log)
        menu.add_cascade(label="Diagnostics", menu=diagnostics)
        self.configure(menu=menu)
        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("TFrame", background="#f5f5f7")
        style.configure("Card.TFrame", background="#ffffff")
        style.configure("TLabel", background="#f5f5f7", foreground="#1d1d1f", font=("TkDefaultFont", 10))
        style.configure("Muted.TLabel", foreground="#6e6e73")
        style.configure("Heading.TLabel", font=("TkDefaultFont", 23, "bold"))
        style.configure("Section.TLabel", font=("TkDefaultFont", 13, "bold"))
        style.configure("TButton", padding=(12, 8), background="#e9e9ed", borderwidth=0, foreground="#1d1d1f")
        style.map("TButton", background=[("active", "#dbdbe0"), ("disabled", "#eeeeef")])
        style.configure("Accent.TButton", background="#1677e8", foreground="white", padding=(18, 9))
        style.map("Accent.TButton", background=[("active", "#0868cf")], foreground=[("disabled", "#dddddd")])
        style.configure("Treeview", background="white", fieldbackground="white", foreground="#1d1d1f", rowheight=38, borderwidth=0, font=("TkDefaultFont", 10))
        style.configure("Treeview.Heading", background="#f0f0f3", foreground="#6e6e73", padding=(8, 8), font=("TkDefaultFont", 9, "bold"), relief="flat")
        style.map("Treeview", background=[("selected", "#dcecff")], foreground=[("selected", "#155fac")])
        style.configure("TEntry", padding=6, fieldbackground="white")
        style.configure("TCombobox", padding=5, fieldbackground="white")

        shell = ttk.Frame(self)
        shell.pack(fill="both", expand=True)
        sidebar = tk.Frame(shell, bg="#e9e9ed", width=198)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        tk.Label(sidebar, text="◉", bg="#e9e9ed", fg="#1677e8", font=("TkDefaultFont", 24, "bold")).pack(anchor="w", padx=22, pady=(24, 0))
        tk.Label(sidebar, text="OPEN GAME\nLIBRARY", bg="#e9e9ed", fg="#1d1d1f", justify="left", font=("TkDefaultFont", 11, "bold")).pack(anchor="w", padx=24, pady=(5, 28))
        self.nav_buttons = {}
        for key, label in (("library", "Library"), ("cores", "Cores"), ("emulators", "Advanced setup"), ("input", "Controllers"), ("computer", "This computer")):
            button = tk.Button(sidebar, text=label, anchor="w", relief="flat", borderwidth=0, padx=14, pady=10, font=("TkDefaultFont", 10, "bold"), bg="#e9e9ed", fg="#4c4c52", activebackground="#dcdce1", command=lambda page=key: self.show_page(page))
            button.pack(fill="x", padx=12, pady=2)
            self.nav_buttons[key] = button
        tk.Label(sidebar, text="YOUR GAMES.\nYOUR SPACE.", bg="#e9e9ed", fg="#88888f", justify="left", font=("TkDefaultFont", 8, "bold")).pack(side="bottom", anchor="w", padx=24, pady=24)

        content = ttk.Frame(shell, padding=(28, 24))
        content.pack(side="left", fill="both", expand=True)
        self.pages = {}
        for key in ("library", "cores", "emulators", "input", "computer"):
            page = ttk.Frame(content)
            page.grid(row=0, column=0, sticky="nsew")
            self.pages[key] = page
        content.rowconfigure(0, weight=1)
        content.columnconfigure(0, weight=1)

        page = self.pages["library"]
        top = ttk.Frame(page)
        top.pack(fill="x")
        ttk.Label(top, text="Library", style="Heading.TLabel").pack(side="left")
        ttk.Button(top, text="+  Add folder", style="Accent.TButton", command=self.add_folder).pack(side="right")
        ttk.Button(top, text="Add game", command=self.add_game).pack(side="right", padx=(0, 8))
        ttk.Label(page, text="All your games, together in one place.", style="Muted.TLabel").pack(anchor="w", pady=(4, 18))
        tools = ttk.Frame(page)
        tools.pack(fill="x", pady=(0, 12))
        ttk.Label(tools, text="System for new folder", style="Muted.TLabel").pack(side="left")
        self.library_system = ttk.Combobox(tools, textvariable=self.system, values=list(SYSTEMS), state="readonly", width=19)
        self.library_system.pack(side="left", padx=(8, 0))
        self.library_system.bind("<<ComboboxSelected>>", lambda _: self.change_system())
        ttk.Button(tools, text="Refresh", command=self.refresh_folders).pack(side="right", padx=(6, 0))
        ttk.Button(tools, text="Cancel scan", command=self.cancel_scan).pack(side="right")
        searchrow = ttk.Frame(page)
        searchrow.pack(fill="x", pady=(0, 10))
        self.search = tk.StringVar()
        ttk.Label(searchrow, text="Search", style="Muted.TLabel").pack(side="left", padx=(0, 8))
        ttk.Entry(searchrow, textvariable=self.search).pack(side="left", fill="x", expand=True)
        self.favorites_only = tk.BooleanVar(value=False)
        ttk.Checkbutton(searchrow, text="Favorites", variable=self.favorites_only, command=self.refresh).pack(side="left", padx=(10, 0))
        self.search.trace_add("write", lambda *_: self.refresh())
        table = ttk.Frame(page, style="Card.TFrame")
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
        actions = ttk.Frame(page)
        ttk.Button(actions, text="Play selected", style="Accent.TButton", command=self.launch).pack(side="right")
        ttk.Button(actions, text="Remove", command=self.remove).pack(side="left")
        ttk.Button(actions, text="Manage folders", command=self.manage_folders).pack(side="left", padx=6)
        ttk.Button(actions, text="Game options", command=self.game_options).pack(side="left")
        ttk.Label(page, textvariable=self.status, style="Muted.TLabel", wraplength=600).pack(side="bottom", anchor="w", pady=(10, 0))
        actions.pack(side="bottom", fill="x", pady=(14, 0))
        table.pack(fill="both", expand=True)

        page = self.pages["cores"]
        ttk.Label(page, text="Cores", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(page, text="Choose a core for each system. You can switch cores anytime.", style="Muted.TLabel", wraplength=560).pack(anchor="w", pady=(4, 18))
        core_selector = ttk.Combobox(page, textvariable=self.system, values=list(SYSTEMS), state="readonly", width=28)
        core_selector.pack(anchor="w")
        core_selector.bind("<<ComboboxSelected>>", lambda _: self.change_system())
        self.core_status = tk.StringVar()
        ttk.Label(page, textvariable=self.core_status, style="Muted.TLabel", wraplength=560).pack(anchor="w", pady=(10, 8))
        core_buttons = ttk.Frame(page)
        core_buttons.pack(side="bottom", fill="x", pady=(12, 0))
        ttk.Button(core_buttons, text="Add core…", style="Accent.TButton", command=self.add_core).pack(side="left")
        ttk.Button(core_buttons, text="Use selected", command=self.select_core).pack(side="left", padx=6)
        ttk.Button(core_buttons, text="Remove", command=self.remove_core).pack(side="left")
        ttk.Button(page, text="Use system default instead", command=self.clear_core).pack(side="bottom", anchor="w", pady=(6, 0))
        ttk.Label(page, text="Prototype: cores run through an installed RetroArch. Game-specific launch commands take priority.", style="Muted.TLabel", wraplength=560).pack(side="bottom", anchor="w", pady=(8, 0))
        self.core_list = tk.Listbox(page, activestyle="none", selectmode="browse", relief="flat", highlightthickness=1, highlightbackground="#e0e0e5", bg="white", fg="#1d1d1f", selectbackground="#dcecff", selectforeground="#155fac", font=("TkDefaultFont", 10))
        self.core_list.pack(fill="both", expand=True)
        self.core_list.bind("<Double-1>", lambda _: self.select_core())

        page = self.pages["emulators"]
        ttk.Label(page, text="Advanced setup", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(page, text="Choose the app that runs games for each system.", style="Muted.TLabel").pack(anchor="w", pady=(4, 24))
        ttk.Label(page, text="System", style="Section.TLabel").pack(anchor="w", pady=(0, 8))
        selector = ttk.Combobox(page, textvariable=self.system, values=list(SYSTEMS), state="readonly", width=28)
        selector.pack(anchor="w")
        selector.bind("<<ComboboxSelected>>", lambda _: self.change_system())
        ttk.Label(page, text="Launch command", style="Section.TLabel").pack(anchor="w", pady=(24, 6))
        ttk.Label(page, text="Use {game} where the game file should be passed to the emulator.", style="Muted.TLabel", wraplength=560).pack(anchor="w", pady=(0, 8))
        ttk.Entry(page, textvariable=self.command).pack(fill="x")
        buttons = ttk.Frame(page)
        buttons.pack(fill="x", pady=(12, 0))
        ttk.Button(buttons, text="Save command", style="Accent.TButton", command=self.save_command).pack(side="left")
        ttk.Button(buttons, text="Find emulator", command=self.find_emulator).pack(side="left", padx=8)
        ttk.Button(buttons, text="Browse…", command=self.browse_emulator).pack(side="left")
        ttk.Button(page, text="Set up a RetroArch core…", command=self.setup_retroarch).pack(anchor="w", pady=(15, 0))
        ttk.Label(page, text='Example: retroarch -L "/path/to/core.so" {game}', style="Muted.TLabel", wraplength=560).pack(anchor="w", pady=(20, 0))
        ttk.Label(page, text="Emulators and cores are installed separately. Availability and compatibility vary by system.", style="Muted.TLabel", wraplength=560).pack(anchor="w", pady=(12, 0))
        ttk.Label(page, textvariable=self.status, style="Muted.TLabel", wraplength=560).pack(anchor="w", pady=(20, 0))

        page = self.pages["input"]
        ttk.Label(page, text="Controllers", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(page, text="Test your inputs and open emulator control settings.", style="Muted.TLabel").pack(anchor="w", pady=(4, 18))
        ttk.Label(page, text="System", style="Section.TLabel").pack(anchor="w", pady=(0, 5))
        selector = ttk.Combobox(page, textvariable=self.system, values=list(SYSTEMS), state="readonly", width=28)
        selector.pack(anchor="w")
        selector.bind("<<ComboboxSelected>>", lambda _: self.change_system())
        input_view = ttk.Frame(page)
        input_view.pack(fill="both", expand=True, pady=(12, 0))
        canvas = tk.Canvas(input_view, bg="#f5f5f7", highlightthickness=0)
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

        page = self.pages["computer"]
        ttk.Label(page, text="This computer", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(page, text="A starting point for your setup.", style="Muted.TLabel").pack(anchor="w", pady=(4, 24))
        info = machine_info()
        ram = f'{info["memory_bytes"] / 1024**3:.1f} GiB' if info["memory_bytes"] else "Unknown"
        for label, value in (("Operating system", info["os"]), ("Architecture", info["architecture"]), ("Processor", info["processor"]), ("CPU threads", str(info["threads"] or "Unknown")), ("Memory", ram)):
            ttk.Label(page, text=label.upper(), style="Muted.TLabel").pack(anchor="w", pady=(12, 2))
            ttk.Label(page, text=value, wraplength=560).pack(anchor="w")
        ttk.Label(page, text="RECOMMENDATION", style="Muted.TLabel").pack(anchor="w", pady=(20, 2))
        ttk.Label(page, text=recommendation(info), wraplength=560).pack(anchor="w")
        ttk.Label(page, text="This is general guidance, not a benchmark. Adjust settings in your emulator.", style="Muted.TLabel", wraplength=560).pack(anchor="w", pady=(8, 0))
        self.show_page("library")

    def show_page(self, page):
        if page == "input" and not self.input_ready:
            self.input_setup()
        self.pages[page].tkraise()
        for key, button in self.nav_buttons.items():
            button.configure(bg="#d4d4da" if key == page else "#e9e9ed", fg="#1d1d1f" if key == page else "#4c4c52")

    def change_system(self):
        self.command.set(self.config_data["commands"].get(self.system.get(), ""))
        self.refresh_cores()
        if self.input_ready:
            self.control_command.set(self.config_data["control_commands"].get(self.system.get(), ""))

    def refresh_cores(self):
        system = self.system.get()
        selected = self.config_data["active_cores"].get(system)
        self.core_list.delete(0, "end")
        for profile in self.config_data["core_profiles"].get(system, []):
            marker = "●  " if profile["core"] == selected else "     "
            self.core_list.insert("end", marker + Path(profile["core"]).name + "   —   " + profile["core"])
        self.core_status.set("Active: " + (Path(selected).name if selected else "System default (no core selected)"))

    def add_core(self):
        executable = shutil.which("retroarch")
        if not executable:
            messagebox.showinfo("RetroArch required", "For now, Savepoint uses an installed RetroArch to run cores. Select its executable.", parent=self)
            executable = filedialog.askopenfilename(parent=self, title="Choose RetroArch executable")
            if not executable:
                return
        core = filedialog.askopenfilename(parent=self, title="Choose an installed libretro core", filetypes=[("Core libraries", "*.so *.dll *.dylib"), ("All files", "*")])
        if not core:
            return
        try:
            retroarch_command(executable, core)
        except ValueError as exc:
            messagebox.showerror("Could not add core", str(exc), parent=self)
            return
        system = self.system.get()
        profiles = self.config_data["core_profiles"].setdefault(system, [])
        if any(profile["core"] == core for profile in profiles):
            self.core_status.set("This core is already in the list.")
            return
        profiles.append({"core": core, "executable": executable})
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
        try:
            retroarch_command(profile["executable"], profile["core"])
        except ValueError as exc:
            messagebox.showerror("Core unavailable", str(exc), parent=self)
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

    def save_command(self):
        self.config_data["commands"][self.system.get()] = self.command.get().strip()
        if self.persist():
            self.status.set("Emulator command saved.")

    def find_emulator(self):
        found = discover_emulator(self.system.get())
        if found:
            self.command.set(found)
            self.status.set("Emulator found. Review the command and select Save command.")
        else:
            self.status.set("No known emulator found on PATH. Browse for one or enter a command.")

    def browse_emulator(self):
        path = filedialog.askopenfilename(parent=self, title="Choose an emulator executable")
        if path:
            # Executable paths may contain spaces. Double quotes are accepted on all platforms.
            self.command.set('"' + path.replace('"', '') + '" {game}')
            self.status.set("Check whether the emulator needs additional arguments, then save.")

    def setup_retroarch(self):
        executable = shutil.which("retroarch")
        if not executable:
            messagebox.showinfo("Choose RetroArch", "Choose the RetroArch executable installed on your computer.", parent=self)
            executable = filedialog.askopenfilename(parent=self, title="Choose RetroArch executable")
            if not executable:
                return
        core = filedialog.askopenfilename(parent=self, title="Choose an installed libretro core", filetypes=[("Core libraries", "*.so *.dll *.dylib"), ("All files", "*")])
        if not core:
            return
        try:
            self.command.set(retroarch_command(executable, core))
            self.status.set("RetroArch command prepared. Check the core matches the system, then save.")
        except ValueError as exc:
            messagebox.showerror("Could not set up RetroArch", str(exc), parent=self)

    def add_folder(self):
        folder = filedialog.askdirectory(parent=self, title="Choose a folder for " + self.system.get())
        if not folder:
            return
        self.start_scan([{"path": folder, "system": self.system.get()}], remember=True)

    def add_game(self):
        system = self.system.get()
        path = filedialog.askopenfilename(parent=self, title="Choose a game for " + system,
                                          filetypes=[("Supported game files", " ".join("*" + suffix for suffix in SYSTEMS[system])), ("All files", "*")])
        if not path:
            return
        file = Path(path).absolute()
        if not file.is_file() or file.suffix.lower() not in SYSTEMS[system]:
            messagebox.showerror("Unsupported game", "Choose an existing game file with a supported extension for this system.", parent=self)
            return
        if any(game["path"] == str(file) and game["system"] == system for game in self.config_data["games"]):
            self.status.set("This game is already in the library.")
            return
        self.config_data["games"].append({"name": file.stem, "system": system, "path": str(file)})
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
        ttk.Label(page, text="Emulator control settings", style="Section.TLabel").pack(anchor="w", pady=(0, 5))
        ttk.Label(page, text="Open the emulator to change bindings and player assignments.", style="Muted.TLabel", wraplength=560).pack(anchor="w", pady=(0, 5))
        self.control_command = tk.StringVar(value=self.config_data["control_commands"].get(self.system.get(), ""))
        ttk.Entry(page, textvariable=self.control_command).pack(fill="x")
        buttons = ttk.Frame(page)
        buttons.pack(fill="x", pady=(8, 0))

        def save_setup():
            system = self.system.get()
            self.config_data["control_commands"][system] = self.control_command.get().strip()
            if self.persist():
                self.status.set(f"Input setup command saved for {system}.")
                input_status.set("Settings command saved.")

        def open_setup():
            try:
                template = self.control_command.get().strip()
                if not template:
                    raise ValueError("Enter the command that opens your emulator's settings first.")
                subprocess.Popen(parse_command(template))
            except (OSError, ValueError) as exc:
                messagebox.showerror("Could not open emulator settings", str(exc), parent=self)

        ttk.Button(buttons, text="Open emulator", style="Accent.TButton", command=open_setup).pack(side="left")
        ttk.Button(buttons, text="Save command", command=save_setup).pack(side="left", padx=8)
        input_status = tk.StringVar(value="Bindings are managed by each emulator.")
        ttk.Label(page, textvariable=input_status, style="Muted.TLabel", wraplength=560).pack(anchor="w", pady=(6, 0))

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
        self.tree.delete(*self.tree.get_children())
        query = self.search.get().strip().casefold()
        for index, game in enumerate(self.config_data["games"]):
            if self.favorites_only.get() and not game.get("favorite", False):
                continue
            if query and query not in " ".join((game["name"], game["system"], game["path"])).casefold():
                continue
            title = ("★  " if game.get("favorite", False) else "") + game["name"]
            self.tree.insert("", "end", iid=str(index), text=title, values=(game["system"], game["path"]))

    def selected(self):
        selection = self.tree.selection()
        return int(selection[0]) if selection else None

    def remove(self):
        index = self.selected()
        if index is None:
            self.status.set("Select a game first.")
            return
        self.config_data["games"].pop(index)
        if self.persist():
            self.refresh()
            self.status.set("Game removed from the library. Its file was not deleted.")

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
        ttk.Label(frame, text="Game-specific launch command").pack(anchor="w")
        ttk.Label(frame, text="Leave blank to use the selected core or system default. Include {game} as a separate argument.", style="Muted.TLabel", wraplength=560).pack(anchor="w", pady=(4, 6))
        command = tk.StringVar(value=game.get("command", ""))
        ttk.Entry(frame, textvariable=command).pack(fill="x")

        def save():
            # Validate the executable and placeholder before saving the override.
            template = command.get().strip()
            if template:
                try:
                    args = parse_command(template)
                    if args.count("{game}") != 1:
                        raise ValueError("Include {game} exactly once as a separate argument.")
                except ValueError as exc:
                    messagebox.showerror("Invalid command", str(exc), parent=window)
                    return
            game["favorite"] = favorite.get()
            game["command"] = template
            if self.persist():
                self.refresh()
                self.status.set("Game options saved.")
                window.destroy()

        ttk.Button(frame, text="Save options", style="Accent.TButton", command=save).pack(anchor="w", pady=(14, 0))

    def launch(self):
        index = self.selected()
        if index is None:
            self.status.set("Select a game first.")
            return
        game = self.config_data["games"][index]
        try:
            command = command_for_game(game, self.config_data["commands"], self.config_data["core_profiles"], self.config_data["active_cores"])
            if not command:
                raise ValueError("Select this game's system and save an emulator command first.")
            args = build_command(command, game["path"])
            if self.config_data["active_cores"].get(game["system"]) and not game.get("command", "").strip():
                args.append("--verbose")
            log_dir = data_dir() / "logs"
            log_dir.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", prefix="launch-", suffix=".log", dir=log_dir, delete=False) as log:
                self.last_log = Path(log.name)
                log.write(f"Savepoint launch: {datetime.now().astimezone().isoformat()}\nGame: {game['name']}\nSystem: {game['system']}\nArguments: {args!r}\n\n")
                log.flush()
                process = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT)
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
        self.status.set(f"{name} exited with code {code}. See Diagnostics for the launch log.")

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
        text = tk.Text(window, wrap="none")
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
