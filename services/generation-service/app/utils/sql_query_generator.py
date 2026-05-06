from faker import Faker
import random


class SqlQueryGenerator:
    """Generate realistic SQL queries"""

    def __init__(self):
        self.faker = Faker()

    def generate_select_query(self) -> str:
        """Generate SELECT query"""
        table = f"{self.faker.word()}_table"
        columns = [self.faker.word() for _ in range(random.randint(2, 5))]
        where_clause = f"{self.faker.word()} = '{self.faker.word()}'"
        limit = random.randint(10, 10000)

        return f"SELECT {', '.join(columns)} FROM `{table}` WHERE {where_clause} LIMIT {limit}"

    def generate_insert_query(self) -> str:
        """Generate INSERT query"""
        table = f"{self.faker.word()}_table"
        return f"INSERT INTO `{table}` (id, name, value) VALUES (1, 'test', 100)"

    def generate_update_query(self) -> str:
        """Generate UPDATE query"""
        table = f"{self.faker.word()}_table"
        return f"UPDATE `{table}` SET status = 'processed' WHERE id > 1000"
