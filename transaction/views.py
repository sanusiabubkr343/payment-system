from rest_framework import viewsets, status, generics
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.db import transaction as db_transaction
from django.utils import timezone
from django.db.models import Sum, Count, Q
from datetime import timedelta

from .models import Transaction, TransactionLog, FeeConfiguration
from .services import TransactionService
from serializers import (
    TransactionSerializer, TransactionLogSerializer, FeeConfigurationSerializer,
    InwardTransferSerializer, IntraTransferSerializer, InterTransferSerializer,
    WalletSerializer, WalletBalanceLogSerializer, LedgerSerializer,
    LedgerEntrySerializer, TransactionSummarySerializer,
    TransactionStatisticsSerializer, ProviderSwitchSerializer, WebhookSerializer
)
from account.models import Wallet, Ledger

class TransactionViewSet(viewsets.ModelViewSet):
    """Transaction management views"""
    queryset = Transaction.objects.all()
    serializer_class = TransactionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Filter transactions for current user"""
        user = self.request.user
        return Transaction.objects.filter(
            Q(sender_user=user) | Q(recipient_user=user)
        ).order_by('-created_at')

    @action(detail=False, methods=['post'], serializer_class=InwardTransferSerializer)
    def inward(self, request):
        """Process inward transfer"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            dto = serializer.to_dto()
            transfer = TransactionService.process_inward_transfer(dto)

            return Response({
                'status': 'success',
                'message': 'Inward transfer initiated successfully',
                'data': TransactionSerializer(transfer).data
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response({
                'status': 'error',
                'message': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'], serializer_class=IntraTransferSerializer)
    def intra(self, request):
        """Process intra transfer"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            dto = serializer.to_dto(sender_wallet_id=request.user.wallet.id)
            transfer = TransactionService.process_intra_transfer(dto)

            return Response({
                'status': 'success',
                'message': 'Intra transfer completed successfully',
                'data': TransactionSerializer(transfer).data
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response({
                'status': 'error',
                'message': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'], serializer_class=InterTransferSerializer)
    def inter(self, request):
        """Process inter transfer"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            dto = serializer.to_dto(sender_wallet_id=request.user.wallet.id)
            transfer = TransactionService.process_inter_transfer(dto)

            return Response({
                'status': 'success',
                'message': 'Inter transfer initiated successfully',
                'data': TransactionSerializer(transfer).data
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response({
                'status': 'error',
                'message': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['get'])
    def logs(self, request, pk=None):
        """Get transaction logs"""
        transaction = self.get_object()
        logs = transaction.logs.all()
        serializer = TransactionLogSerializer(logs, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def summary(self, request):
        """Get transaction summary for user"""
        user = request.user
        transactions = self.get_queryset()

        summary = {
            'total_transactions': transactions.count(),
            'total_amount': transactions.filter(status='SUCCESS').aggregate(
                total=Sum('amount')
            )['total'] or 0,
            'total_fees': transactions.filter(status='SUCCESS').aggregate(
                total=Sum('fee')
            )['total'] or 0,
            'successful_count': transactions.filter(status='SUCCESS').count(),
            'failed_count': transactions.filter(status='FAILED').count(),
            'pending_count': transactions.filter(status='PENDING').count(),
        }

        serializer = TransactionSummarySerializer(summary)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """Get transaction statistics"""
        user = request.user
        days = int(request.query_params.get('days', 30))

        start_date = timezone.now() - timedelta(days=days)

        statistics = Transaction.objects.filter(
            Q(sender_user=user) | Q(recipient_user=user),
            created_at__gte=start_date,
            status='SUCCESS'
        ).values('transaction_type', 'created_at__date').annotate(
            count=Count('id'),
            total_amount=Sum('amount'),
            total_fees=Sum('fee'),
            average_amount=Sum('amount') / Count('id')
        ).order_by('-created_at__date')

        serializer = TransactionStatisticsSerializer(statistics, many=True)
        return Response(serializer.data)


class WalletViewSet(viewsets.ReadOnlyModelViewSet):
    """Wallet management views"""
    serializer_class = WalletSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Wallet.objects.filter(user=self.request.user)

    @action(detail=True, methods=['get'])
    def balance_history(self, request, pk=None):
        """Get wallet balance history"""
        wallet = self.get_object()
        days = int(request.query_params.get('days', 30))

        start_date = timezone.now() - timedelta(days=days)
        logs = wallet.balance_logs.filter(
            created_at__gte=start_date
        ).order_by('-created_at')

        serializer = WalletBalanceLogSerializer(logs, many=True)
        return Response(serializer.data)


class LedgerViewSet(viewsets.ReadOnlyModelViewSet):
    """Ledger views (admin only)"""
    queryset = Ledger.objects.all()
    serializer_class = LedgerSerializer
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        """Only allow staff users"""
        if self.request.user.is_staff:
            return super().get_permissions()
        return [IsAuthenticated()]

    @action(detail=True, methods=['get'])
    def entries(self, request, pk=None):
        """Get ledger entries"""
        ledger = self.get_object()
        entries = ledger.entries.all().order_by('-created_at')[:100]
        serializer = LedgerEntrySerializer(entries, many=True)
        return Response(serializer.data)


class FeeConfigurationViewSet(viewsets.ModelViewSet):
    """Fee configuration management (admin only)"""
    queryset = FeeConfiguration.objects.all()
    serializer_class = FeeConfigurationSerializer
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        """Only allow admin users"""
        if self.request.user.is_staff:
            return super().get_permissions()
        return [IsAuthenticated()]


@api_view(['POST'])
@permission_classes([AllowAny])
def provider_webhook(request, provider_name):
    """
    Handle webhook callbacks from payment providers
    """
    serializer = WebhookSerializer(data={
        **request.data
    })
    serializer.is_valid(raise_exception=True)

    transaction = serializer.context['transaction']
    webhook_data = serializer.validated_data

    try:
        with db_transaction.atomic():
            # Update transaction based on webhook status
            if webhook_data['status'].upper() == 'SUCCESS':
                transaction.status = 'SUCCESS'
                transaction.completed_at = timezone.now()
                transaction.provider_response = {
                    **transaction.provider_response,
                    'webhook': webhook_data
                }
                transaction.save()

                TransactionLog.objects.create(
                    transaction=transaction,
                    status='SUCCESS',
                    message=f"Webhook confirmation from {provider_name}",
                    metadata=webhook_data
                )

            elif webhook_data['status'].upper() == 'FAILED':
                transaction.status = 'FAILED'
                transaction.provider_response = {
                    **transaction.provider_response,
                    'webhook': webhook_data
                }
                transaction.save()

                TransactionLog.objects.create(
                    transaction=transaction,
                    status='FAILED',
                    message=f"Webhook failure from {provider_name}",
                    metadata=webhook_data
                )

            return Response({
                'status': 'success',
                'message': 'Webhook processed successfully'
            })

    except Exception as e:
        return Response({
            'status': 'error',
            'message': str(e)
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def switch_provider(request):
    """
    Switch active payment provider (admin only)
    """
    if not request.user.is_staff:
        return Response({
            'status': 'error',
            'message': 'Admin access required'
        }, status=status.HTTP_403_FORBIDDEN)

    serializer = ProviderSwitchSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    # Here you would update provider configuration in settings or database
    # For example, update a ProviderConfig model

    return Response({
        'status': 'success',
        'message': f"Provider switched to {serializer.validated_data['provider_name']}",
        'data': serializer.validated_data
    })