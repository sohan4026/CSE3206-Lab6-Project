class NotificationService:
    """Sends one message through every configured channel (in-app, email...).
    `creators` are Factory Method creators, so adding SMS = one new creator."""

    def __init__(self, user_repo, notification_repo, creators):
        self.users = user_repo
        self.notifications = notification_repo
        self.creators = creators

    def notify(self, user_id, message):
        user = self.users.get_by_id(user_id)
        if not user:
            return
        for creator in self.creators:
            creator.notify(user, message)

    def list_for_user(self, user_id):
        return self.notifications.list_for_user(user_id)

    def unread_count(self, user_id):
        return self.notifications.unread_count(user_id)

    def mark_all_read(self, user_id):
        self.notifications.mark_all_read(user_id)
