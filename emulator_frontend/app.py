"""A small native desktop interface for the game library."""
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import subprocess
from .core import SYSTEMS, build_command, load_config, machine_info, recommendation, save_config, scan_folder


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
        ttk.Button(controls, text="Remove selected", command=self.remove).pack(side="left", padx=4)
        commandbox = ttk.LabelFrame(frame, text="Emulator command for selected system", padding=8)
        commandbox.pack(fill="x", pady=10)
        ttk.Entry(commandbox, textvariable=self.command).pack(side="left", fill="x", expand=True)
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

    def add_folder(self):
        folder = filedialog.askdirectory(parent=self, title="Choose a folder for " + self.system.get())
        if not folder:
            return
        try:
            found = scan_folder(folder, self.system.get())
            existing = {(g["system"], g["path"]) for g in self.config_data["games"]}
            new = [g for g in found if (g["system"], g["path"]) not in existing]
            self.config_data["games"].extend(new)
            if self.persist():
                self.refresh()
                self.status.set(f"Added {len(new)} games for {self.system.get()}.")
        except (OSError, ValueError) as exc:
            messagebox.showerror("Scan failed", str(exc), parent=self)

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
