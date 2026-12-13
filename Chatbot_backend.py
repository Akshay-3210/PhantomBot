from langgraph.graph import StateGraph,START,END
from dotenv import load_dotenv
from pathlib import Path
from typing import TypedDict,Annotated,Literal
from pydantic import BaseModel,Field
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage,HumanMessage,BaseMessage
import operator
from langgraph.checkpoint.memory import MemorySaver
import uuid
import os
from langgraph.graph.message import add_messages
from langgraph.checkpoint.postgres import PostgresSaver
from psycopg_pool import ConnectionPool

load_dotenv(Path(__file__).with_name(".env"))
DB_URI = os.environ["DATABASE_URL"]

connection_pool = ConnectionPool(
    conninfo=DB_URI,
    min_size=1,
    max_size=10,
    kwargs={"autocommit": True},
    open=False,
)
connection_pool.open()

checkpointer = PostgresSaver(connection_pool)
checkpointer.setup()

class ChatState(TypedDict):
    messages:Annotated[list[BaseMessage],add_messages]


def create_chatbot():
    model=ChatGroq(model="openai/gpt-oss-20b", temperature=0)
    def  chat_node(state:ChatState):
        messages=state['messages']

        response=model.invoke(messages)

        return {'messages':[response]}

    # checkpointer=MemorySaver()

    graph=StateGraph(ChatState)

    graph.add_node('chat_node',chat_node)

    graph.add_edge(START,'chat_node')
    graph.add_edge('chat_node',END)


    chatbot=graph.compile(checkpointer=checkpointer)
    return chatbot

chatbot=create_chatbot()

def save_thread_owner(thread_id, user_id):
    with connection_pool.connection() as conn:
        conn.execute(
            """
            INSERT INTO chat_threads (thread_id, user_id)
            VALUES (%s, %s)
            ON CONFLICT (thread_id) DO NOTHING
            """,
            (thread_id, user_id),
        )


def get_user_thread_ids(user_id):
    with connection_pool.connection() as conn:
        rows = conn.execute(
            """
            SELECT thread_id
            FROM chat_threads
            WHERE user_id = %s
            ORDER BY created_at DESC
            """,
            (user_id,),
        ).fetchall()

    return [row[0] for row in rows]


def user_owns_thread(thread_id, user_id):
    with connection_pool.connection() as conn:
        row = conn.execute(
            """
            SELECT 1
            FROM chat_threads
            WHERE thread_id = %s AND user_id = %s
            """,
            (thread_id, user_id),
        ).fetchone()

    return row is not None

def get_thread_messages(thread_id):
    config = {"configurable": {"thread_id": thread_id}}
    state = chatbot.get_state(config)
    return state.values.get("messages", []) if state.values else []

def delete_user_thread(thread_id,user_id):
    if not user_owns_thread(thread_id,user_id):
        return False

    checkpointer.delete_thread(thread_id)

    with connection_pool.connection() as conn:
        conn.execute(
            """
            delete from chat_threads where thread_id=%s and user_id=%s
            """,
            (thread_id,user_id),
        )
    return True
