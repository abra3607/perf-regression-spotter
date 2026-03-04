"""Fixture: N+1 query pattern."""

def get_user_orders(db, user_ids):
    results = []
    for uid in user_ids:
        orders = db.query(f"SELECT * FROM orders WHERE user_id = {uid}")
        results.append(orders)
    return results
