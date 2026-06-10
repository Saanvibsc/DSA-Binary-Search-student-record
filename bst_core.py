class StudentNode:
    def __init__(self, prn, name, course, dob, city, dsa, os, stats_ml):
        self.prn = prn
        self.name = name
        self.course = course
        self.dob = dob
        self.city = city
        self.dsa = dsa
        self.os = os
        self.stats_ml = stats_ml
        self.left = None
        self.right = None

    @property
    def average(self):
        return (self.dsa + self.os + self.stats_ml) / 3

    def as_tuple(self):
        return (
            self.prn,
            self.name,
            self.course,
            self.dob,
            self.city,
            self.dsa,
            self.os,
            self.stats_ml,
            self.average,
        )


class BST:
    def __init__(self):
        self.root = None

    def insert(self, root, prn, name, course, dob, city, dsa, os, stats_ml):
        new_node = StudentNode(prn, name, course, dob, city, dsa, os, stats_ml)
        if root is None:
            return new_node

        current = root
        parent = None

        while current is not None:
            parent = current
            if prn < current.prn:
                current = current.left
            elif prn > current.prn:
                current = current.right
            else:
                current.name = name
                current.course = course
                current.dob = dob
                current.city = city
                current.dsa = dsa
                current.os = os
                current.stats_ml = stats_ml
                return root

        if prn < parent.prn:
            parent.left = new_node
        else:
            parent.right = new_node
        return root

    def search(self, root, prn):
        current = root
        while current is not None:
            if prn == current.prn:
                return current
            current = current.left if prn < current.prn else current.right
        return None

    def inorder(self, root, result):
        stack = []
        current = root
        while stack or current is not None:
            while current is not None:
                stack.append(current)
                current = current.left
            current = stack.pop()
            result.append(current.as_tuple())
            current = current.right

    def find_min(self, root):
        while root and root.left:
            root = root.left
        return root

    def delete(self, root, prn):
        parent = None
        current = root

        while current is not None and current.prn != prn:
            parent = current
            current = current.left if prn < current.prn else current.right

        if current is None:
            return root

        if current.left is not None and current.right is not None:
            successor_parent = current
            successor = current.right
            while successor.left is not None:
                successor_parent = successor
                successor = successor.left

            current.prn = successor.prn
            current.name = successor.name
            current.course = successor.course
            current.dob = successor.dob
            current.city = successor.city
            current.dsa = successor.dsa
            current.os = successor.os
            current.stats_ml = successor.stats_ml

            parent = successor_parent
            current = successor

        child = current.left if current.left is not None else current.right
        if parent is None:
            return child
        if parent.left is current:
            parent.left = child
        else:
            parent.right = child
        return root

    def height(self, root):
        if root is None:
            return 0

        height = 0
        level = [root]
        while level:
            height += 1
            next_level = []
            for node in level:
                if node.left is not None:
                    next_level.append(node.left)
                if node.right is not None:
                    next_level.append(node.right)
            level = next_level
        return height
