from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from langchain_core.messages import HumanMessage

from app.config.database import get_session
from app.modules.ai.agents.product_search.schemas import (
    ProductSearchRequest,
    ProductSearchResponse,
)

from app.modules.ai.agents.product_search.graph import product_agent
from app.modules.auth.dependencies import get_current_user
from app.modules.conversations.service import get_or_create_product_assistant_thread



product_assistant_router = APIRouter(
    prefix="/product-assistant",
    tags=["Product Assistant"],
)



@product_assistant_router.post("/search", response_model=ProductSearchResponse)
def search_products_with_agent(
    request: ProductSearchRequest,
    session: Session = Depends(get_session),
    current_user=Depends(get_current_user),
) -> ProductSearchResponse:
    """Process a customer product search using the LangGraph assistant."""

    thread = get_or_create_product_assistant_thread(
        session=session,
        current_user=current_user,
    )

    config = {
        "configurable": {
            "thread_id": str(thread.id),
        }
    }

    result = product_agent.invoke(
        {
        "question": request.question,
        "messages": [
            HumanMessage(content=request.question)
        ],
    },
        config=config,
    )

    return ProductSearchResponse(
        message=result["response"],
        products=result.get("products", []),
    )


    