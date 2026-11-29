"""Repository layer: the ONLY place that contains SQL.
Services depend on these classes, so tests can replace them with mocks."""


class UserRepository:
    def __init__(self, db):
        self.db = db

    def create(self, name, email, password_hash, role):
        return self.db.execute(
            "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
            (name, email, password_hash, role),
        )

    def get_by_id(self, user_id):
        return self.db.query_one("SELECT * FROM users WHERE id = ?", (user_id,))

    def get_by_email(self, email):
        return self.db.query_one("SELECT * FROM users WHERE email = ?", (email,))

    def count(self):
        return self.db.query_one("SELECT COUNT(*) AS n FROM users")["n"]


class EventRepository:
    def __init__(self, db):
        self.db = db

    def create(self, data):
        return self.db.execute(
            "INSERT INTO events (title, description, location, event_date, capacity,"
            " policy, status, organizer_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (data["title"], data["description"], data["location"], data["event_date"],
             data["capacity"], data["policy"], data["status"], data["organizer_id"]),
        )

    def get(self, event_id):
        return self.db.query_one(
            "SELECT e.*, u.name AS organizer_name FROM events e "
            "JOIN users u ON u.id = e.organizer_id WHERE e.id = ?",
            (event_id,),
        )

    def update(self, event_id, data):
        self.db.execute(
            "UPDATE events SET title=?, description=?, location=?, event_date=?,"
            " capacity=?, policy=? WHERE id=?",
            (data["title"], data["description"], data["location"], data["event_date"],
             data["capacity"], data["policy"], event_id),
        )

    def set_status(self, event_id, status):
        self.db.execute("UPDATE events SET status = ? WHERE id = ?", (status, event_id))

    def list_approved(self, query=None):
        sql = "SELECT * FROM events WHERE status = 'approved'"
        params = []
        if query:
            sql += " AND (title LIKE ? OR description LIKE ? OR location LIKE ?)"
            like = f"%{query}%"
            params = [like, like, like]
        sql += " ORDER BY event_date, id"
        return self.db.query_all(sql, params)

    def list_by_status(self, status):
        return self.db.query_all(
            "SELECT e.*, u.name AS organizer_name FROM events e "
            "JOIN users u ON u.id = e.organizer_id WHERE e.status = ? ORDER BY e.event_date",
            (status,),
        )

    def list_by_organizer(self, organizer_id):
        return self.db.query_all(
            "SELECT * FROM events WHERE organizer_id = ? ORDER BY event_date DESC",
            (organizer_id,),
        )

    def count_by_status(self):
        counts = {"pending": 0, "approved": 0, "cancelled": 0}
        for row in self.db.query_all("SELECT status, COUNT(*) AS n FROM events GROUP BY status"):
            counts[row["status"]] = row["n"]
        return counts


class RegistrationRepository:
    def __init__(self, db):
        self.db = db

    def create(self, event_id, user_id, status):
        return self.db.execute(
            "INSERT INTO registrations (event_id, user_id, status) VALUES (?, ?, ?)",
            (event_id, user_id, status),
        )

    def get(self, reg_id):
        return self.db.query_one("SELECT * FROM registrations WHERE id = ?", (reg_id,))

    def find(self, event_id, user_id):
        return self.db.query_one(
            "SELECT * FROM registrations WHERE event_id = ? AND user_id = ?",
            (event_id, user_id),
        )

    def count_confirmed(self, event_id):
        return self.db.query_one(
            "SELECT COUNT(*) AS n FROM registrations WHERE event_id = ? AND status = 'confirmed'",
            (event_id,),
        )["n"]

    def count_active(self):
        return self.db.query_one(
            "SELECT COUNT(*) AS n FROM registrations WHERE status != 'cancelled'"
        )["n"]

    def set_status(self, reg_id, status):
        self.db.execute("UPDATE registrations SET status = ? WHERE id = ?", (status, reg_id))

    def reactivate(self, reg_id, status):
        """Re-register after a cancellation: goes to the back of the queue."""
        self.db.execute(
            "UPDATE registrations SET status = ?, checked_in = 0,"
            " created_at = CURRENT_TIMESTAMP WHERE id = ?",
            (status, reg_id),
        )

    def set_checked_in(self, reg_id):
        self.db.execute("UPDATE registrations SET checked_in = 1 WHERE id = ?", (reg_id,))

    def first_waitlisted(self, event_id):
        return self.db.query_one(
            "SELECT * FROM registrations WHERE event_id = ? AND status = 'waitlisted'"
            " ORDER BY created_at, id LIMIT 1",
            (event_id,),
        )

    def list_for_event(self, event_id):
        return self.db.query_all(
            "SELECT r.*, u.name, u.email FROM registrations r "
            "JOIN users u ON u.id = r.user_id "
            "WHERE r.event_id = ? AND r.status != 'cancelled' "
            "ORDER BY r.status, r.created_at, r.id",
            (event_id,),
        )

    def list_for_user(self, user_id):
        return self.db.query_all(
            "SELECT r.*, e.title, e.event_date, e.location, e.status AS event_status "
            "FROM registrations r JOIN events e ON e.id = r.event_id "
            "WHERE r.user_id = ? AND r.status != 'cancelled' ORDER BY e.event_date",
            (user_id,),
        )

    def recipient_ids(self, event_id):
        rows = self.db.query_all(
            "SELECT user_id FROM registrations WHERE event_id = ?"
            " AND status IN ('confirmed', 'waitlisted')",
            (event_id,),
        )
        return [row["user_id"] for row in rows]


class NotificationRepository:
    def __init__(self, db):
        self.db = db

    def create(self, user_id, message, channel):
        return self.db.execute(
            "INSERT INTO notifications (user_id, message, channel) VALUES (?, ?, ?)",
            (user_id, message, channel),
        )

    def list_for_user(self, user_id):
        return self.db.query_all(
            "SELECT * FROM notifications WHERE user_id = ? ORDER BY id DESC", (user_id,)
        )

    def unread_count(self, user_id):
        return self.db.query_one(
            "SELECT COUNT(*) AS n FROM notifications WHERE user_id = ? AND is_read = 0",
            (user_id,),
        )["n"]

    def mark_all_read(self, user_id):
        self.db.execute("UPDATE notifications SET is_read = 1 WHERE user_id = ?", (user_id,))
