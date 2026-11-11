"""Load the same two CSV fixtures for both transformations."""

import csv
import sqlite3


def database(orders_path, profiles_path):
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE orders (order_id TEXT, customer_id TEXT, amount INTEGER)")
    connection.execute("CREATE TABLE profiles (profile_id TEXT, customer_id TEXT)")
    with open(orders_path, newline="", encoding="utf-8") as handle:
        orders = list(csv.DictReader(handle))
    with open(profiles_path, newline="", encoding="utf-8") as handle:
        profiles = list(csv.DictReader(handle))
    connection.executemany("INSERT INTO orders VALUES (?, ?, ?)", [
        (row["order_id"], row["customer_id"], int(row["amount"])) for row in orders
    ])
    connection.executemany("INSERT INTO profiles VALUES (?, ?)", [
        (row["profile_id"], row["customer_id"]) for row in profiles
    ])
    return connection
