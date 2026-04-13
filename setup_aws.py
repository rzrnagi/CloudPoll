from app.db import create_tables_if_not_exist
create_tables_if_not_exist()
print("Done — DynamoDB tables created.")
