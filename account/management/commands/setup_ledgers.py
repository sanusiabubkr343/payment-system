# apps/accounts/management/commands/setup_ledgers.py

from django.core.management.base import BaseCommand

from account.models import Ledger


class Command(BaseCommand):
    help = 'Setup initial ledger accounts'

    def handle(self, *args, **options):
        ledgers = [
            {
                'name': 'Main Asset Account',
                'code': 'MAIN_ASSET',
                'account_type': 'ASSET',
                'description': 'Main company asset account for holding funds'
            },
            {
                'name': 'Customer Deposits',
                'code': 'CUSTOMER_DEPOSITS',
                'account_type': 'LIABILITY',
                'description': 'Liability for customer funds held'
            },
            {
                'name': 'Transit Account',
                'code': 'TRANSIT_ACCOUNT',
                'account_type': 'ASSET',
                'description': 'Temporary holding account for in-transit transactions'
            },
            {
                'name': 'Fee Revenue',
                'code': 'FEE_REVENUE',
                'account_type': 'REVENUE',
                'description': 'Revenue from transaction fees'
            },
            {
                'name': 'Provider Settlement',
                'code': 'PROVIDER_SETTLEMENT',
                'account_type': 'LIABILITY',
                'description': 'Amounts payable to payment providers'
            }
        ]

        for ledger_data in ledgers:
            ledger, created = Ledger.objects.get_or_create(
                code=ledger_data['code'],
                defaults=ledger_data
            )

            if created:
                self.stdout.write(self.style.SUCCESS(f'Created ledger: {ledger.code}'))
            else:
                self.stdout.write(f'Ledger already exists: {ledger.code}')