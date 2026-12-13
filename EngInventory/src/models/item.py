from dataclasses import dataclass
from typing import Optional


@dataclass(eq=False)
class Item:
    item_id: str
    name: str
    category: str
    quantity: int
    available: int
    image_filename: Optional[str] = None
    thumbnail_filename: Optional[str] = None
    manufacturer: str = ""
    model: str = ""
    serial_number: str = ""
    condition: str = "Good"
    storage_location: str = ""
    date_acquired: str = ""
