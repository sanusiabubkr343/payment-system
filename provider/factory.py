from .provider_a import ProviderA
from .provider_b import ProviderB
import logging

logger = logging.getLogger(__name__)


class ProviderFactory:
    """Factory class for creating payment providers"""

    _providers = {
        'PROVIDER_A': ProviderA,
        'PROVIDER_B': ProviderB,
    }

    @classmethod
    def get_provider(cls, provider_name, config=None):
        """Get provider instance by name"""
        try:
            provider_class = cls._providers.get(provider_name)
            if not provider_class:
                raise ValueError(f"Unknown provider: {provider_name}")

            if config is None:
                config = {}

            return provider_class(config)

        except Exception as e:
            logger.error(f"Failed to create provider {provider_name}: {str(e)}")
            raise

    @classmethod
    def get_active_provider(cls, transaction_type, amount=None):
        """
        Get active provider based on routing logic
        This implements provider switching logic
        """
        # Example routing logic:
        # - Use Provider A for amounts > 1,000,000
        # - Use Provider B for smaller amounts
        # - Can be extended with more complex logic

        if amount and amount > 1000000:
            return cls.get_provider('PROVIDER_A')
        else:
            return cls.get_provider('PROVIDER_B')

    @classmethod
    def register_provider(cls, name, provider_class):
        """Register a new provider dynamically"""
        cls._providers[name] = provider_class