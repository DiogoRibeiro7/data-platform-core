"""Event-broker contract. Adapters (for example Kafka or Pub/Sub) are connectors."""

from data_platform_core.broker.store import BrokerMessage, EventBroker

__all__ = ["BrokerMessage", "EventBroker"]
