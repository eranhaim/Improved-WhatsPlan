# Per-chat conversational memory is now managed by the MongoDBSaver checkpointer
# in scheduler_agent.py. Each chat_id maps to a LangGraph thread_id, and the
# full message history is persisted automatically in the MongoDB checkpoints
# and checkpoint_writes collections.
