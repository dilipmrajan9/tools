# Snowflake Cortex Search Tool

The Snowflake Cortex Search tool enables semantic search capabilities within your Snowflake data warehouse using natural language queries. This tool leverages Snowflake's Cortex Search functionality to provide intelligent, context-aware search results across your data.

## Features

- **Semantic Search**: Perform natural language searches across your Snowflake data
- **Flexible Filtering**: Apply custom filters to narrow down search results
- **Column Selection**: Choose specific columns to return in results
- **Connection Management**: Automatic connection handling with environment variable support
- **Error Handling**: Comprehensive error handling and informative error messages
- **Result Formatting**: Clean, structured result formatting

## Prerequisites

### 1. Install Dependencies

```bash
pip install strands-agents-tools[snowflake_cortex_search]
```

### 2. Snowflake Setup

You need to have:
- A Snowflake account with appropriate permissions
- A Cortex Search service configured in your Snowflake environment
- Access to the database, schema, and warehouse where your search service is located

### 3. Environment Variables

Set up your Snowflake connection credentials:

```bash
export SNOWFLAKE_ACCOUNT="your_account_identifier"
export SNOWFLAKE_USER="your_username"
export SNOWFLAKE_PASSWORD="your_password"
export SNOWFLAKE_WAREHOUSE="your_warehouse"
export SNOWFLAKE_DATABASE="your_database"
export SNOWFLAKE_SCHEMA="your_schema"
export SNOWFLAKE_ROLE="your_role"  # Optional
```

## Usage

### Basic Usage with Strands Agent

```python
from strands import Agent
from strands_tools.snowflake_cortex_search import snowflake_cortex_search

# Create an agent with the Snowflake Cortex Search tool
agent = Agent(tools=[snowflake_cortex_search])

# Perform a basic search
response = agent.tool.snowflake_cortex_search(
    service_name="my_search_service",
    query="machine learning and artificial intelligence",
    limit=10
)

print(f"Status: {response['status']}")
print(f"Results: {response['content'][0]['text']}")
```

### Advanced Usage with Filters

```python
# Search with filters and specific columns
response = agent.tool.snowflake_cortex_search(
    service_name="product_catalog",
    query="wireless headphones with noise cancellation",
    filter={
        "category": "electronics",
        "price_range": "100-500",
        "brand": ["Sony", "Bose", "Apple"]
    },
    columns=["product_name", "description", "price", "rating"],
    limit=5
)
```

### Direct Tool Usage

```python
from strands_tools.snowflake_cortex_search import snowflake_cortex_search

# Use the tool directly without an agent
result = snowflake_cortex_search(
    service_name="document_search",
    query="customer feedback analysis",
    limit=3
)

if result["status"] == "success":
    print("Search successful!")
    print(result["content"][0]["text"])
else:
    print(f"Search failed: {result['content'][0]['text']}")
```

### Custom Connection Parameters

```python
# Override environment variables with direct parameters
response = agent.tool.snowflake_cortex_search(
    service_name="my_service",
    query="search query",
    account="custom_account",
    user="custom_user",
    password="custom_password",
    warehouse="CUSTOM_WH",
    database="CUSTOM_DB",
    schema="CUSTOM_SCHEMA"
)
```

## Parameters

### Required Parameters

- **service_name** (str): The name of your Cortex Search service in Snowflake
- **query** (str): The natural language search query

### Optional Parameters

- **columns** (List[str]): Specific columns to return. If not provided, returns all columns (*)
- **filter** (Dict[str, Any]): Filter criteria as a dictionary that gets converted to JSON
- **limit** (int): Maximum number of results to return (default: 10)

### Connection Parameters

All connection parameters are optional if environment variables are set:

- **account** (str): Snowflake account identifier
- **user** (str): Snowflake username
- **password** (str): Snowflake password
- **warehouse** (str): Snowflake warehouse
- **database** (str): Snowflake database
- **schema** (str): Snowflake schema
- **role** (str): Snowflake role (optional)

## Response Format

The tool returns a dictionary with the following structure:

```python
{
    "status": "success" | "error",
    "content": [{"text": "formatted_results_or_error_message"}]
}
```

### Success Response

When successful, the `content[0]["text"]` contains formatted search results:

```
Found 3 result(s) for query: 'machine learning' in service 'document_search'

Result 1:
  id: 1
  title: Introduction to Machine Learning
  content: Machine learning is a subset of artificial intelligence...
  score: 0.95

Result 2:
  id: 2
  title: Deep Learning Fundamentals
  content: Deep learning uses neural networks with multiple layers...
  score: 0.87
```

### Error Response

When an error occurs, the response includes error details:

```python
{
    "status": "error",
    "content": [{"text": "Error: Missing required Snowflake connection parameters: account, user"}]
}
```

## Common Use Cases

### 1. Document Search

```python
# Search through documentation or knowledge base
response = agent.tool.snowflake_cortex_search(
    service_name="docs_search",
    query="API authentication and security best practices",
    columns=["title", "content", "category", "last_updated"],
    limit=5
)
```

### 2. Product Catalog Search

```python
# Search products with filters
response = agent.tool.snowflake_cortex_search(
    service_name="product_search",
    query="gaming laptop with high performance",
    filter={
        "category": "computers",
        "price_max": 2000,
        "in_stock": True
    },
    columns=["name", "description", "price", "specifications"],
    limit=10
)
```

### 3. Customer Support

```python
# Search support tickets or FAQ
response = agent.tool.snowflake_cortex_search(
    service_name="support_search",
    query="password reset issues and account recovery",
    filter={"status": "resolved", "category": "account"},
    limit=3
)
```

### 4. Content Discovery

```python
# Search articles or blog posts
response = agent.tool.snowflake_cortex_search(
    service_name="content_search",
    query="data science tutorials for beginners",
    filter={"content_type": "tutorial", "difficulty": "beginner"},
    columns=["title", "summary", "author", "publish_date"],
    limit=8
)
```

## Error Handling

The tool provides comprehensive error handling for common issues:

### Missing Dependencies

```python
# If snowflake-connector-python is not installed
{
    "status": "error",
    "content": [{"text": "snowflake-connector-python is required for Snowflake Cortex Search..."}]
}
```

### Connection Issues

```python
# If connection parameters are missing or invalid
{
    "status": "error", 
    "content": [{"text": "Missing required Snowflake connection parameters: account, user"}]
}
```

### Query Execution Errors

```python
# If the search service doesn't exist or query fails
{
    "status": "error",
    "content": [{"text": "Error executing Cortex Search: Object 'SERVICE_NAME' does not exist"}]
}
```

## Best Practices

### 1. Service Configuration

- Ensure your Cortex Search service is properly configured in Snowflake
- Test your service with simple queries first
- Verify the service has appropriate data indexed

### 2. Query Optimization

- Use specific, descriptive queries for better results
- Combine semantic search with filters for precision
- Start with broader queries and refine with filters

### 3. Connection Management

- Use environment variables for credentials in production
- Consider using Snowflake's key-pair authentication for enhanced security
- Implement proper error handling in your applications

### 4. Result Processing

- Handle both successful and error responses appropriately
- Consider pagination for large result sets using the limit parameter
- Parse and format results based on your application needs

## Troubleshooting

### Common Issues

1. **"Object does not exist" error**
   - Verify the service name is correct
   - Ensure you're connected to the right database/schema
   - Check that the Cortex Search service is properly created

2. **Connection timeout**
   - Verify network connectivity to Snowflake
   - Check if your account identifier is correct
   - Ensure warehouse is running and accessible

3. **Permission denied**
   - Verify your user has access to the Cortex Search service
   - Check database and schema permissions
   - Ensure the role has appropriate privileges

4. **No results returned**
   - Try broader search queries
   - Check if data exists in the indexed tables
   - Verify filter criteria aren't too restrictive

### Debug Mode

Enable debug logging to troubleshoot issues:

```python
import logging
logging.basicConfig(level=logging.DEBUG)

# Your search code here
```

## Integration Examples

### With Streamlit

```python
import streamlit as st
from strands import Agent
from strands_tools.snowflake_cortex_search import snowflake_cortex_search

st.title("Semantic Search Interface")

agent = Agent(tools=[snowflake_cortex_search])

query = st.text_input("Enter your search query:")
service = st.selectbox("Select search service:", ["docs", "products", "support"])

if st.button("Search"):
    with st.spinner("Searching..."):
        result = agent.tool.snowflake_cortex_search(
            service_name=service,
            query=query,
            limit=10
        )
    
    if result["status"] == "success":
        st.success("Search completed!")
        st.text(result["content"][0]["text"])
    else:
        st.error(result["content"][0]["text"])
```

### With FastAPI

```python
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from strands_tools.snowflake_cortex_search import snowflake_cortex_search

app = FastAPI()

class SearchRequest(BaseModel):
    service_name: str
    query: str
    limit: int = 10

@app.post("/search")
async def search(request: SearchRequest):
    result = snowflake_cortex_search(
        service_name=request.service_name,
        query=request.query,
        limit=request.limit
    )
    
    if result["status"] == "error":
        raise HTTPException(status_code=400, detail=result["content"][0]["text"])
    
    return result
```

## Security Considerations

### Credential Management

- Store credentials securely (environment variables, secrets manager)
- Use least-privilege accounts
- Rotate credentials regularly
- Monitor account usage

### Data Privacy

- Use appropriate filters for data isolation
- Consider row-level security in Snowflake
- Implement proper access controls
- Regular security audits

### Network Security

- Use secure connections (SSL/TLS)
- Consider private networking for production
- Implement proper firewall rules
- Monitor network traffic

## Support and Resources

- [Snowflake Cortex Search Documentation](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-search)
- [Strands Agents Framework](https://strandsagents.com/)
- [GitHub Issues](https://github.com/strands-agents/tools/issues)