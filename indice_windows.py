"""Catálogo incremental local y controles de mantenimiento para Windows."""
from __future__ import annotations

from contextlib import closing
from datetime import datetime
import hashlib
import os
from pathlib import Path
import queue
import sqlite3
import threading
from tkinter import filedialog, messagebox, ttk


class MediaIndex:
    def __init__(self, source, directory, classify):
        self.root = Path(os.path.abspath(source))
        identity = os.path.normcase(str(self.root)).encode("utf-8")
        self.db = directory / (hashlib.sha256(identity).hexdigest() + ".sqlite3")
        self.classify = classify

    def summary(self):
        if not self.db.exists():
            return None
        with closing(sqlite3.connect(self.db)) as con:
            if not con.execute("SELECT 1 FROM sqlite_master WHERE name='history'").fetchone():
                return None
            return con.execute("SELECT created, reviewed, updated, scope, total FROM history").fetchone()

    def files(self, first=None, last=None):
        """Lee únicamente la base local. Incluso una selección vacía es definitiva."""
        sql = "SELECT path FROM media"
        params = ()
        if first is not None and last is not None:
            sql += " WHERE year BETWEEN ? AND ?"
            params = (first, last)
        with closing(sqlite3.connect(self.db)) as con:
            return [self.root / p for (p,) in con.execute(sql, params)]

    def update(self, folder=None):
        scope = self.root if folder is None else Path(os.path.abspath(folder))
        if not scope.is_relative_to(self.root):
            raise ValueError("Elige una carpeta dentro del origen seleccionado.")
        relative = scope.relative_to(self.root).as_posix()
        self.db.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.db, timeout=1)) as con, con:
            # Una transacción protege las bajas y las fechas ante un corte del NAS
            # y serializa dos actualizaciones de la misma biblioteca.
            con.execute("BEGIN IMMEDIATE")
            con.execute("CREATE TABLE IF NOT EXISTS media (key TEXT PRIMARY KEY, path TEXT NOT NULL, year INTEGER)")
            con.execute("CREATE INDEX IF NOT EXISTS media_year ON media(year)")
            con.execute("CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY, created TEXT, reviewed TEXT, updated TEXT, scope TEXT, total INTEGER)")
            previous = con.execute("SELECT created, reviewed, total FROM history WHERE id=1").fetchone()
            if relative != "." and not previous:
                raise ValueError("Primero crea el índice de toda la biblioteca.")
            query = "SELECT key, path FROM media"
            args = ()
            if relative != ".":
                # Intervalo exacto para los descendientes. Respeta nombres con % o _.
                prefix = os.path.normcase(relative).replace(os.sep, "/")
                query += " WHERE key >= ? AND key < ?"
                args = (prefix + "/", prefix + "0")
            unseen = dict(con.execute(query, args))
            added = 0
            stack = [scope]
            while stack:
                current = stack.pop()
                with os.scandir(current) as entries:
                    for entry in entries:
                        path = Path(entry.path)
                        if entry.is_dir(follow_symlinks=False):
                            # Las uniones y otros puntos de reanálisis pueden volver al origen.
                            if os.name == "nt" and entry.stat(follow_symlinks=False).st_file_attributes & 0x400:
                                continue
                            stack.append(path)
                        elif entry.is_file(follow_symlinks=False):
                            name = path.relative_to(self.root).as_posix()
                            key = os.path.normcase(name).replace(os.sep, "/")
                            old = unseen.pop(key, None)
                            if old is not None:
                                if old != name:
                                    con.execute("UPDATE media SET path=? WHERE key=?", (name, key))
                                continue
                            year = self.classify(path, self.root)
                            if year is not None:
                                con.execute("INSERT INTO media VALUES (?, ?, ?)", (key, name, year))
                                added += 1
            con.executemany("DELETE FROM media WHERE key=?", ((k,) for k in unseen))
            now = datetime.now().astimezone().isoformat(timespec="seconds")
            total = (previous[2] if previous else 0) + added - len(unseen)
            con.execute("INSERT OR REPLACE INTO history VALUES (1, ?, ?, ?, ?, ?)",
                        (previous[0] if previous else now, now if relative == "." else previous[1],
                         now, relative, total))
            return added, len(unseen)


def local_date(value):
    return datetime.fromisoformat(value).astimezone().strftime("%d/%m/%Y %H:%M:%S")


class IndexPanel(ttk.LabelFrame):
    def __init__(self, parent, source, directory, classify, lock_controls):
        super().__init__(parent, text="Índice local", padding=8)
        self.source = source
        self.directory = directory
        self.classify = classify
        self.lock_controls = lock_controls
        self.events = queue.Queue()
        self.busy = False
        self.all_button = ttk.Button(self, command=self.update_all)
        self.all_button.grid(row=0, column=0, sticky="w")
        self.folder_button = ttk.Button(self, text="Actualizar una carpeta…", command=self.choose_folder)
        self.folder_button.grid(row=0, column=1, sticky="w", padx=6)
        self.info = ttk.Label(self, wraplength=500, justify="left")
        self.info.grid(row=1, column=0, columnspan=2, sticky="w", pady=(5, 0))
        self.notice = ttk.Label(self, wraplength=500, justify="left")
        self.notice.grid(row=2, column=0, columnspan=2, sticky="w")
        self.source.trace_add("write", self.refresh)
        self.refresh()

    def catalog(self):
        raw = self.source.get().strip()
        if not raw:
            raise ValueError("Selecciona la carpeta de la biblioteca.")
        return MediaIndex(raw, self.directory, self.classify)

    def refresh(self, *unused):
        summary = None
        try:
            if self.source.get().strip():
                summary = self.catalog().summary()
            if summary:
                created, reviewed, updated, scope, total = summary
                area = "toda la biblioteca" if scope == "." else scope
                info = (f"{total} archivos · Creado el {local_date(created)}\n"
                        f"Última revisión completa: {local_date(reviewed)}\n"
                        f"Última actualización: {local_date(updated)} ({area})")
            else:
                info = "Sin índice para este origen."
        except (OSError, sqlite3.Error) as exc:
            info = f"No se ha podido leer el índice: {exc}"
        self.info.config(text=info)
        self.notice.config(text="")
        self.all_button.config(text="Actualizar índice" if summary else "Crear índice",
                               state="normal" if self.source.get().strip() and not self.busy else "disabled")
        self.folder_button.config(state="normal" if summary and not self.busy else "disabled")

    def update_all(self):
        self.run()

    def choose_folder(self):
        folder = filedialog.askdirectory(parent=self, initialdir=self.source.get(),
                                         title="Carpeta que has modificado", mustexist=True)
        if folder:
            self.run(folder)

    def run(self, folder=None):
        if self.busy:
            return
        try:
            catalog = self.catalog()
        except ValueError as exc:
            messagebox.showerror("Índice local", str(exc), parent=self)
            return
        self.busy = True
        self.lock_controls(True)
        self.refresh()
        self.notice.config(text="Revisando archivos…")
        def worker():
            try:
                added, removed = catalog.update(folder)
                self.events.put((True, f"Índice actualizado. Añadidos: {added}. Retirados: {removed}."))
            except Exception as exc:
                self.events.put((False, str(exc)))
        threading.Thread(target=worker, daemon=True).start()
        self.after(100, self.finish)

    def finish(self):
        try:
            ok, detail = self.events.get_nowait()
        except queue.Empty:
            self.after(100, self.finish)
            return
        self.busy = False
        self.lock_controls(False)
        self.refresh()
        self.notice.config(text=detail if ok else "Actualización pendiente. Se conserva la última revisión.")
        if not ok:
            messagebox.showerror("Actualización incompleta", detail, parent=self)
