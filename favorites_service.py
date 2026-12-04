
import zmq
import sqlite3

DATABASE = "favorites.db"
PORT = "tcp://*:5555"


# Create the favorites table if it doesn't exist
def initialize_database():
    conn = sqlite3.connect(DATABASE)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS favorites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            item_id TEXT NOT NULL,
            item_name TEXT NOT NULL,
            UNIQUE(user_id, item_id)
        )
    """)

    conn.commit()
    conn.close()


# Process incoming favorite request
def handle_request(request):
    conn = sqlite3.connect(DATABASE)

    action = request.get("action")
    user_id = request.get("user_id")

    try:
        if not user_id:
            return {"error": "user_id is required"}

        # Save a favorite
        if action == "add":
            conn.execute(
                """INSERT OR IGNORE INTO favorites
                   (user_id, item_id, item_name)
                   VALUES (?, ?, ?)""",
                (
                    user_id,
                    request["item_id"],
                    request["item_name"]
                )
            )
            conn.commit()

            return {"status": "success", "message": "Favorite saved"}

        # get all favorites for a specified user
        elif action == "get":
            rows = conn.execute(
                """SELECT item_id, item_name
                   FROM favorites WHERE user_id = ?""",
                (user_id,)
            ).fetchall()

            return {
                "status": "success",
                "favorites": [
                    {"item_id": row[0], "item_name": row[1]}
                    for row in rows
                ]
            }

        # Remove a favorite
        elif action == "remove":
            conn.execute(
                """DELETE FROM favorites
                   WHERE user_id = ? AND item_id = ?""",
                (user_id, request["item_id"])
            )
            conn.commit()

            return {"status": "success", "message": "Favorite removed"}

        return {"error": "Invalid action"}

    except (KeyError, sqlite3.Error) as error:
        return {"error": str(error)}

    finally:
        conn.close()


# Start a ZeroMQ server/instance
def main():
    initialize_database()

    context = zmq.Context()
    socket = context.socket(zmq.REP)
    socket.bind(PORT)

    print(f"Favorites service running on {PORT}")

    try:
        while True:
            message = socket.recv_json()
            response = handle_request(message)
            socket.send_json(response)

    except KeyboardInterrupt:
        print("Shutting down service")

    finally:
        socket.close()
        context.term()


if __name__ == "__main__":
    main()
