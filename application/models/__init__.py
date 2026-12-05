from app.extensions import db
from models.contact import ContactDistance, ContactRelation, ContactRequest
from models.loan import Loan, LoanStatus
from models.notification import EmailQuota, NotificationPreference, OutgoingEmail, OutgoingStatus
from models.tool import Tool, ToolCondition, ToolPhoto
from models.user import User

# Declarative base under a plain name, for tools that load it by path (paracelsus).
Base = db.Model

__all__ = [
    "Base",
    "ContactDistance",
    "ContactRelation",
    "ContactRequest",
    "EmailQuota",
    "Loan",
    "LoanStatus",
    "NotificationPreference",
    "OutgoingEmail",
    "OutgoingStatus",
    "Tool",
    "ToolCondition",
    "ToolPhoto",
    "User",
]
