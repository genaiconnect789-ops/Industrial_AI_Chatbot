from db_utils import connect_database, run_query, get_database_schema
from llms_utils import get_query_from_llm, get_response_for_query_result
import pandas as pd

def initialize_state(state):
    """Initialize the database connection and schema."""
    db = connect_database("root", "3306", "localhost", "Puttaparthi180799", "production_line")
    schema = get_database_schema(db)
    return {**state, "db": db, "schema": schema, "history": []}

def generate_sql_query(state):
    """Generate an SQL query using the LLM."""
    history = "\n".join([f"{chat['role']}: {chat['content']}" for chat in state["history"]])
    query = get_query_from_llm(state["schema"], history, state["question"])
    query = query.replace('sql', '').replace('```', '')
    print("Generated SQL Query:", query)  # Debugging
    return {"query": query}

def execute_query(state):
    """Execute the generated SQL query on the database."""
    #print("qqqqqqqqqqqqqqqqq",run_query(state["db"], state["query"]))
    return {"result": run_query(state["db"], state["query"])}

def generate_response(state):
    """Generate a human-readable response for the SQL query result."""
    response = get_response_for_query_result(state["schema"], state["history"], state["question"], state["query"], state["result"])
    return {"answer": response}

def display_response(state):
    """Display the final response."""
    print("Assistant:", state["answer"])
    return {}
