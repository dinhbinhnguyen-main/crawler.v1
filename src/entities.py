# src/entities.py
import uuid
import datetime
from enum import Enum
from dataclasses import dataclass, asdict, field
from typing import Any, Dict

@dataclass
class BaseEntity:
    """
    Base class for all entities, providing unique identification and timestamp management.
    """

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    created_at: str = field(default_factory=lambda: datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    updated_at: str = field(default_factory=lambda: datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    def mark_created(self) -> None:
        """
        Initializes the unique ID and sets the initial creation and update timestamps.
        """
        if not self.id:
            self.id = str(uuid.uuid4())
        
        now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.created_at = now_str
        self.updated_at = now_str

    def touch(self) -> None:
        """
        Updates the 'updated_at' timestamp to the current local time.
        """
        self.updated_at = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts the dataclass instance into a dictionary, ensuring Enum members are converted to values.
        """
        data = asdict(self)
        for key, value in data.items():
            if isinstance(value, Enum):
                data[key] = value.value
        return data
    
@dataclass
class Articles(BaseEntity):
    status: int = 0
    author_name: str = ""
    author_id: str = ""
    phone_number: str = ""
    article_url: str = ""
    article_content: str = ""
    connected: int = 0
    lead_score: int = 50
    filter_tags: str = ""
    content_hash: str = ""

@dataclass
class BlacklistPhones(BaseEntity):
    phone_number: str = ""

@dataclass
class BlacklistAuthorIds(BaseEntity):
    author_id: str = ""
