def login(user):
    authenticate(user)
    create_session(user)


def authenticate(user):
    validate_credentials(user)


def validate_credentials(user):
    return True


def create_session(user):
    return "session_created"