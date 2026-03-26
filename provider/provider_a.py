from .base import BasePaymentProvider
from decimal import Decimal
import uuid
import logging

logger = logging.getLogger(__name__)


class ProviderA(BasePaymentProvider):
    """Provider A implementation (e.g., Paystack, Flutterwave)"""

    def process_payment(self, transaction_data):
        """Process payment through Provider A"""
        try:
            self.validate_transaction(transaction_data)

            # Simulate API call to Provider A
            # In real implementation, this would make HTTP requests
            logger.info(f"Processing payment with Provider A: {transaction_data}")

            # Calculate provider fee
            provider_fee = self.calculate_provider_fee(transaction_data['amount'])

            # Simulate successful response
            reference = f"PROVA_{uuid.uuid4().hex[:12].upper()}"
            response = {
                'status': 'success',
                'reference': reference,
                'amount': float(transaction_data['amount']),
                'fee': float(provider_fee),
                'provider': 'PROVIDER_A',
                'provider_response_code': '00',
                'provider_message': 'Transaction successful'
            }

            return True, reference, response

        except Exception as e:
            logger.error(f"Provider A payment failed: {str(e)}")
            return False, None, {'error': str(e)}

    def verify_transaction(self, reference):
        """Verify transaction status with Provider A"""
        try:
            # Simulate verification API call
            logger.info(f"Verifying transaction {reference} with Provider A")

            # Simulate response
            response = {
                'status': 'success',
                'reference': reference,
                'verified': True,
                'amount': 1000.00,
                'provider_response_code': '00'
            }

            return True, response

        except Exception as e:
            logger.error(f"Provider A verification failed: {str(e)}")
            return False, {'error': str(e)}

    def reverse_transaction(self, reference):
        """Reverse transaction with Provider A"""
        try:
            logger.info(f"Reversing transaction {reference} with Provider A")

            # Simulate reversal
            response = {
                'status': 'success',
                'reference': reference,
                'reversed': True,
                'message': 'Transaction reversed successfully'
            }

            return True, response

        except Exception as e:
            logger.error(f"Provider A reversal failed: {str(e)}")
            return False, {'error': str(e)}

    def calculate_provider_fee(self, amount):
        """Provider A charges 1.5% + 100 fixed"""
        percentage_fee = amount * Decimal('0.015')
        total_fee = percentage_fee + Decimal('100.00')
        return total_fee