from app.modules.ai.agents.product_search.nodes import (
    understand_request,
)


state = {
    "question": "Show Samsung phones under 50000 with 8GB RAM"
}

result = understand_request(state)

print(result["understanding"].model_dump())



{'intent': <ProductAgentIntent.PRODUCT_SEARCH: 'product_search'>, 'filters': {'keyword': None, 'brand': 'Samsung', 'category': 'phones', 'min_price': None, 'max_price': Decimal('50000'), 'color': None, 'size': None, 'attributes': [{'name': 'RAM', 'value': '8GB'}], 'in_stock_only': True, 'sort_by': None}, 'product_names': [], 'clarification_question': None}