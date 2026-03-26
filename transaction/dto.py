from dataclasses import dataclass, field
from decimal import Decimal
from typing import Optional, Dict, Any

@dataclass(frozen=True)
class InwardTransferDTO:
    amount: Decimal
    currency: str = 'NGN'
    recipient_email: Optional[str] = None
    sender_account_details: Dict[str, Any] = field(default_factory=dict)
    narration: str = 'Inward transfer'

@dataclass(frozen=True)
class IntraTransferDTO:
    amount: Decimal
    sender_wallet_id: int
    recipient_email: str
    currency: str = 'NGN'
    narration: str = 'Intra transfer'
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass(frozen=True)
class InterTransferDTO:
    amount: Decimal
    sender_wallet_id: int
    recipient_account_details: Dict[str, Any]
    currency: str = 'NGN'
    narration: str = 'Inter transfer'
    metadata: Dict[str, Any] = field(default_factory=dict)
