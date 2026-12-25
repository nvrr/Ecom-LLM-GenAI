
from langgraph.graph import START, END, StateGraph

from app.modules.ai.agents.product_search.state import ProductAgentState
from app.modules.ai.agents.product_search.nodes import (
    handle_unsupported,
    manage_conversation_memory,
    prepare_turn,
    rewrite_product_question,
    save_assistant_message,
    understand_request,
    route_by_intent,
    resolve_category,
    retrieve_products,
    generate_response,
    resolve_comparison_products,
    generate_comparison_response,
)

from app.config.checkpointer import checkpointer


def build_product_agent():
    """Build and compile the product assistant workflow."""

    workflow = StateGraph(ProductAgentState)


    workflow.add_node("rewrite_product_question", rewrite_product_question)
    workflow.add_node("prepare_turn", prepare_turn)
    workflow.add_node("understand_request", understand_request)
    workflow.add_node("resolve_category", resolve_category)
    workflow.add_node("retrieve_products", retrieve_products)
    workflow.add_node("generate_response", generate_response)
    workflow.add_node("resolve_comparison_products", resolve_comparison_products)
    workflow.add_node("generate_comparison_response", generate_comparison_response)
    workflow.add_node("save_assistant_message", save_assistant_message)
    workflow.add_node("handle_unsupported", handle_unsupported)
    workflow.add_node("manage_conversation_memory", manage_conversation_memory)


    
    workflow.add_edge(START, "prepare_turn")
    workflow.add_edge("prepare_turn", "manage_conversation_memory")
    workflow.add_edge(
    "manage_conversation_memory",
    "rewrite_product_question",
     )
    workflow.add_edge(
    "rewrite_product_question",
    "understand_request",
    )
    workflow.add_conditional_edges(
        "understand_request",
        route_by_intent,
        {
            "product_search": "resolve_category",
            "product_comparison": "resolve_comparison_products",
            "unsupported": "handle_unsupported",
        },
    )

    workflow.add_edge("resolve_category", "retrieve_products")
    workflow.add_edge("retrieve_products", "generate_response")
    

    workflow.add_edge(
        "resolve_comparison_products",
        "generate_comparison_response",
    )


    workflow.add_edge("generate_response", "save_assistant_message")
    workflow.add_edge(
        "generate_comparison_response",
        "save_assistant_message",
    )
    workflow.add_edge("handle_unsupported", "save_assistant_message")
        
    workflow.add_edge("save_assistant_message", END)

    return workflow.compile(checkpointer=checkpointer)


product_agent = build_product_agent()
