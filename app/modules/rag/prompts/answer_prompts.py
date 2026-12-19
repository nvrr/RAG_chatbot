from langchain_core.prompts import ChatPromptTemplate


from langchain_core.prompts import ChatPromptTemplate


answer_prompt = ChatPromptTemplate.from_template(
    """
/no_think

Answer the user's question using only the information provided in the context.

Question:
{question}

Context:
{context}

Instructions:
- Give a clear and direct answer.
- Use only facts available in the context.
- Do not use outside knowledge or make assumptions.
- If the context provides only partial information, clearly mention what is missing.
- If the context does not contain enough information, say:
  "I don't have enough information to answer that question based on the provided documents."
- Do not claim something is true unless the context supports it.
"""
)