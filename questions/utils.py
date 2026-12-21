KIND_ORDER = [
    ("language", "Programming Languages", "💬"),
    ("framework", "Frameworks", "🧱"),
    ("database", "Databases", "🗄️"),
    ("tool", "Tools", "🛠️"),
    ("domain", "Domains", "🎯"),
]


def group_by_kind(categories):
    """Group Category objects into display sections in a friendly fixed order."""
    categories = list(categories)
    groups = []
    for key, label, icon in KIND_ORDER:
        items = [c for c in categories if c.kind == key]
        if items:
            groups.append({"key": key, "label": label, "icon": icon, "items": items})
    return groups
