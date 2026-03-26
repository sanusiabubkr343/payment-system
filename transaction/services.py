from decimal import Decimal
from django.db import transaction as db_transaction
from django.utils import timezone
import uuid
import logging

from account.models import Ledger, Wallet, User
from provider.factory import ProviderFactory
from .models import Transaction, TransactionLog, FeeConfiguration
from .dto import InwardTransferDTO, IntraTransferDTO, InterTransferDTO

logger = logging.getLogger(__name__)


class TransactionService:
    """Main service handling all transaction logic"""

    @staticmethod
    def calculate_fee(amount, transaction_type):
        """Calculate fee based on configuration"""
        try:
            fee_config = FeeConfiguration.objects.filter(
                transaction_type=transaction_type,
                is_active=True
            ).order_by('priority').first()

            if not fee_config:
                return Decimal('0.00')

            if fee_config.fee_type == 'FIXED':
                fee = fee_config.fee_value
            else:  # PERCENTAGE
                fee = amount * (fee_config.fee_value / Decimal('100'))

                # Apply min/max constraints
                if fee_config.min_fee and fee < fee_config.min_fee:
                    fee = fee_config.min_fee
                if fee_config.max_fee and fee > fee_config.max_fee:
                    fee = fee_config.max_fee

            return fee

        except Exception as e:
            logger.error(f"Fee calculation failed: {str(e)}")
            return Decimal('0.00')

    @staticmethod
    def create_transaction(data):
        """Create transaction record"""
        reference = f"TXN_{uuid.uuid4().hex[:12].upper()}"

        # Calculate fee
        fee = TransactionService.calculate_fee(
            data['amount'],
            data['transaction_type']
        )

        transaction = Transaction.objects.create(
            reference=reference,
            transaction_type=data['transaction_type'],
            amount=data['amount'],
            currency=data.get('currency', 'NGN'),
            fee=fee,
            total_amount=data['amount'] + fee,
            sender_user=data.get('sender_user'),
            sender_wallet=data.get('sender_wallet'),
            sender_account_details=data.get('sender_account_details'),
            recipient_user=data.get('recipient_user'),
            recipient_wallet=data.get('recipient_wallet'),
            recipient_account_details=data.get('recipient_account_details'),
            provider=data.get('provider', 'INTERNAL'),
            narration=data.get('narration', ''),
            metadata=data.get('metadata', {}),
            status='PENDING'
        )

        # Create initial log
        TransactionLog.objects.create(
            transaction=transaction,
            status='PENDING',
            message='Transaction created'
        )

        return transaction

    @staticmethod
    @db_transaction.atomic
    def process_inward_transfer(dto: InwardTransferDTO):
        """
        Process inward transfer using DTO
        Flow: External -> Our Ledger -> User Wallet
        """
        # Determine recipient
        if dto.recipient_email:
            recipient = User.objects.get(email=dto.recipient_email)
            recipient_wallet = recipient.wallet
        else:
            raise ValueError("Recipient email is required for inward transfer")

        transaction_data = {
            'amount': dto.amount,
            'currency': dto.currency,
            'recipient_user': recipient,
            'recipient_wallet': recipient_wallet,
            'recipient_account_details': {
                'account_name': recipient.get_full_name() or recipient.username,
                'account_number': recipient.phone_number,
                'bank_name': 'Internal'
            },
            'sender_account_details': dto.sender_account_details,
            'narration': dto.narration,
            'transaction_type': 'INWARD'
        }

        transaction = TransactionService.create_transaction(transaction_data)

        try:
            # External provider call (ideally background job, but keeping flow for now)
            provider = ProviderFactory.get_active_provider('INWARD', dto.amount)
            
            success, provider_ref, provider_response = provider.process_payment({
                'amount': transaction.total_amount,
                'currency': transaction.currency,
                'recipient_details': transaction.recipient_account_details,
                'reference': transaction.reference
            })

            if not success:
                raise Exception(f"Provider payment failed: {provider_response}")

            transaction.provider = provider.name
            transaction.provider_reference = provider_ref
            transaction.provider_response = provider_response
            transaction.status = 'PROCESSING'
            transaction.save()

            # Accounting
            main_ledger = Ledger.objects.get(code='MAIN_ASSET')
            main_ledger.debit(
                amount=transaction.total_amount,
                transaction_id=transaction.reference,
                description=f"Inward transfer from {dto.sender_account_details.get('account_name', 'External')}"
            )

            recipient_wallet.credit(transaction.amount, transaction.reference)

            liability_ledger = Ledger.objects.get(code='CUSTOMER_DEPOSITS')
            liability_ledger.credit(
                amount=transaction.amount,
                transaction_id=transaction.reference,
                description=f"Customer deposit for {recipient.email}"
            )

            transaction.status = 'SUCCESS'
            transaction.completed_at = timezone.now()
            transaction.save()

            TransactionLog.objects.create(
                transaction=transaction,
                status='SUCCESS',
                message=f"Inward transfer completed via {provider.name}"
            )
            return transaction

        except Exception as e:
            logger.error(f"Inward transfer failed: {str(e)}")
            transaction.status = 'FAILED'
            transaction.save()
            TransactionLog.objects.create(
                transaction=transaction,
                status='FAILED',
                message=str(e)
            )
            raise

    @staticmethod
    @db_transaction.atomic
    def process_intra_transfer(dto: IntraTransferDTO):
        """
        Process intra transfer using DTO
        """
        sender_wallet = Wallet.objects.get(id=dto.sender_wallet_id)
        recipient = User.objects.get(email=dto.recipient_email)
        recipient_wallet = recipient.wallet

        transaction_data = {
            'amount': dto.amount,
            'currency': dto.currency,
            'sender_user': sender_wallet.user,
            'sender_wallet': sender_wallet,
            'recipient_user': recipient,
            'recipient_wallet': recipient_wallet,
            'narration': dto.narration,
            'metadata': dto.metadata,
            'transaction_type': 'INTRA'
        }

        transaction = TransactionService.create_transaction(transaction_data)

        try:
            if sender_wallet.balance < transaction.total_amount:
                raise ValueError(f"Insufficient balance. Required: {transaction.total_amount}")

            sender_wallet.debit(transaction.total_amount, transaction.reference)

            holding_ledger = Ledger.objects.get(code='TRANSIT_ACCOUNT')
            holding_ledger.credit(
                amount=transaction.total_amount,
                transaction_id=transaction.reference,
                description=f"Received from {sender_wallet.user.email} for intra transfer"
            )

            holding_ledger.debit(
                amount=transaction.amount,
                transaction_id=transaction.reference,
                description=f"Releasing to {recipient.email}"
            )

            recipient_wallet.credit(transaction.amount, transaction.reference)

            if transaction.fee > 0:
                revenue_ledger = Ledger.objects.get(code='FEE_REVENUE')
                revenue_ledger.credit(
                    amount=transaction.fee,
                    transaction_id=transaction.reference,
                    description=f"Transaction fee for intra transfer {transaction.reference}"
                )

            transaction.status = 'SUCCESS'
            transaction.completed_at = timezone.now()
            transaction.save()

            TransactionLog.objects.create(
                transaction=transaction,
                status='SUCCESS',
                message="Intra transfer completed successfully"
            )
            return transaction

        except Exception as e:
            logger.error(f"Intra transfer failed: {str(e)}")
            transaction.status = 'FAILED'
            transaction.save()
            TransactionLog.objects.create(
                transaction=transaction,
                status='FAILED',
                message=str(e)
            )
            raise

    @staticmethod
    @db_transaction.atomic
    def process_inter_transfer(dto: InterTransferDTO):
        """
        Process inter transfer using DTO
        """
        sender_wallet = Wallet.objects.get(id=dto.sender_wallet_id)

        transaction_data = {
            'amount': dto.amount,
            'currency': dto.currency,
            'sender_user': sender_wallet.user,
            'sender_wallet': sender_wallet,
            'recipient_account_details': dto.recipient_account_details,
            'narration': dto.narration,
            'metadata': dto.metadata,
            'transaction_type': 'INTER'
        }

        transaction = TransactionService.create_transaction(transaction_data)

        try:
            if sender_wallet.balance < transaction.total_amount:
                raise ValueError(f"Insufficient balance. Required: {transaction.total_amount}")

            sender_wallet.debit(transaction.total_amount, transaction.reference)

            transit_ledger = Ledger.objects.get(code='TRANSIT_ACCOUNT')
            transit_ledger.credit(
                amount=transaction.total_amount,
                transaction_id=transaction.reference,
                description=f"Received from {sender_wallet.user.email} for inter transfer"
            )

            # Provider logic (could be moved to background job)
            provider = ProviderFactory.get_active_provider('INTER', dto.amount)
            
            success, provider_ref, provider_response = provider.process_payment({
                'amount': transaction.amount,
                'currency': transaction.currency,
                'recipient_details': dto.recipient_account_details,
                'reference': transaction.reference
            })

            if not success:
                sender_wallet.credit(transaction.total_amount, transaction.reference)
                transit_ledger.debit(transaction.total_amount, transaction.reference, "Reversal due to failed transfer")
                raise Exception(f"Provider transfer failed: {provider_response}")

            transaction.provider = provider.name
            transaction.provider_reference = provider_ref
            transaction.provider_response = provider_response

            transit_ledger.debit(
                amount=transaction.amount,
                transaction_id=transaction.reference,
                description=f"Sent to external account via {provider.name}"
            )

            if transaction.fee > 0:
                revenue_ledger = Ledger.objects.get(code='FEE_REVENUE')
                revenue_ledger.credit(
                    amount=transaction.fee,
                    transaction_id=transaction.reference,
                    description=f"Transaction fee for inter transfer"
                )

            transaction.status = 'SUCCESS'
            transaction.completed_at = timezone.now()
            transaction.save()

            TransactionLog.objects.create(
                transaction=transaction,
                status='SUCCESS',
                message=f"Inter transfer completed via {provider.name}"
            )
            return transaction

        except Exception as e:
            logger.error(f"Inter transfer failed: {str(e)}")
            transaction.status = 'FAILED'
            transaction.save()
            TransactionLog.objects.create(
                transaction=transaction,
                status='FAILED',
                message=str(e)
            )
            raise