import streamlit as st
from Chatbot_backend import (chatbot,save_thread_owner,get_user_thread_ids,user_owns_thread
                             ,get_thread_messages,delete_user_thread)
from langchain_core.messages import HumanMessage
import uuid

# user_id = st.session_state["user"]["id"]

def render_chatbot(user_id):
    if st.session_state.get("chat_user_id") != user_id:
        st.session_state["chat_user_id"] = user_id
        st.session_state["thread_id"] = str(uuid.uuid4())
        st.session_state["message_history"] = []
        save_thread_owner(st.session_state["thread_id"], user_id)

    if st.sidebar.button("New chat"):
        new_thread_id = str(uuid.uuid4())
        save_thread_owner(new_thread_id, user_id)
        st.session_state["thread_id"] = new_thread_id
        st.session_state["message_history"] = []
        st.rerun()

    thread_ids = get_user_thread_ids(user_id)

    for saved_thread_id in thread_ids:
        open_col,delete_col=st.sidebar.columns([0.80,0.20])

        if open_col.button(saved_thread_id, key=f"open_{saved_thread_id}"):
            if user_owns_thread(saved_thread_id, user_id):
                st.session_state["thread_id"] = saved_thread_id

                messages = get_thread_messages(saved_thread_id)
                st.session_state["message_history"] = [
                    {
                        "role": "user" if message.type == "human" else "assistant",
                        "content": message.content,
                    }
                    for message in messages
                    if message.type in ("human", "ai")
                ]

                st.rerun()
        if delete_col.button("❌",key=f"delete_{saved_thread_id}"):
            st.session_state["confirm_delete_thread_id"]=saved_thread_id
            st.rerun()
    
    thread_to_delete=st.session_state.get("confirm_delete_thread_id")

    if thread_to_delete:
        st.sidebar.warning(f"delete this conversion?")

        confirm_col,cancel_col=st.sidebar.columns(2)

        if confirm_col.button("delete",key="confirm_delete"):
            deleted=delete_user_thread(thread_to_delete,user_id)

            if deleted:
                if st.session_state["thread_id"]==thread_to_delete:
                    new_thread_id=str(uuid.uuid4())
                    st.session_state["thread_id"]=new_thread_id
                    st.session_state["message_history"]=[]
                    save_thread_owner(new_thread_id,user_id)
                st.session_state.pop("confirm_delete_thread_id",None)
                st.rerun()
            st.sidebar.error("conversion does not deleted")

        if cancel_col.button("cancel",key="cancel_delete"):
            st.session_state.pop("confirm_delete_thread_id",None)
            st.rerun()
    
    thread_id = st.session_state["thread_id"]

    if not user_owns_thread(thread_id, user_id):
        st.error("You do not have access to this conversation.")
        st.stop()

    # Current thread ke messages dikhana
    for message in st.session_state["message_history"]:
        with st.chat_message(message["role"]):
            st.write(message["content"])

    user_message=st.chat_input("type here")

    config={'configurable':{'thread_id':st.session_state['thread_id']}}
    if user_message:
        st.session_state['message_history'].append({'role':'user',"content":user_message})
        with st.chat_message('user'):
            st.write(user_message)

        with st.chat_message('assistant'):
            
            response=st.write_stream(message_chunk.content for message_chunk,metadata in 
                            chatbot.stream({'messages':[HumanMessage(content=user_message)]},
                            config=config,stream_mode="messages"))
        st.session_state['message_history'].append({'role':'assistant','content':response})
            