from .base import BasePaymentProvider
from decimal import Decimal
import uuid
import logging

logger = logging.getLogger(__name__)


class ProviderB(BasePaymentProvider):
    """Provider B implementation (e.g., Stripe, PayU)"""

    def process_payment(self, transaction_data):
        """Process payment through Provider B"""
        try:
            self.validate_transaction(transaction_data)

            logger.info(f"Processing payment with Provider B: {transaction_data}")

            provider_fee = self.calculate_provider_fee(transaction_data['amount'])

            reference = f"PROVB_{uuid.uuid4().hex[:12].upper()}"
            response = {
                'status': 'success',
                'reference': reference,
                'amount': float(transaction_data['amount']),
                'fee': float(provider_fee),
                'provider': 'PROVIDER_B',
                'provider_response_code': '00',
                'provider_message': 'Payment processed successfully'
            }

            return True, reference, response

        except Exception as e:
            logger.error(f"Provider B payment failed: {str(e)}")
            return False, None, {'error': str(e)}

    def verify_transaction(self, reference):
        """Verify transaction status with Provider B"""
        try:
            logger.info(f"Verifying transaction {reference} with Provider B")

            response = {
                'status': 'success',
                'reference': reference,
                'verified': True,
                'amount': 1000.00,
                'provider_response_code': '00'
            }

            return True, response

        except Exception as e:
            logger.error(f"Provider B verification failed: {str(e)}")
            return False, {'error': str(e)}

    def reverse_transaction(self, reference):
        """Reverse transaction with Provider B"""
        try:
            logger.info(f"Reversing transaction {reference} with Provider B")

            response = {
                'status': 'success',
                'reference': reference,
                'reversed': True,
                'message': 'Transaction reversed successfully'
            }

            return True, response

        except Exception as e:
            logger.error(f"Provider B reversal failed: {str(e)}")
            return False, {'error': str(e)}

    def calculate_provider_fee(self, amount):
        """Provider B charges flat 2%"""
        return amount * Decimal('0.02')