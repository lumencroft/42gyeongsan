from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field, ValidationError, model_validator


class ContactType(Enum):
    RADIO = "radio"
    VISUAL = "visual"
    PHYSICAL = "physical"
    TELEPATHIC = "telepathic"


class AlienContact(BaseModel):
    """One report of an alien contact."""

    contact_id: str = Field(min_length=5, max_length=15)
    timestamp: datetime
    location: str = Field(min_length=3, max_length=100)
    contact_type: ContactType
    signal_strength: float = Field(ge=0.0, le=10.0)
    duration_minutes: int = Field(ge=1, le=1440)
    witness_count: int = Field(ge=1, le=100)
    message_received: str | None = Field(default=None, max_length=500)
    is_verified: bool = False

    @model_validator(mode="after")
    def check_rules(self) -> "AlienContact":
        """Rules that look at two fields together. Fields are valid here."""
        physical = self.contact_type == ContactType.PHYSICAL
        telepathic = self.contact_type == ContactType.TELEPATHIC
        if not self.contact_id.startswith("AC"):
            raise ValueError("Contact ID must start with 'AC'")
        if physical and not self.is_verified:
            raise ValueError("Physical contact reports must be verified")
        if telepathic and self.witness_count < 3:
            raise ValueError(
                "Telepathic contact requires at least 3 witnesses"
            )
        if self.signal_strength > 7.0 and not self.message_received:
            raise ValueError("Strong signals must include a message")
        return self


def main() -> None:
    data = {
        "contact_id": "AC_2024_001",
        "timestamp": "2024-01-15T14:30:00",  # becomes a datetime
        "location": "Area 51, Nevada",
        "contact_type": "radio",  # becomes ContactType.RADIO
        "signal_strength": 8.5,
        "duration_minutes": 45,
        "witness_count": 5,
        "message_received": "Greetings from Zeta Reticuli",
    }
    print("Alien Contact Log Validation")
    print("=" * 38)
    contact = AlienContact.model_validate(data)
    print("Valid contact report:")
    print(f"ID: {contact.contact_id}")
    print(f"Type: {contact.contact_type.value}")
    print(f"Location: {contact.location}")
    print(f"Signal: {contact.signal_strength}/10")
    print(f"Duration: {contact.duration_minutes} minutes")
    print(f"Witnesses: {contact.witness_count}")
    print(f"Message: '{contact.message_received}'")

    print()
    print("=" * 38)
    print("Expected validation error:")
    try:
        # Same data, but telepathic with only one witness
        AlienContact.model_validate(
            data | {"contact_type": "telepathic", "witness_count": 1}
        )
    except ValidationError as error:
        for problem in error.errors():
            print(problem["msg"].removeprefix("Value error, "))


if __name__ == "__main__":
    main()
