from langchain_core.prompts import ChatPromptTemplate


answer_prompt = ChatPromptTemplate.from_template(
    """
    /no_think
    
Answer the question using only the information in the context.

Question:
{question}

Context:
{context}

Instructions:
- Give a clear, helpful answer.
- Do not invent facts or use outside knowledge.
- If the context does not contain enough information, say:
  "I don't have enough information to answer that question based on the provided documents."
"""
)
