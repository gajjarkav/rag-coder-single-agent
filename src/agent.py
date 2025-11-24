import os
from config import settings
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain.agents import create_agent
from langchain_core.tools import Tool
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from typing import TypedDict, Annotated, Sequence
import operator

class AgentState(TypedDict):
    messages: Annotated[Sequence[HumanMessage | AIMessage], operator.add]
    context: str
    query: str



class CodeWriterAgent:
    def __init__(self):
        self.embedding_function = HuggingFaceEmbeddings(model_name=settings.EMBEDDING_MODEL)

        if not os.path.exists(settings.DB_DIR):
            raise FileNotFoundError(f"{settings.DB_DIR} does not exist")

        self.vector_store = Chroma(
            persist_directory=settings.DB_DIR,
            embedding_function=self.embedding_function,
        )

        self.retriever = self.vector_store.as_retriever(search_kwargs={"k": 3})

        self.llm = ChatOpenAI(
            api_key=settings.API_KEY,
            base_url=settings.BASE_URL,
            model=settings.MODEL,
            temperature=0.7
        )

        self.tools = [
            Tool(
                name="SearchCodeGuides",
                func=self._search_knowledge_base,
                description="search internal coding guides and tutorials"
            ),
            Tool(
                name="CreateFile",
                func=self._create_file,
                description="Create a file with code. Input format: 'filepath|||code_content'"
            )
        ]

        self.llm_with_tools = self.llm.bind_tools(self.tools)

        self.workflow = self._create_workflow()
        self.app = self.workflow.compile()

    def _create_workflow(self):
        """langgraph workflow"""
        workflow = StateGraph(AgentState)

        workflow.add_node("retrieve_context", self._retrieve_context_node)
        workflow.add_node("agent", self._agent_node)
        workflow.add_node("tools", ToolNode(self.tools))

        workflow.set_entry_point("retrieve_context")
        workflow.add_edge("retrieve_context", "agent")
        workflow.add_conditional_edges(
            "agent",
            self._should_continue,
            {
                "continue":"tools",
                "end": END
            }
        )
        workflow.add_edge("tools", "agent")

        return workflow

    def _retrieve_context_node(self, state: AgentState):
        "node which retrieve context from internal rag knowledge"
        context = self._search_knowledge_base(state["query"])
        return {"context": context}

    def _agent_node(self, state: AgentState):
        """node for agent reasoning"""

        system_prompt = f""" You are an elite coding assistant with file creation capabilities.
                I have provided you with specific internal guides and tutorials in the CONTEXT below.
                
                CONTEXT (Internal Guides):
                {state['context']}
                YOUR GOAL:
                Write code to solve the user's REQUEST.
                - Use the CONTEXT to understand the preferred style, libraries, or specific patterns.
                - Do NOT just copy the context. Apply the patterns to the new specific request.
                - If the context doesn't have the answer, use your general knowledge but mention you went off-script.
                
                IMPORTANT:
                - Use CreateFile tool ONLY ONCE to save the generated code.
                - Files will be automatically saved in the 'op' folder.
                - Format: 'filename.py|||code_content' (just the filename, not full path)
                - After creating the file, provide a final response without calling any more tools.

                CONTEXT (Internal Guides):
                
                OUTPUT:
                Return only the code and a brief explanation.
                
                You can use the CreateFile tool to save generated code to files.
                When creating files, use the format: 'filepath|||code_content'"""

        messages = [
            {'role': 'system', 'content': system_prompt},
            {'role': 'user', 'content': state['query']}
        ] + state.get("messages", [])

        response = self.llm_with_tools.invoke(messages)
        return {"messages": [response]}


    def _should_continue(self, state: AgentState):
        """decide whether to continue the workflow or not"""

        last_message = state['messages'][-1]
        if not last_message.tool_calls:
            return "end"
        return "continue"

    def _search_knowledge_base(self, q: str) -> str:
        """helper function to format retrieved docs in a string format"""
        docs = self.retriever.invoke(q)
        return "\n\n".join([d.page_content for d in docs])

    def _create_file(self, input_str: str) -> str:
        """
        creates a file with generated code
        :param input_str:
        :return: generated_code
        """
        try:
            parts = input_str.split('|||',1)
            if len(parts) != 2:
                return "Error: invalid input format."

            filename, code_contents = parts
            filename = filename.strip()

            op_dir = "op"
            os.makedirs(op_dir, exist_ok=True)

            filepath = os.path.join(op_dir, filename)

            file_dir = os.path.dirname(filepath)
            if file_dir:
                os.makedirs(file_dir, exist_ok=True)

            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(code_contents)
            return f"successfully created {filepath}"
        except Exception as e:
            return f"Error: file not found: {str(e)}"

    def generate_code(self, query):
        """public method to run the agent"""
        print(f"Thinking... (Searching Knowledge base for: '{query}')")

        context = self._search_knowledge_base(query)
        response = self.app.invoke(
            {
                "context": "",
                "messages":[],
                "query": query
            },
            config={"recursion_limit": 100}
        )
        return response['messages'][-1].content


