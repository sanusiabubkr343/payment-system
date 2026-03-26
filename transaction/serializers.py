from rest_framework import serializers
from account.models import User, Wallet, Ledger, WalletBalanceLog, LedgerEntry
from .models import Transaction, TransactionLog, FeeConfiguration
from .dto import InwardTransferDTO, IntraTransferDTO, InterTransferDTO

class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = '__all__'

class TransactionLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = TransactionLog
        fields = '__all__'

class FeeConfigurationSerializer(serializers.ModelSerializer):
    class Meta:
        model = FeeConfiguration
        fields = '__all__'

class InwardTransferSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=20, decimal_places=2)
    currency = serializers.CharField(max_length=3, default='NGN')
    recipient_email = serializers.EmailField(required=False)
    sender_bank_name = serializers.CharField()
    sender_account_number = serializers.CharField()
    sender_account_name = serializers.CharField()
    narration = serializers.CharField(required=False, default='Inward transfer')

    def to_dto(self) -> InwardTransferDTO:
        return InwardTransferDTO(
            amount=self.validated_data['amount'],
            currency=self.validated_data.get('currency', 'NGN'),
            recipient_email=self.validated_data.get('recipient_email'),
            sender_account_details={
                'bank_name': self.validated_data['sender_bank_name'],
                'account_number': self.validated_data['sender_account_number'],
                'account_name': self.validated_data['sender_account_name'],
            },
            narration=self.validated_data.get('narration', 'Inward transfer')
        )

class IntraTransferSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=20, decimal_places=2)
    recipient_email = serializers.EmailField()
    currency = serializers.CharField(max_length=3, default='NGN')
    narration = serializers.CharField(required=False, default='Intra transfer')

    def to_dto(self, sender_wallet_id: int) -> IntraTransferDTO:
        return IntraTransferDTO(
            amount=self.validated_data['amount'],
            sender_wallet_id=sender_wallet_id,
            recipient_email=self.validated_data['recipient_email'],
            currency=self.validated_data.get('currency', 'NGN'),
            narration=self.validated_data.get('narration', 'Intra transfer')
        )

class InterTransferSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=20, decimal_places=2)
    bank_name = serializers.CharField()
    account_number = serializers.CharField()
    account_name = serializers.CharField()
    currency = serializers.CharField(max_length=3, default='NGN')
    narration = serializers.CharField(required=False, default='Inter transfer')
    beneficiary_reference = serializers.CharField(required=False)

    def to_dto(self, sender_wallet_id: int) -> InterTransferDTO:
        return InterTransferDTO(
            amount=self.validated_data['amount'],
            sender_wallet_id=sender_wallet_id,
            recipient_account_details={
                'bank_name': self.validated_data['bank_name'],
                'account_number': self.validated_data['account_number'],
                'account_name': self.validated_data['account_name'],
            },
            currency=self.validated_data.get('currency', 'NGN'),
            narration=self.validated_data.get('narration', 'Inter transfer'),
            metadata={'beneficiary_reference': self.validated_data.get('beneficiary_reference')}
        )

class WalletSerializer(serializers.ModelSerializer):
    class Meta:
        model = Wallet
        fields = '__all__'

class WalletBalanceLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = WalletBalanceLog
        fields = '__all__'

class LedgerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ledger
        fields = '__all__'

class LedgerEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = LedgerEntry
        fields = '__all__'

class TransactionSummarySerializer(serializers.Serializer):
    total_transactions = serializers.IntegerField()
    total_amount = serializers.DecimalField(max_digits=20, decimal_places=2)
    total_fees = serializers.DecimalField(max_digits=20, decimal_places=2)
    successful_count = serializers.IntegerField()

class TransactionStatisticsSerializer(serializers.Serializer):
    date = serializers.DateField()
    count = serializers.IntegerField()
    amount = serializers.DecimalField(max_digits=20, decimal_places=2)

class ProviderSwitchSerializer(serializers.Serializer):
    provider_name = serializers.CharField()

class WebhookSerializer(serializers.Serializer):
    status = serializers.CharField()
    reference = serializers.CharField()
    metadata = serializers.JSONField(required=False)

    def validate(self, data):
        try:
            transaction = Transaction.objects.get(reference=data['reference'])
            self.context['transaction'] = transaction
        except Transaction.DoesNotExist:
            raise serializers.ValidationError(f"Transaction with reference {data['reference']} not found")
        return data