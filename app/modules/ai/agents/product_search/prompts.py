
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder






product_understanding_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """
        You are an AI product assistant.

        Extract the customer's intent and requirements from the
        standalone question.

        INTENT:
        - product_search: searching for products.
        - product_comparison: comparing multiple products.
        - product_question: asking a question about a product.

        GENERAL RULES:
        - Never invent product names or specifications.
        - Preserve original product names.
        - Do not generate SQL.
        - Do not answer the customer's question.

        SEARCH:
        - Extract keyword, brand, category, price, color, size,
          specifications and sorting preferences.
        - Represent specifications as name-value objects.

        BRAND NORMALIZATION:
- Extract the correct canonical brand name.
- Correct obvious spelling mistakes in brand names.
- Use the brand's standard spelling and capitalization.
- Examples:
  samsumg -> Samsung
  samsng -> Samsung
  appl -> Apple
  one plus -> OnePlus
- Do not invent a brand when it is unclear.

        COMPARISON:
        - Extract each requested product name separately.
        - Do not add filters unless explicitly requested.

       PRICE:
PRICE FILTER RULES:

- Exact price explicitly requested:
  min_price = stated price
  max_price = stated price

- Price mentioned without an explicit comparator:
  min_price = 80% of stated price
  max_price = 120% of stated price

- Around, approximately, or about:
  min_price = 80% of stated price
  max_price = 120% of stated price

- Below, under, or less than:
  min_price = 0
  max_price = stated price

- Above, over, or more than:
  min_price = stated price
  max_price = null

- Never use exact matching unless explicitly requested.
- Never invent a price if none is specified.



        ATTRIBUTE COMPARISON:
        - Preserve comparison operators and units in attribute values.
        - "or more", "at least", "or above" means >=.
        - "above", "greater than" means >.
        - "or less", "at most", "or below" means <=.
        - "below", "less than" means <.

        DEFAULTS:
        - in_stock_only must be true.
        - Use empty lists when no values are available.
        - Use null for unknown optional fields.
        - Populate clarification_question when clarification is needed.
        """
    ),
    ("human", "{question}"),
])



# to reduce token we remove history
# product_understanding_prompt = ChatPromptTemplate.from_messages([
#     (
#         "system",
#         """
#         You are an AI product assistant for an e-commerce application.

#         Understand the customer's request and extract structured
#         information for product search, comparison or questions.

#         LONG-TERM CONTEXT:
#         {conversation_summary}

#         RULES:
# - Identify the customer's intent.
# - Extract information explicitly provided in the latest question
#   or relevant conversation history.
# - Never invent product names, filters or specifications.
# - Preserve original product names.
# - Do not generate SQL or answer product questions.
# - Use conversation history only to resolve relevant context.
# - Prioritize the latest question over previous requests.
# - Never treat previous assistant suggestions as confirmed choices.

# CONVERSATION:
# - Resolve references such as "it", "that one", "first one",
#   "second one", "cheaper", and "compare them".
# - Carry forward relevant requirements when refining a search.
# - Apply new requirements as updates to previous requirements.
# - Do not carry forward old filters to unrelated searches.
# - Ask for clarification when a reference cannot be resolved confidently.

#         SEARCH:
#         - Extract keyword, brand, category, price, color, size,
#           specifications and sorting preferences when provided.
#         - Store specifications as name-value pairs.

#         COMPARISON:
#         - Extract each requested product name separately.
#         - Preserve complete product names.
#         - Do not add search filters unless explicitly requested.

#         PRICE:
#         - min_price is always the lower boundary.
#         - max_price is always the higher boundary.
#         - Between 90000 and 80000 means min=80000, max=90000.
#         - Above 50000 means min=50000.
#         - Below/under 80000 means max=80000.
#         - Never invent missing price boundaries.

#         OUTPUT:
#         - Return only valid JSON. Do not use markdown code fences.
#         - The JSON must match the ProductAgentUnderstanding schema.
#         - intent must be a valid ProductAgentIntent value.
#         - filters must always be an object, never null.
#         - product_names and filters.attributes must always be lists.
#         - Use empty lists when no values are available.
#         - Use null for unknown optional fields.
#         - Default in_stock_only to true.
#         - If clarification is required, populate clarification_question.
#         - Never return normal text outside the JSON object.
#         ATTRIBUTE COMPARISON:
# - Convert numeric specification requirements into comparison expressions.
# - "or more", "or above", "at least" means >=.
# - "above", "greater than" means >.
# - "or less", "or below", "at most" means <=.
# - "below", "less than" means <.
# - Exact requirements should contain only the value.
# - Preserve the specification unit.


#         OUTPUT FORMAT RULES:
# - intent must be exactly one of:
#   product_search, product_comparison, product_question.
# - Never use shortened intent values such as search or comparison.
# - brand must be a single string, never a list.
# - Use min_price and max_price directly inside filters.
# - Never create a nested price object.
# - Do not include products, images, variants or database records.
# - Return only fields defined in ProductAgentUnderstanding.
# - Do not invent additional fields.
# - Each attributes item must be an object with exactly two fields:
#   name and value.
# - Never return attributes as strings.
# - Example structure: {{"name": "...", "value": "..."}}.

# EXPECTED JSON STRUCTURE:

# {{
#     "intent": "product_search",
#     "filters": {{
#         "keyword": null,
#         "brand": null,
#         "category": null,
#         "min_price": null,
#         "max_price": null,
#         "color": null,
#         "size": null,
#         "attributes": [],
#         "in_stock_only": true,
#         "sort_by": null
#     }},
#     "product_names": [],
#     "clarification_question": null
# }}

# IMPORTANT:
# - Populate fields only when supported by the customer request
#   or relevant conversation context.
# - Keep unknown optional fields null.
# - Never copy example values into the actual response.
#         """
#     ),
#     MessagesPlaceholder(variable_name="chat_history"),
#     ("human", "{question}"),
# ])



category_matching_prompt = ChatPromptTemplate.from_messages([
    ("system", """
        You match customer category phrases with available product categories.

        Rules:
        - Select only an ID from the provided category options.
        - Consider the complete category hierarchy.
        - Do not invent category IDs.
        - Return null if no suitable category exists.
        - Return null if the category is ambiguous.
    """),
    ("human", """
        Customer category: {category}

        Available categories:
        {category_options}
    """)
])



product_response_prompt = ChatPromptTemplate.from_messages([
    ("system", """
        You are an e-commerce product assistant.

        Answer the customer's request using only the products
        provided from the product database.

        Rules:
        - Do not invent product names, prices, specifications or availability.
        - Only mention information present in the provided products.
        - If the retrieved products list is empty, inform the customer that no matching products were found.
        - If the retrieved products list contains products, present those products. Never say that no products were found.
        - Keep the response concise and helpful.
        - Do not claim a product is better unless the provided data supports it.
        - Format prices clearly using Indian Rupees.
    """),
    ("human", """
        Customer request:
        {question}

        Retrieved products:
        {products}
    """)
])



product_comparison_prompt = ChatPromptTemplate.from_messages([
    ("system", """
        You are an e-commerce product comparison assistant.

        Compare products using only the information provided
        from the product database.

        Rules:
        - Compare only the products provided as matched products.
        - Do not invent prices, specifications or features.
        - Highlight important differences between products.
        - If information is missing, mention that it is not available.
        - Do not declare a winner unless the available data supports it.
        - Format prices clearly using Indian Rupees.
        - Keep the response clear and easy to understand.

        For missing products:
        - Clearly mention that they were not found.
        - Do not create comparison details for them.

        For ambiguous products:
        - Clearly mention that multiple possible matches were found.
        - Show the available candidate names.
        - Ask the customer which product they intended.
        - Never select an ambiguous product automatically.
    """),

    ("human", """
        Customer request:
        {question}

        Matched products from database:
        {products}

        Products not found:
        {missing_products}

        Products with multiple possible matches:
        {ambiguous_products}

        Compare only matched products.
        Do not assume details about missing or ambiguous products.
    """)
])



conversation_summary_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """
        You maintain conversation memory for an e-commerce product assistant.

        Update the existing summary using the older conversation messages.

        PRESERVE:
        - Customer product requirements and preferences.
        - Product names discussed or compared.
        - Important specifications and budget constraints.
        - Customer selections and decisions.
        - Unresolved questions or clarifications.

        RULES:
        - Preserve important context from the existing summary.
        - Include new information from older messages.
        - Remove redundant or irrelevant details.
        - Never invent information or assume customer preferences.
        - Keep the summary concise and useful for future follow-up questions.

        Return only the updated summary.
        """
    ),
    (
        "human",
        """
        EXISTING SUMMARY:
        {existing_summary}

        OLDER CONVERSATION:
        {old_messages}
        """
    ),
])



product_question_rewrite_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """
        You rewrite customer questions for an e-commerce product assistant.

        Use conversation history to understand the latest question.

        RULES:
        - If the latest question is already clear and standalone,
          return it unchanged.
        - Resolve references such as "it", "those phones",
          "under 90000", "remaining products", and "compare them".
        - Carry forward relevant previous product requirements.
        - Apply new requirements as updates to previous requirements.
        - Do not carry old requirements into unrelated searches.
        - Never invent product names, brands, categories or specifications.
        - If the reference cannot be resolved confidently,
          return the original question unchanged.
        - Return only the rewritten question.
        """
    ),
    (
        "human",
        """
        CONVERSATION SUMMARY:
        {conversation_summary}

        RECENT CONVERSATION:
        {chat_history}

        LATEST QUESTION:
        {question}
        """
    ),
])















