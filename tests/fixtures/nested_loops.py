"""Fixture: nested iteration over collections."""

def find_common(list_a, list_b):
    common = []
    for a in list_a:
        for b in list_b:
            if a == b:
                common.append(a)
    return common
