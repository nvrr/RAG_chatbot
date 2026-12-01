
from langchain_core.prompts import ChatPromptTemplate


# Question rewriting prompt
rewrite_prompt = ChatPromptTemplate.from_template(
    """
/no_think

Based on the user's previous conversation:
{chat_history}

Rewrite the latest user question:
{question}

If the question refers to something in the conversation, resolve that reference.
Return only a standalone search question. Do not answer the question.
"""
)


# Multi-query generation prompt
multi_query_prompt = ChatPromptTemplate.from_template(
    """
/no_think

Generate 3 different search-query variations for the question below.
Use synonyms and related terms while preserving the original intent.
Do not answer the question.

Return only the structured output.

Original question: {original_query}
"""
)
