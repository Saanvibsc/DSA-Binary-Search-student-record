import tkinter as tk
from tkinter import ttk

# ------------------ BST CORE ------------------ #
class Node:
    def __init__(self, prn, name, course, dob, city, dsa, os, stats):
        self.prn = prn
        self.name = name
        self.course = course
        self.dob = dob
        self.city = city
        self.dsa = dsa
        self.os = os
        self.stats = stats
        self.left = None
        self.right = None

class BST:
    def __init__(self):
        self.root = None

    def insert(self, root, *data):
        if not root:
            return Node(*data)
        if data[0] < root.prn:
            root.left = self.insert(root.left, *data)
        elif data[0] > root.prn:
            root.right = self.insert(root.right, *data)
        else:
            root.name, root.course, root.dob, root.city, root.dsa, root.os, root.stats = data[1:]
        return root

    def search(self, root, prn):
        if not root or root.prn == prn:
            return root
        if prn < root.prn:
            return self.search(root.left, prn)
        return self.search(root.right, prn)

    def inorder(self, root, res):
        if root:
            self.inorder(root.left, res)
            res.append(root)
            self.inorder(root.right, res)

    def find_min(self, root):
        while root and root.left:
            root = root.left
        return root

    def find_max(self, root):
        while root and root.right:
            root = root.right
        return root

    def delete(self, root, prn):
        if not root:
            return root
        if prn < root.prn:
            root.left = self.delete(root.left, prn)
        elif prn > root.prn:
            root.right = self.delete(root.right, prn)
        else:
            if not root.left:
                return root.right
            if not root.right:
                return root.left
            temp = self.find_min(root.right)
            root.prn, root.name = temp.prn, temp.name
            root.right = self.delete(root.right, temp.prn)
        return root

    def height(self, root):
        if not root:
            return 0
        return 1 + max(self.height(root.left), self.height(root.right))


# ------------------ GUI ------------------ #
class App:
    def __init__(self, root):
        self.root = root
        self.root.title("BST Student Records (Single Window)")
        self.root.geometry("900x600")

        self.bst = BST()

        self.status = tk.StringVar(value="Ready")

        # Inputs
        frame = ttk.Frame(root)
        frame.pack(fill="x")

        self.prn = ttk.Entry(frame, width=10)
        self.prn.pack(side="left", padx=5)
        self.name = ttk.Entry(frame, width=10)
        self.name.pack(side="left", padx=5)

        ttk.Button(frame, text="Insert", command=self.insert).pack(side="left", padx=5)
        ttk.Button(frame, text="Search", command=self.search).pack(side="left", padx=5)
        ttk.Button(frame, text="Delete", command=self.delete).pack(side="left", padx=5)
        ttk.Button(frame, text="Display", command=self.display).pack(side="left", padx=5)
        ttk.Button(frame, text="Min", command=self.show_min).pack(side="left", padx=5)
        ttk.Button(frame, text="Max", command=self.show_max).pack(side="left", padx=5)
        ttk.Button(frame, text="Height", command=self.show_height).pack(side="left", padx=5)

        # Output
        self.output = tk.Text(root, height=25)
        self.output.pack(fill="both", expand=True)

        ttk.Label(root, textvariable=self.status).pack(fill="x")

        self.load_default()

    # ---------- UTIL ---------- #
    def log(self, text):
        self.output.delete("1.0", tk.END)
        self.output.insert(tk.END, text)
        self.status.set(text.split("\n")[0])

    def get_prn(self):
        try:
            return int(self.prn.get())
        except:
            return None

    # ---------- BST OPS ---------- #
    def insert(self):
        prn = self.get_prn()
        name = self.name.get()
        if prn is None or not name:
            self.log("Invalid input")
            return
        self.bst.root = self.bst.insert(self.bst.root, prn, name, "BSc", "-", "-", 0, 0, 0)
        self.log(f"Inserted/Updated PRN {prn}")

    def search(self):
        prn = self.get_prn()
        node = self.bst.search(self.bst.root, prn)
        if node:
            self.log(f"Found: {node.prn} - {node.name}")
        else:
            self.log("Not Found")

    def delete(self):
        prn = self.get_prn()
        self.bst.root = self.bst.delete(self.bst.root, prn)
        self.log(f"Deleted PRN {prn}")

    def display(self):
        res = []
        self.bst.inorder(self.bst.root, res)
        self.log("\n".join(f"{n.prn} - {n.name}" for n in res))

    def show_min(self):
        node = self.bst.find_min(self.bst.root)
        self.log(f"Min: {node.prn}" if node else "Empty")

    def show_max(self):
        node = self.bst.find_max(self.bst.root)
        self.log(f"Max: {node.prn}" if node else "Empty")

    def show_height(self):
        h = self.bst.height(self.bst.root)
        self.log(f"Height: {h}")

    # ---------- DATA ---------- #
    def load_default(self):
        data = [
            (50,"A"),(30,"B"),(70,"C"),(20,"D"),
            (40,"E"),(60,"F"),(80,"G")
        ]
        for prn,name in data:
            self.bst.root = self.bst.insert(self.bst.root, prn, name, "", "", "", 0,0,0)
        self.display()


# ------------------ RUN ------------------ #
root = tk.Tk()
app = App(root)
root.mainloop()