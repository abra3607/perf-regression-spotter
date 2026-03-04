"""Fixture: SQL without LIMIT."""

def get_events(cursor):
    cursor.execute("SELECT id, name, created_at FROM events WHERE active = 1")
    return cursor.fetchall()

def get_count(cursor):
    cursor.execute("SELECT COUNT(*) FROM events")
    return cursor.fetchone()
