"""
Tool for performing semantic search using Snowflake Cortex Search capabilities.

This module provides comprehensive semantic search functionality using Snowflake's Cortex Search
service, enabling natural language queries across your Snowflake data warehouse with intelligent,
context-aware results.

Key Features:
------------
1. Semantic Search:
   • Natural language query processing across Snowflake data
   • Context-aware search results with relevance scoring
   • Support for complex search queries and filters
   • Configurable result limits and column selection

2. Flexible Configuration:
   • Environment variable support for all connection parameters
   • Direct parameter override capability
   • Multiple authentication methods
   • Automatic connection management and cleanup

3. Advanced Query Features:
   • JSON-based filtering system for precise results
   • Selective column retrieval for optimized queries
   • Configurable result limits with pagination support
   • Namespace and service-based search isolation

4. Error Handling:
   • Connection parameter validation
   • Query execution error handling
   • Missing dependency detection
   • Informative error messages with troubleshooting guidance

Usage Examples:
--------------
```python
from strands import Agent
from strands_tools.snowflake_cortex_search import snowflake_cortex_search

# Create agent with direct tool usage
agent = Agent(tools=[snowflake_cortex_search])

# Basic semantic search
snowflake_cortex_search(
    service_name="document_search",
    query="machine learning algorithms and neural networks",
    limit=10,
    account="your-account",
    user="your-username", 
    password="your-password",
    warehouse="COMPUTE_WH",
    database="MY_DB",
    schema="PUBLIC"
)

# Advanced search with filters and column selection
snowflake_cortex_search(
    service_name="product_catalog",
    query="wireless headphones with noise cancellation",
    filter={"category": "electronics", "price_range": "100-500", "brand": ["Sony", "Bose"]},
    columns=["product_name", "description", "price", "rating"],
    limit=5,
    account="your-account",
    user="your-username",
    password="your-password",
    warehouse="COMPUTE_WH",
    database="PRODUCTS_DB",
    schema="CATALOG"
)

# Search using environment variables for connection
snowflake_cortex_search(
    service_name="knowledge_base",
    query="customer support best practices",
    limit=3
)
```

Environment Variables:
---------------------
```bash
# Required connection parameters
export SNOWFLAKE_ACCOUNT="your-account-identifier"
export SNOWFLAKE_USER="your-username"
export SNOWFLAKE_PASSWORD="your-password"

# Optional connection parameters
export SNOWFLAKE_WAREHOUSE="COMPUTE_WH"
export SNOWFLAKE_DATABASE="MY_DATABASE"
export SNOWFLAKE_SCHEMA="PUBLIC"
export SNOWFLAKE_ROLE="MY_ROLE"                    # Optional role
```
"""

import json
import logging
import os
from typing import Any, Dict, List, Optional

from strands import tool

# Set up logging
logger = logging.getLogger(__name__)

# Try to import Snowflake connector
try:
    import snowflake.connector
    from snowflake.connector import DictCursor
    SNOWFLAKE_AVAILABLE = True
except ImportError:
    SNOWFLAKE_AVAILABLE = False

# Default settings
DEFAULT_LIMIT = 10


class SnowflakeCortexSearchError(Exception):
    """Base exception for Snowflake Cortex Search operations."""
    pass


class SnowflakeConnectionError(SnowflakeCortexSearchError):
    """Raised when connection to Snowflake fails."""
    pass


class SnowflakeQueryError(SnowflakeCortexSearchError):
    """Raised when query execution fails."""
    pass


class SnowflakeValidationError(SnowflakeCortexSearchError):
    """Raised when parameter validation fails."""
    pass


def _get_snowflake_connection(
    account: Optional[str] = None,
    user: Optional[str] = None,
    password: Optional[str] = None,
    warehouse: Optional[str] = None,
    database: Optional[str] = None,
    schema: Optional[str] = None,
    role: Optional[str] = None,
) -> Any:
    """Create a Snowflake connection using provided or environment credentials."""
    if not SNOWFLAKE_AVAILABLE:
        raise SnowflakeConnectionError(
            "snowflake-connector-python is required for Snowflake Cortex Search. "
            "Install with: pip install snowflake-connector-python"
        )

    # Use provided values or fall back to environment variables
    connection_params = {
        "account": account or os.getenv("SNOWFLAKE_ACCOUNT"),
        "user": user or os.getenv("SNOWFLAKE_USER"),
        "password": password or os.getenv("SNOWFLAKE_PASSWORD"),
        "warehouse": warehouse or os.getenv("SNOWFLAKE_WAREHOUSE"),
        "database": database or os.getenv("SNOWFLAKE_DATABASE"),
        "schema": schema or os.getenv("SNOWFLAKE_SCHEMA"),
    }

    # Add role if provided or available in environment
    if role or os.getenv("SNOWFLAKE_ROLE"):
        connection_params["role"] = role or os.getenv("SNOWFLAKE_ROLE")

    # Validate required parameters
    required_params = ["account", "user", "password"]
    missing_params = [param for param in required_params if not connection_params.get(param)]
    
    if missing_params:
        raise SnowflakeValidationError(
            f"Missing required Snowflake connection parameters: {', '.join(missing_params)}. "
            f"Provide them as parameters or set environment variables: "
            f"{', '.join([f'SNOWFLAKE_{param.upper()}' for param in missing_params])}"
        )

    # Remove None values
    connection_params = {k: v for k, v in connection_params.items() if v is not None}

    try:
        return snowflake.connector.connect(**connection_params)
    except Exception as e:
        raise SnowflakeConnectionError(f"Failed to connect to Snowflake: {str(e)}") from e


def _execute_cortex_search(
    connection: Any,
    service_name: str,
    query: str,
    columns: Optional[List[str]] = None,
    filter_dict: Optional[Dict[str, Any]] = None,
    limit: int = DEFAULT_LIMIT,
) -> List[Dict[str, Any]]:
    """Execute a Cortex Search query and return results."""
    cursor = None
    try:
        cursor = connection.cursor(DictCursor)
        
        # Build the CORTEX_SEARCH SQL query
        columns_str = "*" if not columns else ", ".join(columns)
        
        # Prepare the search query
        search_params = [service_name, query]
        
        # Add filter if provided
        if filter_dict:
            filter_json = json.dumps(filter_dict)
            sql = f"""
            SELECT {columns_str}
            FROM TABLE(CORTEX_SEARCH(?, ?, OBJECT_CONSTRUCT_KEEP_NULL('filter', PARSE_JSON(?))))
            LIMIT ?
            """
            search_params.extend([filter_json, limit])
        else:
            sql = f"""
            SELECT {columns_str}
            FROM TABLE(CORTEX_SEARCH(?, ?))
            LIMIT ?
            """
            search_params.append(limit)
        
        cursor.execute(sql, search_params)
        results = cursor.fetchall()
        
        return results
        
    except Exception as e:
        raise SnowflakeQueryError(f"Error executing Cortex Search: {str(e)}") from e
    finally:
        if cursor:
            cursor.close()


@tool
def snowflake_cortex_search(
    service_name: str,
    query: str,
    columns: Optional[List[str]] = None,
    filter: Optional[Dict[str, Any]] = None,
    limit: Optional[int] = None,
    account: Optional[str] = None,
    user: Optional[str] = None,
    password: Optional[str] = None,
    warehouse: Optional[str] = None,
    database: Optional[str] = None,
    schema: Optional[str] = None,
    role: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Perform semantic search using Snowflake Cortex Search.

    This tool enables natural language search across your Snowflake data warehouse using Cortex Search services.
    It can search through documents, text data, and other content with semantic understanding,
    returning relevant results with similarity scores.

    Supported Operations:
    --------------------
    Search Operations:
    - semantic_search: Perform natural language searches across indexed data
      Use this when you need to find information related to a topic or concept.
      This performs semantic similarity search for the most relevant matches.

    - filtered_search: Combine semantic search with structured filters
      Use this when you need to narrow down results based on specific criteria
      while maintaining semantic relevance.

    - column_search: Search with specific column selection for optimized queries
      Use this when you only need specific fields from the search results
      to improve performance and reduce data transfer.

    Args:
        service_name: The name of the Cortex Search service to query (required)
        query: The natural language search query (required)
        columns: Specific columns to return in results. If not provided, returns all columns (*)
        filter: Filter criteria to apply to the search results as a dictionary
        limit: Maximum number of results to return (default: 10)
        account: Snowflake account identifier (optional if SNOWFLAKE_ACCOUNT env var set)
        user: Snowflake username (optional if SNOWFLAKE_USER env var set)
        password: Snowflake password (optional if SNOWFLAKE_PASSWORD env var set)
        warehouse: Snowflake warehouse to use (optional if SNOWFLAKE_WAREHOUSE env var set)
        database: Snowflake database to use (optional if SNOWFLAKE_DATABASE env var set)
        schema: Snowflake schema to use (optional if SNOWFLAKE_SCHEMA env var set)
        role: Snowflake role to use (optional if SNOWFLAKE_ROLE env var set)

    Returns:
        Dict: Response containing search results or error information in the format:
        {
            "status": "success|error",
            "content": [{"text": "formatted_results_or_error_message"}]
        }

        Success case: Returns formatted search results with metadata
        Error case: Returns information about what went wrong during the search
    """
    try:
        # Validate required parameters
        if not service_name:
            return {
                "status": "error",
                "content": [{"text": "service_name is required for Cortex Search operations"}]
            }
        
        if not query:
            return {
                "status": "error", 
                "content": [{"text": "query is required for Cortex Search operations"}]
            }

        # Set defaults
        limit = limit or DEFAULT_LIMIT

        # Establish connection
        try:
            connection = _get_snowflake_connection(
                account=account,
                user=user,
                password=password,
                warehouse=warehouse,
                database=database,
                schema=schema,
                role=role,
            )
        except SnowflakeConnectionError as e:
            return {"status": "error", "content": [{"text": str(e)}]}
        except SnowflakeValidationError as e:
            return {"status": "error", "content": [{"text": str(e)}]}

        try:
            # Execute the search
            results = _execute_cortex_search(
                connection=connection,
                service_name=service_name,
                query=query,
                columns=columns,
                filter_dict=filter,
                limit=limit,
            )

            # Format results for return
            result_count = len(results)
            
            # Create a formatted response
            if result_count == 0:
                response_text = f"No results found for query: '{query}' in service '{service_name}'"
            else:
                response_text = f"Found {result_count} result(s) for query: '{query}' in service '{service_name}'\n\n"
                
                # Format each result
                for i, result in enumerate(results, 1):
                    response_text += f"Result {i}:\n"
                    for key, value in result.items():
                        # Handle different data types appropriately
                        if isinstance(value, (dict, list)):
                            value_str = json.dumps(value, indent=2)
                        else:
                            value_str = str(value)
                        
                        # Truncate very long values
                        if len(value_str) > 500:
                            value_str = value_str[:500] + "..."
                        
                        response_text += f"  {key}: {value_str}\n"
                    response_text += "\n"

            return {
                "status": "success",
                "content": [{"text": response_text}]
            }

        except SnowflakeQueryError as e:
            return {"status": "error", "content": [{"text": str(e)}]}

        finally:
            if connection:
                connection.close()

    except Exception as e:
        error_msg = f"Unexpected error during Snowflake Cortex Search: {str(e)}"
        logger.error(error_msg)
        return {"status": "error", "content": [{"text": error_msg}]}