# Payment System

A robust payment system built with Django, implementing clean architecture, double-entry accounting, and a flexible provider factory pattern.

## Features

- **Double-Entry Accounting**: Ensures financial integrity with dedicated ledgers and wallet balance logs.
- **Clean Architecture**: Separation of concerns using DTOs, Services, and Serializers.
- **Provider Factory**: Easily plug in and switch between multiple payment providers (e.g., Provider A, Provider B).
- **Atomic Transactions**: Guarantees that all financial operations are consistent and failure-proof.
- **Transfer Types**:
    - **Inward**: Funds coming from external sources to a user's wallet.
    - **Intra**: Peer-to-peer transfers between wallets within the system.
    - **Inter**: Transfers from a user's wallet to external bank accounts.

## Project Structure

- `account/`: Handles User, Wallet, and Ledger models.
- `transaction/`: Core business logic for transfers, DTOs, and services.
- `provider/`: Integration with external payment gateways.
- `core/`: Project configuration and settings.

## System Flows

### 1. Inward Transfer Flow
This flow handles funds entering the system from an external source.

```mermaid
sequenceDiagram
    participant Ext as External Source
    participant API as Transaction API
    participant SVC as Transaction Service
    participant PRV as Provider Factory
    participant LDG as Ledger (Assets/Liabilities)
    participant WLT as User Wallet

    Ext->>API: Initiates Inward Transfer
    API->>SVC: process_inward_transfer(dto)
    SVC->>PRV: Get Active Provider
    PRV-->>SVC: Provider Instance
    SVC->>PRV: process_payment(details)
    PRV-->>SVC: Success (Provider Ref)
    
    rect rgb(240, 240, 240)
        Note over SVC, WLT: Atomic Database Transaction
        SVC->>LDG: Debit Main Asset Ledger
        SVC->>WLT: Credit User Wallet
        SVC->>LDG: Credit Customer Deposits Ledger
    end
    
    SVC-->>API: Success Response
    API-->>Ext: Completed
```

### 2. Intra-wallet Transfer Flow
Internal transfers between two users within the payment system.

```mermaid
sequenceDiagram
    participant User as Sender
    participant API as Transaction API
    participant SVC as Transaction Service
    participant SWLT as Sender Wallet
    participant RWLT as Recipient Wallet
    participant LDG as Ledger (Transit/Revenue)

    User->>API: Initiates Intra Transfer
    API->>SVC: process_intra_transfer(dto)
    
    rect rgb(240, 240, 240)
        Note over SVC, LDG: Atomic Database Transaction
        SVC->>SWLT: Debit (Amount + Fee)
        SVC->>LDG: Credit Transit Account
        SVC->>LDG: Debit Transit (Amount)
        SVC->>RWLT: Credit Recipient Wallet
        alt if fee > 0
            SVC->>LDG: Credit Fee Revenue
        end
    end
    
    SVC-->>API: Success Response
    API-->>User: Completed
```

### 3. Inter-wallet (External) Transfer Flow
Funds leaving the system to an external bank account.

```mermaid
sequenceDiagram
    participant User as Sender
    participant API as Transaction API
    participant SVC as Transaction Service
    participant SWLT as Sender Wallet
    participant LDG as Ledger (Transit)
    participant PRV as Provider Factory
    participant Ext as External Bank

    User->>API: Initiates Inter Transfer
    API->>SVC: process_inter_transfer(dto)
    
    rect rgb(240, 240, 240)
        Note over SVC, LDG: Atomic Database Transaction
        SVC->>SWLT: Debit (Amount + Fee)
        SVC->>LDG: Credit Transit Account
    end
    
    SVC->>PRV: Get Active Provider
    SVC->>PRV: process_payment(details)
    PRV->>Ext: Dispatch Funds
    Ext-->>PRV: Acknowledged
    PRV-->>SVC: Success
    
    SVC-->>API: Success Response
    API-->>User: Request Processing
```

## Setup and Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd payment-system
   ```

2. **Create and activate a virtual environment**:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Run migrations**:
   ```bash
   python manage.py migrate
   ```

5. **Seed Ledgers**:
   Ensure the required ledgers exist in the system:
   ```bash
   python manage.py setup_ledgers
   ```

6. **Run the development server**:
   ```bash
   python manage.py runserver
   ```

## Testing

Run the test suite using:
```bash
python manage.py test
```
