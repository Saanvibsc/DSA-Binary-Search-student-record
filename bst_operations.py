import csv
import json
from pathlib import Path


NAMES = [
    "Aarav", "Isha", "Kabir", "Anaya", "Vivaan", "Meera", "Reyansh", "Tara", "Aditya", "Nisha",
    "Arjun", "Kavya", "Rohan", "Priya", "Dev", "Aanya", "Yash", "Neha", "Kunal", "Sneha",
    "Virat", "Pooja", "Rahul", "Tanvi", "Dhruv", "Maya", "Nikhil", "Avni", "Harsh", "Jiya",
    "Karan", "Ritika", "Manav", "Sara", "Om", "Lavanya", "Parth", "Aditi", "Samar", "Kiara",
    "Ved", "Anika", "Aryan", "Simran", "Krish", "Mitali", "Amit", "Radhika", "Varun", "Shreya",
]
COURSES = ["BBA", "BSc"]
CITIES = ["Mumbai", "Pune", "Delhi", "Bengaluru", "Chennai", "Hyderabad", "Jaipur", "Kolkata"]
BALANCED_PRNS = [
    1050, 1025, 1012, 1006, 1003, 1001, 1002, 1004, 1005, 1009,
    1007, 1008, 1010, 1011, 1018, 1015, 1013, 1014, 1016, 1017,
    1021, 1019, 1020, 1023, 1022, 1024, 1037, 1031, 1028, 1026,
    1027, 1029, 1030, 1034, 1032, 1033, 1035, 1036, 1043, 1040,
    1038, 1039, 1041, 1042, 1046, 1044, 1045, 1048, 1047, 1049,
    1075, 1062, 1056, 1053, 1051, 1052, 1054, 1055, 1059, 1057,
    1058, 1060, 1061, 1068, 1065, 1063, 1064, 1066, 1067, 1071,
    1069, 1070, 1073, 1072, 1074, 1087, 1081, 1078, 1076, 1077,
    1079, 1080, 1084, 1082, 1083, 1085, 1086, 1093, 1090, 1088,
    1089, 1091, 1092, 1096, 1094, 1095, 1098, 1097, 1099, 1100,
]


DEFAULT_STUDENTS = [
    (
        prn,
        NAMES[index % len(NAMES)],
        COURSES[index % len(COURSES)],
        f"{(index % 28) + 1:02d}-{((index + 3) % 12) + 1:02d}-{2003 + (index % 4)}",
        CITIES[index % len(CITIES)],
        55 + ((prn * 3) % 46),
        55 + ((prn * 5) % 46),
        55 + ((prn * 7) % 46),
    )
    for index, prn in enumerate(BALANCED_PRNS)
]


def find_max(root):
    while root and root.right:
        root = root.right
    return root


def find_min(root):
    while root and root.left:
        root = root.left
    return root


def range_search(root, low, high, result):
    if root is None:
        return

    stack = [root]
    while stack:
        current = stack.pop()
        if current is None:
            continue

        if current.prn < low:
            stack.append(current.right)
            continue

        if current.prn > high:
            stack.append(current.left)
            continue

        result.append(current.as_tuple())
        stack.append(current.right)
        stack.append(current.left)

    result.sort(key=lambda row: row[0])


def path_to_node(root, prn, path):
    current = root
    while current is not None:
        path.append(current.prn)
        if current.prn == prn:
            return True
        current = current.left if prn < current.prn else current.right
    return False


def load_students_from_file(path):
    raw = Path(path).read_text(encoding="utf-8-sig")
    return parse_students(raw)


def parse_students(raw):
    text = raw.strip()
    if not text:
        return [], []

    if text[0] in "[{":
        try:
            return _parse_json_students(text)
        except (json.JSONDecodeError, TypeError, ValueError):
            pass

    return _parse_csv_students(raw)


def _parse_json_students(text):
    data = json.loads(text)
    if isinstance(data, dict):
        data = data.get("students", data.get("records", []))

    students = []
    invalid = []
    for index, item in enumerate(data, start=1):
        if not isinstance(item, dict):
            invalid.append(f"JSON row {index}")
            continue
        row = [
            item.get("prn", item.get("id", item.get("student_id", ""))),
            item.get("name", ""),
            item.get("course", ""),
            item.get("dob", item.get("date_of_birth", "")),
            item.get("city", ""),
            item.get("dsa", ""),
            item.get("os", item.get("basics_of_operating_system", "")),
            item.get("stats_ml", item.get("statistics_and_machine_learning", "")),
        ]
        student = _normalise_student(row)
        if student is None:
            invalid.append(f"JSON row {index}")
        else:
            students.append(student)
    return students, invalid


def _parse_csv_students(raw):
    rows = list(csv.reader(raw.splitlines()))
    students = []
    invalid = []

    if rows and _looks_like_header(rows[0]):
        rows = rows[1:]

    for index, row in enumerate(rows, start=1):
        student = _normalise_student(row)
        if student is None:
            invalid.append(f"row {index}: {', '.join(row)}")
        else:
            students.append(student)

    return students, invalid


def _looks_like_header(row):
    lowered = [cell.strip().lower() for cell in row]
    return "prn" in lowered or "course" in lowered or "dob" in lowered or "dsa" in lowered


def _normalise_student(row):
    if len(row) < 8:
        return None

    try:
        prn = int(str(row[0]).strip())
        name = str(row[1]).strip()
        course = str(row[2]).strip()
        dob = str(row[3]).strip()
        city = str(row[4]).strip()
        dsa = float(str(row[5]).strip())
        os = float(str(row[6]).strip())
        stats_ml = float(str(row[7]).strip())
    except ValueError:
        return None

    if not name or course not in COURSES or not dob or not city:
        return None
    if not all(0 <= mark <= 100 for mark in (dsa, os, stats_ml)):
        return None
    return prn, name, course, dob, city, dsa, os, stats_ml
