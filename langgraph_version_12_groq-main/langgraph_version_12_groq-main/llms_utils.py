from langchain_openai import ChatOpenAI
from langchain_groq import ChatGroq
import os
from dotenv import load_dotenv
load_dotenv()
# Load API Key
# Load API Key - Changed to use OpenAI
# api_key = os.getenv("OPENAI_API_KEY")
# if not api_key:
#     raise ValueError("Missing OpenAI API Key")

# # Changed to use OpenAI model
# llm = ChatOpenAI(api_key=api_key, model_name="gpt-4",temperature=0.3)

api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    raise ValueError("Missing Groq API Key")

#llm = ChatGroq(api_key=api_key, model_name="llama-3.3-70b-versatile")
llm = ChatGroq(api_key=api_key, model_name="llama-3.1-8b-instant")


def get_query_from_llm(schema, history, question):
    """Generate SQL query using LLM (Groq)."""
    prompt = f"""
    You are an AI SQL expert for MySQL. Follow these rules STRICTLY:
    
    1. Database Schema:
    {schema}
    
    2. Current Question:
    {question}
    
    3. Rules:
    - Return ONLY the pure SQL query
    - No markdown, no backticks, no explanations
    - Never modify the query intent
    - For counts, always use COUNT(*) unless column-specific is needed
    - Preserve exact table/column names
    
    SQL Query:"""
    return llm.invoke(prompt).content.strip()

def get_response_for_query_result(schema, history, question, query, result):
    """Generate a natural language response for the query result using Groq."""
    print("result",result)
    prompt = f"""
    Database Schema: {schema}
    
    User Question: {question}
    
    Executed Query: {query}
    
    Raw Result: {result}
    
    Your Task:
    - If result is a single number, state it directly
    - If table data, describe all rows accurately
    - Never invent or omit data
    - For counts, say "There are X records"
    - There are 5 machines on tables
    
    Response:"""
    response1 = llm.invoke(prompt).content.strip()
    return response1



def get_plotly_code(df_cols,question,):
    """Generate Plotly visualization code based on DataFrame columns."""
    
    prompt = f"""
        You are an expert Python developer specializing in data visualization using Plotly.
        Given the following DataFrame columns: {df_cols}, generate **valid Python Plotly code**
        to visualize the data based on this user request: '{question}'.
        - Assume the DataFrame is named `df`.
        - Use Plotly (not Matplotlib or Seaborn).
        - Ensure `fig` is properly created for `st.plotly_chart(fig)`.
        - No explanation, no exta wors or symbol or signs, just plotly code.
    """
    return llm.invoke(prompt).content.strip()


