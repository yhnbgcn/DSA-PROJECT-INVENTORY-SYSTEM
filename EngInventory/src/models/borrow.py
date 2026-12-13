from dataclasses import dataclass
from typing import Optional


@dataclass(eq=False)
class Borrow:
    loan_id: int
    item_id: str
    borrower: str
    borrowed_on: str
    due_on: str
    returned_on: Optional[str] = None
    condition: Optional[str] = None
    role: str = ""
    purpose: str = ""
