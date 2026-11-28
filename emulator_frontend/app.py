"""A small native desktop interface for the game library."""
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import subprocess
import queue
import threading
from .core import SYSTEMS, ScanCancelled, build_command, discover_emulator, load_config, machine_info, parse_command, recommendation, save_config, scan_folder
from .controllers import ControllerError, ControllerMonitor


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Open Game Library")
        self.geometry("920x650")
        self.minsize(650, 480)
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
        self._build()
        self.change_system()
        self.refresh()

    def _build(self):
        frame = ttk.Frame(self, padding=14)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Open Game Library", font=("TkDefaultFont", 20, "bold")).pack(anchor="w")
        ttk.Label(frame, text="Your games, your emulator choices.").pack(anchor="w", pady=(0, 12))
        info = machine_info()
        ram = f'{info["memory_bytes"] / 1024**3:.1f} GiB' if info["memory_bytes"] else "unknown RAM"
        hardware = ttk.LabelFrame(frame, text="This computer", padding=10)
        hardware.pack(fill="x", pady=(0, 10))
        ttk.Label(hardware, text=f'{info["os"]} · {info["architecture"]} · {info["threads"] or "?"} threads · {ram}', wraplength=850).pack(anchor="w")
        ttk.Label(hardware, text=recommendation(info), wraplength=850).pack(anchor="w", pady=(4, 0))
        controls = ttk.Frame(frame)
        controls.pack(fill="x")
        ttk.Label(controls, text="System").pack(side="left")
        selector = ttk.Combobox(controls, textvariable=self.system, values=list(SYSTEMS), state="readonly", width=22)
        selector.pack(side="left", padx=8)
        selector.bind("<<ComboboxSelected>>", lambda _: self.change_system())
        ttk.Button(controls, text="Add game folder", command=self.add_folder).pack(side="left", padx=4)
        ttk.Button(controls, text="Refresh folders", command=self.refresh_folders).pack(side="left", padx=4)
        ttk.Button(controls, text="Cancel scan", command=self.cancel_scan).pack(side="left", padx=4)
        ttk.Button(controls, text="Remove selected", command=self.remove).pack(side="left", padx=4)
        ttk.Button(frame, text="Manage remembered folders", command=self.manage_folders).pack(anchor="w", pady=(6, 0))
        ttk.Button(frame, text="Controllers and input setup", command=self.input_setup).pack(anchor="w", pady=(6, 0))
        commandbox = ttk.LabelFrame(frame, text="Emulator command for selected system", padding=8)
        commandbox.pack(fill="x", pady=10)
        ttk.Entry(commandbox, textvariable=self.command).pack(side="left", fill="x", expand=True)
        ttk.Button(commandbox, text="Find emulator", command=self.find_emulator).pack(side="left", padx=(8, 0))
        ttk.Button(commandbox, text="Browse", command=self.browse_emulator).pack(side="left", padx=(8, 0))
        ttk.Button(commandbox, text="Save command", command=self.save_command).pack(side="left", padx=(8, 0))
        ttk.Label(frame, text='Example: retroarch -L "/path/to/core.so" {game}   ·   {game} must be a separate argument', wraplength=850).pack(anchor="w")
        self.tree = ttk.Treeview(frame, columns=("system", "path"), show="tree headings", selectmode="browse")
        self.tree.heading("#0", text="Game")
        self.tree.heading("system", text="System")
        self.tree.heading("path", text="File")
        self.tree.column("#0", width=220)
        self.tree.column("system", width=140)
        self.tree.column("path", width=400)
        self.tree.pack(fill="both", expand=True, pady=10)
        self.tree.bind("<Double-1>", lambda _: self.launch())
        bottom = ttk.Frame(frame)
        bottom.pack(fill="x")
        ttk.Button(bottom, text="Play selected", command=self.launch).pack(side="right")
        ttk.Label(bottom, textvariable=self.status, wraplength=650).pack(side="left")

    def change_system(self):
        self.command.set(self.config_data["commands"].get(self.system.get(), ""))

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

    def add_folder(self):
        folder = filedialog.askdirectory(parent=self, title="Choose a folder for " + self.system.get())
        if not folder:
            return
        self.start_scan([{"path": folder, "system": self.system.get()}], remember=True)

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
        window = tk.Toplevel(self)
        window.title("Controllers and input setup")
        window.geometry("720x580")
        window.transient(self)
        system = self.system.get()
        ttk.Label(window, text=f"Input setup for {system}", font=("TkDefaultFont", 14, "bold")).pack(anchor="w", padx=12, pady=(12, 5))
        ttk.Label(window, text="Connect your controller and test its inputs here. Configure player assignments and bindings in the emulator; support varies by emulator, adapter and game.", wraplength=690).pack(anchor="w", padx=12)
        section = ttk.LabelFrame(window, text="Controller test (SDL2)", padding=8)
        section.pack(fill="x", padx=12, pady=10)
        device = tk.StringVar()
        selector = ttk.Combobox(section, textvariable=device, state="readonly")
        selector.pack(fill="x", expand=True, side="top")
        reading = tk.StringVar(value="Loading controller support…")
        ttk.Label(section, textvariable=reading, wraplength=660, justify="left").pack(anchor="w", pady=8)
        try:
            monitor = ControllerMonitor()
        except ControllerError as exc:
            monitor = None
            reading.set(str(exc))

        def refresh_devices():
            if monitor is None:
                return
            try:
                devices = monitor.refresh()
                selector["values"] = devices
                if devices:
                    selector.current(0)
                    reading.set("Press buttons or move sticks to test.")
                else:
                    device.set("")
                    reading.set("No SDL controllers detected. Connect one and refresh devices.")
            except ControllerError as exc:
                reading.set(str(exc))

        ttk.Button(section, text="Refresh devices", command=refresh_devices).pack(anchor="w")
        refresh_devices()

        keys = ttk.LabelFrame(window, text="Keyboard and mouse test", padding=8)
        keys.pack(fill="x", padx=12)
        test = ttk.Entry(keys)
        test.pack(fill="x")
        test.insert(0, "Click here, then press a key or mouse button")
        key_reading = tk.StringVar(value="Waiting for input in the field above.")
        ttk.Label(keys, textvariable=key_reading).pack(anchor="w")
        test.bind("<KeyPress>", lambda event: key_reading.set(f"Key: {event.keysym}"))
        test.bind("<ButtonPress>", lambda event: key_reading.set(f"Mouse button: {event.num}"))

        setup = ttk.LabelFrame(window, text="Open emulator controls", padding=8)
        setup.pack(fill="x", padx=12, pady=10)
        ttk.Label(setup, text="Enter the emulator's settings command for this system, then open it and configure input there.", wraplength=660).pack(anchor="w")
        command = tk.StringVar(value=self.config_data["control_commands"].get(system, ""))
        ttk.Entry(setup, textvariable=command).pack(fill="x", pady=5)
        buttons = ttk.Frame(setup)
        buttons.pack(fill="x")

        def save_setup():
            self.config_data["control_commands"][system] = command.get().strip()
            if self.persist():
                self.status.set(f"Input setup command saved for {system}.")

        def open_setup():
            try:
                template = command.get().strip()
                if not template:
                    raise ValueError("Enter the command that opens your emulator's settings first.")
                subprocess.Popen(parse_command(template))
            except (OSError, ValueError) as exc:
                messagebox.showerror("Could not open emulator settings", str(exc), parent=window)

        ttk.Button(buttons, text="Save command", command=save_setup).pack(side="left")
        ttk.Button(buttons, text="Open emulator", command=open_setup).pack(side="left", padx=8)

        timer = None
        def poll():
            nonlocal timer
            if monitor and selector.current() >= 0:
                reading.set(monitor.read(selector.current()))
            timer = window.after(100, poll)
        def close():
            if timer is not None:
                window.after_cancel(timer)
            if monitor:
                monitor.close()
            window.destroy()
        window.protocol("WM_DELETE_WINDOW", close)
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
        for index, game in enumerate(self.config_data["games"]):
            self.tree.insert("", "end", iid=str(index), text=game["name"], values=(game["system"], game["path"]))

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

    def launch(self):
        index = self.selected()
        if index is None:
            self.status.set("Select a game first.")
            return
        game = self.config_data["games"][index]
        command = self.config_data["commands"].get(game["system"], "")
        try:
            if not command:
                raise ValueError("Select this game's system and save an emulator command first.")
            subprocess.Popen(build_command(command, game["path"]))
            self.status.set("Launched " + game["name"])
        except (OSError, ValueError) as exc:
            messagebox.showerror("Could not launch game", str(exc), parent=self)


def main():
    App().mainloop()

if __name__ == "__main__":
    main()
