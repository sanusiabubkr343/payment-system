from abc import ABC, abstractmethod
from decimal import Decimal
import logging

logger = logging.getLogger(__name__)


class BasePaymentProvider(ABC):
    """Abstract base class for payment providers"""

    def __init__(self, config):
        self.config = config
        self.name = self.__class__.__name__

    @abstractmethod
    def process_payment(self, transaction_data):
        """
        Process payment through the provider
        Returns: (success, reference, response_data)
        """
        pass

    @abstractmethod
    def verify_transaction(self, reference):
        """Verify transaction status with provider"""
        pass

    @abstractmethod
    def reverse_transaction(self, reference):
        """Reverse/cancel transaction"""
        pass

    def calculate_provider_fee(self, amount):
        """Calculate provider-specific fee"""
        # Default implementation - can be overridden
        return Decimal('0.00')

    def validate_transaction(self, transaction_data):
        """Validate transaction before processing"""
        required_fields = ['amount', 'currency', 'recipient_details']
        for field in required_fields:
            if field not in transaction_data:
                raise ValueError(f"Missing required field: {field}")
        return True