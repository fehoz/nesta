"""nesta - a JSON viewer: open or paste JSON, browse it as a collapsible tree."""
import json
import os
import re
import tkinter as tk
from tkinter import ttk, filedialog

IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def config_dir(name="nesta"):
    """Return (and create) the per-user settings directory for this app."""
    if os.name == "nt":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
    else:
        base = os.path.join(os.path.expanduser("~"), ".config")
    path = os.path.join(base, name)
    os.makedirs(path, exist_ok=True)
    return path


def child_path(parent, key):
    """Extend a JSON path like $.a[0] with an object key or list position."""
    if isinstance(key, int):
        return "%s[%d]" % (parent, key)
    if IDENT.match(key):
        return "%s.%s" % (parent, key)
    return "%s[%s]" % (parent, json.dumps(key))


def children(value):
    """(key, child) pairs for a dict or list; empty for scalars."""
    if isinstance(value, dict):
        return list(value.items())
    if isinstance(value, list):
        return list(enumerate(value))
    return []


def summary(value):
    """Short text shown in the value column."""
    if isinstance(value, dict):
        return "{%d}" % len(value)
    if isinstance(value, list):
        return "[%d]" % len(value)
    return json.dumps(value, ensure_ascii=False)


def type_name(value):
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    return {dict: "object", list: "array", str: "string"}.get(type(value), "number")


def matches(key, value, needle):
    """Case-insensitive match against a key or a scalar value."""
    needle = needle.lower()
    if needle in str(key).lower():
        return True
    return not children(value) and needle in str(summary(value)).lower()


def parse_json(text):
    """Return (value, None) or (None, 'message with line and column')."""
    try:
        return json.loads(text), None
    except ValueError as exc:
        return None, str(exc)


class Nesta:
    def __init__(self, root):
        self.root = root
        root.title("nesta")
        root.geometry("900x560")
        self.nodes = {}
        self.hits, self.hit_pos = [], -1
        self.state_file = os.path.join(config_dir(), "state.json")
        self.last_dir = self._load_dir()
        self._build()

    def _load_dir(self):
        try:
            with open(self.state_file) as fh:
                folder = json.load(fh).get("last_dir", "")
            if os.path.isdir(folder):
                return folder
        except (OSError, ValueError, AttributeError):
            pass
        return os.path.expanduser("~")

    def _save_dir(self):
        try:
            with open(self.state_file, "w") as fh:
                json.dump({"last_dir": self.last_dir}, fh)
        except OSError:
            pass

    def _build(self):
        bar = ttk.Frame(self.root, padding=4)
        bar.pack(fill="x")
        for text, cmd in (("Open...", self.open_file), ("Parse pasted", self.parse_text),
                          ("Pretty-print", self.pretty), ("Minify", self.minify),
                          ("Expand all", lambda: self.expand(True)),
                          ("Collapse all", lambda: self.expand(False))):
            ttk.Button(bar, text=text, command=cmd).pack(side="left", padx=2)
        self.query = tk.StringVar()
        find = ttk.Entry(bar, textvariable=self.query, width=22)
        find.pack(side="right")
        ttk.Label(bar, text="Search").pack(side="right", padx=4)
        find.bind("<Return>", lambda e: self.search(1))
        find.bind("<Shift-Return>", lambda e: self.search(-1))
        pane = ttk.PanedWindow(self.root, orient="horizontal")
        pane.pack(fill="both", expand=True)
        self.text = tk.Text(pane, wrap="none", undo=True, width=40)
        pane.add(self.text, weight=1)
        right = ttk.Frame(pane)
        pane.add(right, weight=2)
        self.tree = ttk.Treeview(right, columns=("value",), selectmode="browse")
        self.tree.heading("#0", text="Key")
        self.tree.heading("value", text="Value")
        self.tree.column("#0", width=240)
        self.tree.column("value", width=280)
        sb = ttk.Scrollbar(right, command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)
        self.tree.tag_configure("hit", background="#fff2a8")
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        self.path = tk.StringVar(value="Open a file or paste JSON on the left.")
        info = ttk.Frame(self.root, padding=3)
        info.pack(fill="x")
        ttk.Label(info, textvariable=self.path).pack(side="left")
        ttk.Button(info, text="Copy value", command=self.copy_value).pack(side="right")
        ttk.Button(info, text="Copy path", command=self.copy_path).pack(side="right", padx=4)
        for seq, fn in (("<Control-o>", self.open_file), ("<Control-Return>", self.parse_text),
                        ("<F3>", lambda: self.search(1)), ("<Control-f>", lambda: find.focus_set())):
            self.root.bind(seq, lambda e, f=fn: f())

    def open_file(self):
        name = filedialog.askopenfilename(initialdir=self.last_dir,
                                          filetypes=[("JSON", "*.json"), ("All files", "*.*")])
        if not name:
            return
        self.last_dir = os.path.dirname(name)
        self._save_dir()
        try:
            with open(name, encoding="utf-8") as fh:
                data = fh.read()
        except (OSError, UnicodeDecodeError) as exc:
            self.path.set("Cannot read file: %s" % exc)
            return
        self.text.delete("1.0", "end")
        self.text.insert("1.0", data)
        self.parse_text()

    def parse_text(self):
        value, err = parse_json(self.text.get("1.0", "end"))
        if err:
            self.path.set("Invalid JSON: %s" % err)
            return None
        self.tree.delete(*self.tree.get_children())
        self.nodes = {}
        self.hits, self.hit_pos = [], -1
        self._insert("", "$", value, "$")
        first = self.tree.get_children()
        if first:
            self.tree.item(first[0], open=True)
            self.tree.selection_set(first[0])
        return value

    def _insert(self, parent, key, value, path):
        iid = self.tree.insert(parent, "end", text=str(key), values=(summary(value),))
        self.nodes[iid] = (key, value, path)
        for k, v in children(value):
            self._insert(iid, k, v, child_path(path, k))

    def on_select(self, _event=None):
        sel = self.tree.selection()
        if sel:
            key, value, path = self.nodes[sel[0]]
            self.path.set("%s   (%s)" % (path, type_name(value)))

    def selected(self):
        sel = self.tree.selection()
        return self.nodes[sel[0]] if sel else None

    def _clip(self, text):
        self.root.clipboard_clear()
        self.root.clipboard_append(text)

    def copy_value(self):
        node = self.selected()
        if node:
            v = node[1]
            self._clip(v if isinstance(v, str) else json.dumps(v, indent=2, ensure_ascii=False))

    def copy_path(self):
        node = self.selected()
        if node:
            self._clip(node[2])

    def expand(self, state):
        stack = list(self.tree.get_children())
        while stack:
            iid = stack.pop()
            self.tree.item(iid, open=state)
            stack.extend(self.tree.get_children(iid))

    def search(self, step):
        needle = self.query.get()
        if not needle:
            return
        if self.hit_pos < 0 or getattr(self, "_needle", None) != needle:
            self._needle = needle
            for iid in self.hits:
                self.tree.item(iid, tags=())
            self.hits = [i for i, (k, v, _) in self.nodes.items() if matches(k, v, needle)]
            for iid in self.hits:
                self.tree.item(iid, tags=("hit",))
            self.hit_pos = -1 if step > 0 else 0
        if not self.hits:
            self.path.set("No matches for %r." % needle)
            return
        self.hit_pos = (self.hit_pos + step) % len(self.hits)
        iid = self.hits[self.hit_pos]
        parent = self.tree.parent(iid)
        while parent:
            self.tree.item(parent, open=True)
            parent = self.tree.parent(parent)
        self.tree.selection_set(iid)
        self.tree.see(iid)

    def _rewrite(self, **dump_args):
        value = self.parse_text()
        if value is not None:
            self.text.delete("1.0", "end")
            self.text.insert("1.0", json.dumps(value, ensure_ascii=False, **dump_args))

    def pretty(self):
        self._rewrite(indent=2)

    def minify(self):
        self._rewrite(separators=(",", ":"))


def main():
    root = tk.Tk()
    Nesta(root)
    root.mainloop()


if __name__ == "__main__":
    main()
