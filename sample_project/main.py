from auth import login
from database import get_user


def application():
    user = get_user(1)
    login(user)