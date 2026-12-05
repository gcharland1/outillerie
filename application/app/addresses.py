"""A user's structured address: its fields, its display, and the distances to their contacts
(ADR 0038)."""

import re

from sqlalchemy import delete, or_, select

from app import geocoding
from app.extensions import db
from models.contact import ContactDistance, ContactRelation
from models.user import User

FIELDS = ("civic_number", "unit", "street", "municipality", "province", "postal_code")
# The fields Nominatim searches; the unit and the postal code are not sent.
SEARCHED_FIELDS = ("civic_number", "street", "municipality", "province")
REQUIRED = {
    "civic_number": "Le numéro civique est obligatoire.",
    "street": "La rue est obligatoire.",
    "municipality": "La municipalité est obligatoire.",
}
LABELS = {
    "civic_number": "Le numéro civique",
    "unit": "L'unité",
    "street": "La rue",
    "municipality": "La municipalité",
}
MAX_LENGTHS = {field: getattr(User, field).type.length for field in LABELS}
POSTAL_CODE = re.compile(r"([A-Za-z][0-9][A-Za-z]) ?([0-9][A-Za-z][0-9])")
POSTAL_CODE_INVALID = "Le code postal doit avoir la forme A1A 1A1."
PROVINCE_INVALID = "Choisissez une province ou un territoire de la liste."
DEFAULT_PROVINCE = "QC"


def errors(values):
    """The message of each invalid field, in the order of the form"""
    messages = [message for field, message in REQUIRED.items() if not values[field]]
    messages += [
        f"{label} ne doit pas dépasser {MAX_LENGTHS[field]} caractères."
        for field, label in LABELS.items()
        if len(values[field]) > MAX_LENGTHS[field]
    ]
    if values["province"] not in geocoding.PROVINCES:
        messages.append(PROVINCE_INVALID)
    if not POSTAL_CODE.fullmatch(values["postal_code"]):
        messages.append(POSTAL_CODE_INVALID)
    return messages


def normalized_postal_code(postal_code):
    """A valid postal code in capitals, with a space in the middle"""
    match = POSTAL_CODE.fullmatch(postal_code)
    return f"{match[1]} {match[2]}".upper()


def has_structured_address(user):
    return user.civic_number is not None


def has_address(user):
    return has_structured_address(user) or user.address is not None


def same_place(user, values):
    """Whether the fields Nominatim searches did not change, so the coordinates still hold"""
    return has_structured_address(user) and all(
        getattr(user, field) == values[field] for field in SEARCHED_FIELDS
    )


def lines(user):
    """The two lines of a structured address in Canada Post's French format"""
    number = f"{user.unit}-{user.civic_number}" if user.unit else user.civic_number
    return f"{number} {user.street}", f"{user.municipality} {user.province}  {user.postal_code}"


def clear(user):
    """Removes every address of the user, text and structured; distances are left to the caller"""
    user.address = None
    for field in FIELDS:
        setattr(user, field, None)
    user.latitude = None
    user.longitude = None


def contacts_of(user_id):
    """The ids of the user's contacts, as a subquery"""
    return (
        select(ContactRelation.user_b_id)
        .where(ContactRelation.user_a_id == user_id)
        .union(select(ContactRelation.user_a_id).where(ContactRelation.user_b_id == user_id))
    )


def delete_distances(user_id):
    db.session.execute(
        delete(ContactDistance).where(
            or_(ContactDistance.user_a_id == user_id, ContactDistance.user_b_id == user_id)
        )
    )


def replace_distances(user):
    """Recomputes the distances between the user and each of their contacts with coordinates"""
    delete_distances(user.id)
    # A new statement: it also sees a contact accepted while the accounts' locks were awaited.
    contacts = db.session.scalars(
        select(User).where(User.id.in_(contacts_of(user.id)), User.latitude.is_not(None))
    ).all()
    for contact in contacts:
        meters = geocoding.distance_meters(user, contact)
        db.session.add(ContactDistance.between(user.id, contact.id, meters))


def record_distance(first_id, second_id):
    """Records the distance between two new contacts when both have coordinates"""
    first, second = db.session.scalars(
        select(User)
        .where(User.id.in_((first_id, second_id)))
        .order_by(User.id)
        .execution_options(populate_existing=True)
    ).all()
    if first.latitude is not None and second.latitude is not None:
        meters = geocoding.distance_meters(first, second)
        db.session.add(ContactDistance.between(first.id, second.id, meters))
