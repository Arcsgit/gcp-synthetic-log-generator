import random
from typing import Optional
from app.models.enums.error_type import ErrorType


class ErrorInjector:
    """Injects errors into log entries based on configured error rate"""

    def __init__(self, error_rate: float):
        self.error_rate = min(max(error_rate, 0.0), 0.20)  # Clamp between 0-20%

    def should_inject_error(self) -> bool:
        """Determines if an error should be injected"""
        return random.random() < self.error_rate

    def generate_error_type(self) -> ErrorType:
        """Generates a random error type"""
        return random.choice(list(ErrorType))

    def generate_error_message(self, error_type: ErrorType) -> str:
        """Generates detailed error message based on error type"""
        from faker import Faker
        faker = Faker()

        messages = {
            ErrorType.PERMISSION_DENIED: (
                f"Permission denied: User {faker.email()} does not have "
                f"bigquery.jobs.create permission in project {faker.word()}-project"
            ),
            ErrorType.NOT_FOUND: (
                f"Not found: Dataset {faker.word()}-project:{faker.word()}-dataset "
                f"or table {faker.word()}-table was not found"
            ),
            ErrorType.INVALID_ARGUMENT: (
                f"Invalid query: Syntax error at [{faker.random_int(1, 50)}:"
                f"{faker.random_int(1, 100)}]: Unrecognized name: {faker.word()}"
            ),
            ErrorType.DEADLINE_EXCEEDED: (
                f"Query execution exceeded timeout of "
                f"{faker.random_int(300, 3600)} seconds"
            ),
            ErrorType.RESOURCE_EXHAUSTED: (
                f"Quota exceeded for daily quota. Current usage: "
                f"{faker.random_int(900, 1100)} GB, Limit: 1000 GB"
            ),
            ErrorType.INTERNAL: "Internal error encountered",
            ErrorType.ALREADY_EXISTS: (
                f"Table {faker.word()}-project.{faker.word()}-dataset."
                f"{faker.word()}-table already exists"
            )
        }

        return messages.get(error_type, "Unknown error")
