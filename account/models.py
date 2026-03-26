from django.db import models, transaction as db_transaction
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal
import uuid


class User(AbstractUser):
    """Extended user model for the payment system"""
    phone_number = models.CharField(max_length=15, unique=True)
    email = models.EmailField(unique=True)
    is_verified = models.BooleanField(default=False)
    kyc_level = models.CharField(
        max_length=20,
        choices=[
            ('BASIC', 'Basic'),
            ('VERIFIED', 'Verified'),
            ('BUSINESS', 'Business')
        ],
        default='BASIC'
    )
    daily_transaction_limit = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        default=1000000.00  # 1 million default limit
    )
    monthly_transaction_limit = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        default=10000000.00  # 10 million default limit
    )

    class Meta:
        db_table = 'users'

    def __str__(self):
        return f"{self.email} - {self.kyc_level}"


class Wallet(models.Model):
    """
    User wallet model - holds user's balance
    Each user has one wallet for simplicity
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='wallet')
    balance = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        default=0.00,
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    currency = models.CharField(max_length=3, default='NGN')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'wallets'

    def __str__(self):
        return f"{self.user.email} - {self.balance} {self.currency}"

    @db_transaction.atomic
    def debit(self, amount, transaction_id):
        """Debit wallet with transaction logging"""
        if self.balance < amount:
            raise ValueError("Insufficient balance")

        self.balance -= amount
        self.save()

        # Log wallet balance change
        WalletBalanceLog.objects.create(
            wallet=self,
            transaction_id=transaction_id,
            previous_balance=self.balance + amount,
            new_balance=self.balance,
            change_amount=-amount,
            change_type='DEBIT'
        )
        return True

    @db_transaction.atomic
    def credit(self, amount, transaction_id):
        """Credit wallet with transaction logging"""
        self.balance += amount
        self.save()

        # Log wallet balance change
        WalletBalanceLog.objects.create(
            wallet=self,
            transaction_id=transaction_id,
            previous_balance=self.balance - amount,
            new_balance=self.balance,
            change_amount=amount,
            change_type='CREDIT'
        )
        return True


class WalletBalanceLog(models.Model):
    """Audit log for wallet balance changes"""
    wallet = models.ForeignKey(Wallet, on_delete=models.CASCADE, related_name='balance_logs')
    transaction_id = models.CharField(max_length=100)
    previous_balance = models.DecimalField(max_digits=20, decimal_places=2)
    new_balance = models.DecimalField(max_digits=20, decimal_places=2)
    change_amount = models.DecimalField(max_digits=20, decimal_places=2)
    change_type = models.CharField(max_length=10, choices=[('DEBIT', 'Debit'), ('CREDIT', 'Credit')])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'wallet_balance_logs'
        indexes = [
            models.Index(fields=['wallet', 'transaction_id']),
        ]


class Ledger(models.Model):
    """
    Main ledger account - company's main account
    This is where we track all company balances
    """
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=20, unique=True)  # Account code
    balance = models.DecimalField(max_digits=20, decimal_places=2, default=0.00)
    currency = models.CharField(max_length=3, default='NGN')
    account_type = models.CharField(
        max_length=20,
        choices=[
            ('ASSET', 'Asset'),
            ('LIABILITY', 'Liability'),
            ('EQUITY', 'Equity'),
            ('REVENUE', 'Revenue'),
            ('EXPENSE', 'Expense')
        ]
    )
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'ledgers'
        indexes = [
            models.Index(fields=['code']),
        ]

    def __str__(self):
        return f"{self.code} - {self.name}: {self.balance}"

    @db_transaction.atomic
    def debit(self, amount, transaction_id, description=""):
        """Debit ledger (increase asset/expense, decrease liability/equity)"""
        # For asset accounts, debit increases balance
        
        
        if self.account_type in ['ASSET', 'EXPENSE']:
            self.balance += amount
        else:
            self.balance -= amount

        self.save()

        # Create ledger entry
        LedgerEntry.objects.create(
            ledger=self,
            transaction_id=transaction_id,
            amount=amount,
            entry_type='DEBIT',
            description=description,
            balance_after=self.balance
        )
        return True

    @db_transaction.atomic
    def credit(self, amount, transaction_id, description=""):
        """Credit ledger (decrease asset/expense, increase liability/equity)"""
        # For asset accounts, credit decreases balance
        if self.account_type in ['ASSET', 'EXPENSE']:
            self.balance -= amount
        else:
            self.balance += amount

        self.save()

        # Create ledger entry
        LedgerEntry.objects.create(
            ledger=self,
            transaction_id=transaction_id,
            amount=amount,
            entry_type='CREDIT',
            description=description,
            balance_after=self.balance
        )
        return True


class LedgerEntry(models.Model):
    """Individual ledger entry for double-entry accounting"""
    ledger = models.ForeignKey(Ledger, on_delete=models.CASCADE, related_name='entries')
    transaction_id = models.CharField(max_length=100, db_index=True)
    amount = models.DecimalField(max_digits=20, decimal_places=2)
    entry_type = models.CharField(max_length=10, choices=[('DEBIT', 'Debit'), ('CREDIT', 'Credit')])
    description = models.TextField(blank=True)
    balance_after = models.DecimalField(max_digits=20, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'ledger_entries'
        indexes = [
            models.Index(fields=['transaction_id']),
        ]