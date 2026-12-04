def connect():
    return "database_connected"


def get_user(user_id):
    connect()
    return user_id