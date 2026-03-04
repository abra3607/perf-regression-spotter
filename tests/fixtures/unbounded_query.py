"""Fixture: unbounded query patterns."""

def get_all_users(session):
    return session.query(User).all()

def get_all_records(cursor):
    cursor.execute("SELECT * FROM events")
    return cursor.fetchall()

def get_bounded(cursor):
    cursor.execute("SELECT * FROM events LIMIT 100")
    return cursor.fetchall()
