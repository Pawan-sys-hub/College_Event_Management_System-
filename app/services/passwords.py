"""
Password rules used everywhere an account password is set
(create-admin command, admin "Add organizer" form, change-password form).

Passwords are never stored or logged: only Werkzeug hashes go in the database
(User.set_password).
"""
import secrets
import string

MIN_LENGTH = 8


def password_problems(password):
    """List of what is wrong with a password ([] = strong enough).

    Rules: at least 8 characters, with a lower-case letter, an upper-case letter,
    a digit and a symbol."""
    problems = []
    if len(password or "") < MIN_LENGTH:
        problems.append(f"at least {MIN_LENGTH} characters")
    if not any(c.islower() for c in password or ""):
        problems.append("a lower-case letter")
    if not any(c.isupper() for c in password or ""):
        problems.append("an upper-case letter")
    if not any(c.isdigit() for c in password or ""):
        problems.append("a number")
    if not any(not c.isalnum() for c in password or ""):
        problems.append("a symbol such as ! @ # $")
    return problems


def strength_message(password):
    """'Password needs: a number, a symbol.' or '' when it is strong enough."""
    problems = password_problems(password)
    return ("Password needs " + ", ".join(problems) + ".") if problems else ""


def generate_password(length=14):
    """A random strong password, using the secrets module (made for passwords).
    Always contains every kind of character, then the order is shuffled."""
    symbols = "!@#$%^&*-_=+?"
    pool = string.ascii_letters + string.digits + symbols
    chars = [secrets.choice(string.ascii_lowercase), secrets.choice(string.ascii_uppercase),
             secrets.choice(string.digits), secrets.choice(symbols)]
    chars += [secrets.choice(pool) for _ in range(length - len(chars))]
    secrets.SystemRandom().shuffle(chars)
    return "".join(chars)
