import os
from langchain_community.utilities import SQLDatabase
from langchain_community.utilities import SQLDatabase

def connect_database(username, port, host, password, database):
    """Connect to the MySQL database and return an SQLDatabase object."""
    print("Connecting to database...")  # Debug print
    try:
        mysql_uri = f"mysql+pymysql://{username}:{password}@{host}:{port}/{database}"
        print("MySQL URI:", mysql_uri)  # Debug print
        db = SQLDatabase.from_uri(mysql_uri)
        print("Database connection successful:", db)  # Debug print
        print("Database tables:", db.run("SHOW TABLES;"))  # Debug print
        return db
    except Exception as e:
        print("Database connection error:", e)  # Debug print
        raise Exception(f"Database connection error: {e}")  # Raise the exception to stop execution
    
    
def run_query(db, query):
    """Run a SQL query on the database."""
    if db and isinstance(db, SQLDatabase):
        try:
            return db.run(query)
        except Exception as e:
            return f"Query execution error: {e}"
    return "Please connect to the database"

def get_database_schema(db):
    """Fetch the schema of the connected database."""
    if db and isinstance(db, SQLDatabase):
        try:
            return db.get_table_info()
        except Exception as e:
            return f"Schema retrieval error: {e}"
    return "Please connect to the database"


def result_converter(value):
    from decimal import Decimal
    value = eval(value)
    value = value[0][0]
    #print(value)
    return int(value)
