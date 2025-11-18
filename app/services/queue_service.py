"""
Queue service abstraction.
In production, this would be a real message queue service (RabbitMQ/Kafka).
For this design, we use the mock implementation.
"""
from app.services.mock_services import QueueService

__all__ = ['QueueService']


