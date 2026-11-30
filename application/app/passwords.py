"""The rule every new password follows; existing passwords stay valid (ADR 0037)."""

MIN_LENGTH = 8
MAX_LENGTH = 128
DIGITS = "0123456789"

RULE = (
    "Le mot de passe doit compter au moins 8 caractères, dont un chiffre, une majuscule et un "
    "caractère spécial."
)
TOO_LONG = f"Le mot de passe ne doit pas dépasser {MAX_LENGTH} caractères."
MISMATCH = "Les deux mots de passe ne correspondent pas."
HELP = "Au moins 8 caractères, dont un chiffre, une majuscule et un caractère spécial."


def errors(password, confirmation):
    """The messages refusing a new password and its confirmation; never trimmed nor normalized"""
    found = []
    if len(password) > MAX_LENGTH:
        found.append(TOO_LONG)
    elif not _follows_rule(password):
        found.append(RULE)
    if password != confirmation:
        found.append(MISMATCH)
    return found


def _follows_rule(password):
    return (
        len(password) >= MIN_LENGTH
        and any(char in DIGITS for char in password)
        and any(char.isupper() for char in password)
        and any(_is_special(char) for char in password)
    )


def _is_special(char):
    return not char.isalpha() and char not in DIGITS and not char.isspace()
