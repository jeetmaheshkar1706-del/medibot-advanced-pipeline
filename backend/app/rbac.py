ROLE_COLLECTIONS = {
    "doctor": ["general", "clinical", "nursing"],
    "nurse": ["general", "nursing"],
    "billing_executive": ["general", "billing"],
    "technician": ["general", "equipment"],
    "admin": ["general", "clinical", "nursing", "billing", "equipment"],
}

SQL_ROLES = {"billing_executive", "admin"}

COLLECTION_DESCRIPTION = {
    "general": "Hospital HR handbook, staff policy, code of conduct, general FAQs",
    "clinical": "Treatment protocols, drug formulary, diagnostic reference",
    "nursing": "ICU nursing procedures and infection control guidelines",
    "billing": "Insurance billing codes, claim procedures and billing FAQs",
    "equipment": "Equipment operation, calibration and maintenance manuals",
}

def allowed_collections(role: str) -> list[str]:
    return ROLE_COLLECTIONS.get(role, [])

def is_sql_allowed(role: str) -> bool:
    return role in SQL_ROLES

def restricted_collection_hint(question: str, role: str) -> str | None:
    q = question.lower()
    hints = {
        "billing": ["billing", "insurance", "claim", "claims", "icd", "amount", "approved", "reimbursement", "cashless"],
        "equipment": ["equipment", "calibration", "maintenance", "ticket", "fault", "sensor", "battery", "radiology", "monitor"],
        "clinical": ["drug", "formulary", "diagnosis", "treatment", "dosage", "clinical", "protocol"],
        "nursing": ["nursing", "icu", "infection", "patient care", "cannula"],
    }
    allowed = set(allowed_collections(role))
    for collection, words in hints.items():
        if collection not in allowed and any(w in q for w in words):
            return collection
    return None

def rbac_refusal(role: str, blocked_collection: str | None = None) -> str:
    allowed = allowed_collections(role)
    if blocked_collection:
        return (
            f"As a {role}, you do not have access to {blocked_collection} documents. "
            f"I can only answer using these collections: {', '.join(allowed)}."
        )
    return f"As a {role}, I can only answer using these collections: {', '.join(allowed)}."
