from django.db import models
from django.utils import timezone
import uuid


class Transaction(models.Model):
    """
    Main transaction model tracking all transfers
    """
    TRANSACTION_TYPES = [
        ('INWARD', 'Inward Transfer'),  # External money coming in
        ('INTRA', 'Intra Transfer'),  # Same bank transfers
        ('INTER', 'Inter Transfer'),  # Different bank transfers
        ('WITHDRAWAL', 'Withdrawal'),  # Money going out
    ]

    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PROCESSING', 'Processing'),
        ('SUCCESS', 'Success'),
        ('FAILED', 'Failed'),
        ('REVERSED', 'Reversed'),
    ]

    PROVIDER_CHOICES = [
        ('PROVIDER_A', 'Provider A'),
        ('PROVIDER_B', 'Provider B'),
        ('INTERNAL', 'Internal'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reference = models.CharField(max_length=100, unique=True, db_index=True)
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')

    # Amount details
    amount = models.DecimalField(max_digits=20, decimal_places=2)
    currency = models.CharField(max_length=3, default='NGN')
    fee = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    total_amount = models.DecimalField(max_digits=20, decimal_places=2)  # amount + fee

    # Parties involved
    sender_user = models.ForeignKey('accounts.User', on_delete=models.PROTECT, related_name='sent_transactions',
                                    null=True, blank=True)
    sender_wallet = models.ForeignKey('accounts.Wallet', on_delete=models.PROTECT, related_name='sent_transactions',
                                      null=True, blank=True)
    sender_account_details = models.JSONField(null=True, blank=True)  # For external senders

    recipient_user = models.ForeignKey('accounts.User', on_delete=models.PROTECT, related_name='received_transactions',
                                       null=True, blank=True)
    recipient_wallet = models.ForeignKey('accounts.Wallet', on_delete=models.PROTECT,
                                         related_name='received_transactions', null=True, blank=True)
    recipient_account_details = models.JSONField(null=True, blank=True)  # For external recipients

    # Provider details
    provider = models.CharField(max_length=20, choices=PROVIDER_CHOICES)
    provider_reference = models.CharField(max_length=100, null=True, blank=True)
    provider_response = models.JSONField(null=True, blank=True)

    # Description
    narration = models.TextField()
    metadata = models.JSONField(default=dict)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'transactions'
        indexes = [
            models.Index(fields=['reference']),
            models.Index(fields=['status']),
            models.Index(fields=['created_at']),
            models.Index(fields=['sender_user', 'status']),
            models.Index(fields=['recipient_user', 'status']),
        ]

    def __str__(self):
        return f"{self.reference} - {self.amount} - {self.status}"


class TransactionLog(models.Model):
    """Audit log for all transaction state changes"""
    transaction = models.ForeignKey(Transaction, on_delete=models.CASCADE, related_name='logs')
    status = models.CharField(max_length=20, choices=Transaction.STATUS_CHOICES)
    message = models.TextField()
    metadata = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'transaction_logs'
        ordering = ['created_at']


class FeeConfiguration(models.Model):
    """Dynamic fee configuration for different transaction types"""
    transaction_type = models.CharField(max_length=20, choices=Transaction.TRANSACTION_TYPES)
    fee_type = models.CharField(max_length=20, choices=[('FIXED', 'Fixed'), ('PERCENTAGE', 'Percentage')])
    fee_value = models.DecimalField(max_digits=10, decimal_places=2)
    min_fee = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    max_fee = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    priority = models.IntegerField(default=1)  # For multiple matching configs
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'fee_configurations'
        ordering = ['priority']