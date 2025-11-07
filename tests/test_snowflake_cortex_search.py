"""
Tests for the snowflake_cortex_search tool.
"""

import json
import os
from unittest import mock
from unittest.mock import MagicMock

import pytest
from strands import Agent

from src.strands_tools.snowflake_cortex_search import snowflake_cortex_search


@pytest.fixture
def mock_snowflake_connector():
    """Mock Snowflake connector to avoid actual connections."""
    with mock.patch("src.strands_tools.snowflake_cortex_search.snowflake") as mock_sf:
        # Create mock connection and cursor
        mock_connection = MagicMock()
        mock_cursor = MagicMock()
        
        # Configure snowflake.connector.connect to return our mock connection
        mock_sf.connector.connect.return_value = mock_connection
        
        # Configure connection.cursor to return our mock cursor
        mock_connection.cursor.return_value = mock_cursor
        
        yield {
            "snowflake": mock_sf,
            "connection": mock_connection,
            "cursor": mock_cursor,
        }


@pytest.fixture
def agent(mock_snowflake_connector):
    """Create an agent with the snowflake_cortex_search tool."""
    return Agent(tools=[snowflake_cortex_search])


@pytest.fixture
def config():
    """Configuration parameters for testing."""
    return {
        "account": "test-account",
        "user": "test-user",
        "password": "test-password",
        "warehouse": "TEST_WH",
        "database": "TEST_DB",
        "schema": "PUBLIC",
    }


def test_missing_snowflake_connector():
    """Test tool behavior when snowflake-connector-python is not installed."""
    with mock.patch("src.strands_tools.snowflake_cortex_search.SNOWFLAKE_AVAILABLE", False):
        agent = Agent(tools=[snowflake_cortex_search])
        
        result = agent.tool.snowflake_cortex_search(
            service_name="test_service",
            query="test query"
        )
        
        assert result["status"] == "error"
        assert "snowflake-connector-python is required" in result["content"][0]["text"]


def test_missing_required_parameters(mock_snowflake_connector):
    """Test tool with missing required parameters."""
    agent = Agent(tools=[snowflake_cortex_search])
    
    # Test missing service_name
    result = agent.tool.snowflake_cortex_search(query="test query")
    assert result["status"] == "error"
    assert "service_name is required" in result["content"][0]["text"]
    
    # Test missing query
    result = agent.tool.snowflake_cortex_search(service_name="test_service")
    assert result["status"] == "error"
    assert "query is required" in result["content"][0]["text"]


def test_missing_connection_parameters(mock_snowflake_connector):
    """Test tool with missing connection parameters."""
    agent = Agent(tools=[snowflake_cortex_search])
    
    # Clear environment variables
    env_vars = ["SNOWFLAKE_ACCOUNT", "SNOWFLAKE_USER", "SNOWFLAKE_PASSWORD"]
    with mock.patch.dict(os.environ, {var: "" for var in env_vars}, clear=False):
        result = agent.tool.snowflake_cortex_search(
            service_name="test_service",
            query="test query"
        )
        
        assert result["status"] == "error"
        assert "Missing required Snowflake connection parameters" in result["content"][0]["text"]


def test_connection_failure(mock_snowflake_connector):
    """Test tool with connection failure."""
    agent = Agent(tools=[snowflake_cortex_search])
    
    # Configure mock to raise connection error
    mock_snowflake_connector["snowflake"].connector.connect.side_effect = Exception("Connection failed")
    
    result = agent.tool.snowflake_cortex_search(
        service_name="test_service",
        query="test query",
        account="test-account",
        user="test-user",
        password="test-password"
    )
    
    assert result["status"] == "error"
    assert "Failed to connect to Snowflake" in result["content"][0]["text"]


def test_successful_search(mock_snowflake_connector, config):
    """Test successful search execution."""
    agent = Agent(tools=[snowflake_cortex_search])
    
    # Mock search results
    mock_results = [
        {
            "id": 1,
            "content": "Machine learning is a subset of AI",
            "score": 0.95,
            "metadata": {"category": "AI"}
        },
        {
            "id": 2,
            "content": "Deep learning uses neural networks",
            "score": 0.87,
            "metadata": {"category": "AI"}
        }
    ]
    mock_snowflake_connector["cursor"].fetchall.return_value = mock_results
    
    result = agent.tool.snowflake_cortex_search(
        service_name="test_service",
        query="machine learning",
        limit=5,
        **config
    )
    
    # Verify the result
    assert result["status"] == "success"
    assert "Found 2 result(s)" in result["content"][0]["text"]
    assert "machine learning" in result["content"][0]["text"]
    assert "test_service" in result["content"][0]["text"]
    
    # Verify connection was established correctly
    mock_snowflake_connector["snowflake"].connector.connect.assert_called_once()
    
    # Verify cursor was used correctly
    mock_snowflake_connector["connection"].cursor.assert_called_once()
    mock_snowflake_connector["cursor"].execute.assert_called_once()
    mock_snowflake_connector["cursor"].fetchall.assert_called_once()
    mock_snowflake_connector["cursor"].close.assert_called_once()
    mock_snowflake_connector["connection"].close.assert_called_once()


def test_search_with_filter(mock_snowflake_connector, config):
    """Test search with filter parameters."""
    agent = Agent(tools=[snowflake_cortex_search])
    
    mock_snowflake_connector["cursor"].fetchall.return_value = []
    
    filter_dict = {"category": "electronics", "price_min": 100}
    result = agent.tool.snowflake_cortex_search(
        service_name="product_search",
        query="wireless headphones",
        filter=filter_dict,
        columns=["name", "price"],
        limit=10,
        **config
    )
    
    # Verify the result
    assert result["status"] == "success"
    
    # Verify SQL was called with filter
    mock_snowflake_connector["cursor"].execute.assert_called_once()
    call_args = mock_snowflake_connector["cursor"].execute.call_args[0]
    assert "PARSE_JSON" in call_args[0]  # Filter should be in SQL
    assert json.dumps(filter_dict) in call_args[1]  # Filter JSON should be in parameters


def test_search_no_results(mock_snowflake_connector, config):
    """Test search that returns no results."""
    agent = Agent(tools=[snowflake_cortex_search])
    
    mock_snowflake_connector["cursor"].fetchall.return_value = []
    
    result = agent.tool.snowflake_cortex_search(
        service_name="test_service",
        query="nonexistent query",
        **config
    )
    
    # Verify the result
    assert result["status"] == "success"
    assert "No results found" in result["content"][0]["text"]


def test_query_execution_error(mock_snowflake_connector, config):
    """Test behavior when query execution fails."""
    agent = Agent(tools=[snowflake_cortex_search])
    
    # Make cursor execution fail
    mock_snowflake_connector["cursor"].execute.side_effect = Exception("Query execution failed")
    
    result = agent.tool.snowflake_cortex_search(
        service_name="test_service",
        query="test query",
        **config
    )
    
    # Verify the result
    assert result["status"] == "error"
    assert "Error executing Cortex Search" in result["content"][0]["text"]
    
    # Verify cleanup was called
    mock_snowflake_connector["cursor"].close.assert_called_once()
    mock_snowflake_connector["connection"].close.assert_called_once()


def test_direct_connection_parameters(mock_snowflake_connector):
    """Test using direct connection parameters instead of environment variables."""
    agent = Agent(tools=[snowflake_cortex_search])
    
    mock_snowflake_connector["cursor"].fetchall.return_value = []
    
    result = agent.tool.snowflake_cortex_search(
        service_name="test_service",
        query="test query",
        account="direct_account",
        user="direct_user",
        password="direct_password",
        warehouse="DIRECT_WH",
        database="DIRECT_DB",
        schema="DIRECT_SCHEMA",
        role="DIRECT_ROLE"
    )
    
    # Verify connection was called with direct parameters
    mock_snowflake_connector["snowflake"].connector.connect.assert_called_once()
    call_kwargs = mock_snowflake_connector["snowflake"].connector.connect.call_args[1]
    assert call_kwargs["account"] == "direct_account"
    assert call_kwargs["user"] == "direct_user"
    assert call_kwargs["password"] == "direct_password"
    assert call_kwargs["warehouse"] == "DIRECT_WH"
    assert call_kwargs["database"] == "DIRECT_DB"
    assert call_kwargs["schema"] == "DIRECT_SCHEMA"
    assert call_kwargs["role"] == "DIRECT_ROLE"
    
    assert result["status"] == "success"


def test_environment_variable_defaults(mock_snowflake_connector):
    """Test that environment variables are used for defaults."""
    agent = Agent(tools=[snowflake_cortex_search])
    
    with mock.patch.dict(
        os.environ,
        {
            "SNOWFLAKE_ACCOUNT": "env-account",
            "SNOWFLAKE_USER": "env-user",
            "SNOWFLAKE_PASSWORD": "env-password",
            "SNOWFLAKE_WAREHOUSE": "ENV_WH",
            "SNOWFLAKE_DATABASE": "ENV_DB",
            "SNOWFLAKE_SCHEMA": "ENV_SCHEMA",
            "SNOWFLAKE_ROLE": "ENV_ROLE",
        },
    ):
        mock_snowflake_connector["cursor"].fetchall.return_value = []
        
        # Call tool without explicit parameters (should use env vars)
        result = agent.tool.snowflake_cortex_search(
            service_name="test_service",
            query="test query"
        )
        
        # Verify success (means env vars were used correctly)
        assert result["status"] == "success"
        
        # Verify connection was called with env var values
        mock_snowflake_connector["snowflake"].connector.connect.assert_called_once()
        call_kwargs = mock_snowflake_connector["snowflake"].connector.connect.call_args[1]
        assert call_kwargs["account"] == "env-account"
        assert call_kwargs["user"] == "env-user"
        assert call_kwargs["password"] == "env-password"


def test_agent_tool_usage(mock_snowflake_connector):
    """Test using the snowflake_cortex_search tool through agent.tool pattern."""
    mock_snowflake_connector["cursor"].fetchall.return_value = []
    
    # Create agent with direct tool usage - this demonstrates the standard pattern
    agent = Agent(tools=[snowflake_cortex_search])
    
    # Test calling the tool through agent.tool with configuration parameters
    result = agent.tool.snowflake_cortex_search(
        service_name="test_service",
        query="test query",
        account="test-account",
        user="test-user",
        password="test-password",
        warehouse="TEST_WH",
        database="TEST_DB",
        schema="PUBLIC"
    )
    
    # Verify success response
    assert result["status"] == "success"
    
    # Verify connection was established
    mock_snowflake_connector["snowflake"].connector.connect.assert_called_once()
    mock_snowflake_connector["cursor"].execute.assert_called_once()


def test_column_selection(mock_snowflake_connector, config):
    """Test search with specific column selection."""
    agent = Agent(tools=[snowflake_cortex_search])
    
    mock_snowflake_connector["cursor"].fetchall.return_value = [
        {"name": "Product A", "price": 100},
        {"name": "Product B", "price": 200}
    ]
    
    result = agent.tool.snowflake_cortex_search(
        service_name="product_search",
        query="products",
        columns=["name", "price"],
        **config
    )
    
    # Verify success
    assert result["status"] == "success"
    assert "Found 2 result(s)" in result["content"][0]["text"]
    
    # Verify SQL was called with specific columns
    mock_snowflake_connector["cursor"].execute.assert_called_once()
    call_args = mock_snowflake_connector["cursor"].execute.call_args[0]
    assert "name, price" in call_args[0]  # Specific columns should be in SQL


def test_limit_parameter(mock_snowflake_connector, config):
    """Test search with custom limit parameter."""
    agent = Agent(tools=[snowflake_cortex_search])
    
    mock_snowflake_connector["cursor"].fetchall.return_value = []
    
    result = agent.tool.snowflake_cortex_search(
        service_name="test_service",
        query="test query",
        limit=25,
        **config
    )
    
    # Verify success
    assert result["status"] == "success"
    
    # Verify SQL was called with custom limit
    mock_snowflake_connector["cursor"].execute.assert_called_once()
    call_args = mock_snowflake_connector["cursor"].execute.call_args[0]
    assert 25 in call_args[1]  # Custom limit should be in parameters


def test_complex_filter_scenarios(mock_snowflake_connector, config):
    """Test search with complex filter scenarios."""
    agent = Agent(tools=[snowflake_cortex_search])
    
    mock_snowflake_connector["cursor"].fetchall.return_value = []
    
    # Test complex nested filter
    complex_filter = {
        "category": "electronics",
        "price_range": {"min": 100, "max": 500},
        "brands": ["Sony", "Bose", "Apple"],
        "features": {
            "wireless": True,
            "noise_cancellation": True
        }
    }
    
    result = agent.tool.snowflake_cortex_search(
        service_name="product_search",
        query="headphones",
        filter=complex_filter,
        **config
    )
    
    # Verify success
    assert result["status"] == "success"
    
    # Verify filter was properly serialized
    mock_snowflake_connector["cursor"].execute.assert_called_once()
    call_args = mock_snowflake_connector["cursor"].execute.call_args[0]
    assert json.dumps(complex_filter) in call_args[1]


def test_large_result_handling(mock_snowflake_connector, config):
    """Test handling of large result sets."""
    agent = Agent(tools=[snowflake_cortex_search])
    
    # Create a large result with long content
    large_content = "x" * 1000  # 1000 character string
    mock_results = [
        {
            "id": 1,
            "content": large_content,
            "metadata": {"type": "large_document"}
        }
    ]
    mock_snowflake_connector["cursor"].fetchall.return_value = mock_results
    
    result = agent.tool.snowflake_cortex_search(
        service_name="test_service",
        query="test query",
        **config
    )
    
    # Verify success and truncation
    assert result["status"] == "success"
    assert "Found 1 result(s)" in result["content"][0]["text"]
    # Content should be truncated with "..."
    assert "..." in result["content"][0]["text"]


def test_json_metadata_handling(mock_snowflake_connector, config):
    """Test handling of JSON metadata in results."""
    agent = Agent(tools=[snowflake_cortex_search])
    
    # Result with complex JSON metadata
    mock_results = [
        {
            "id": 1,
            "content": "Test content",
            "metadata": {
                "tags": ["ai", "ml", "data"],
                "scores": {"relevance": 0.95, "quality": 0.87},
                "nested": {"level1": {"level2": "value"}}
            }
        }
    ]
    mock_snowflake_connector["cursor"].fetchall.return_value = mock_results
    
    result = agent.tool.snowflake_cortex_search(
        service_name="test_service",
        query="test query",
        **config
    )
    
    # Verify success and JSON formatting
    assert result["status"] == "success"
    assert "Found 1 result(s)" in result["content"][0]["text"]
    # JSON should be properly formatted in the response
    assert '"tags"' in result["content"][0]["text"]
    assert '"relevance"' in result["content"][0]["text"]


def test_error_handling_scenarios(mock_snowflake_connector, config):
    """Test comprehensive error handling scenarios."""
    agent = Agent(tools=[snowflake_cortex_search])
    
    # Test various error scenarios
    error_scenarios = [
        (Exception("Service not found"), "Error executing Cortex Search"),
        (Exception("Invalid query syntax"), "Error executing Cortex Search"),
        (Exception("Permission denied"), "Error executing Cortex Search"),
    ]
    
    for exception, expected_error in error_scenarios:
        # Reset mock
        mock_snowflake_connector["cursor"].execute.side_effect = exception
        
        result = agent.tool.snowflake_cortex_search(
            service_name="test_service",
            query="test query",
            **config
        )
        
        assert result["status"] == "error"
        assert expected_error in result["content"][0]["text"]
        
        # Reset for next test
        mock_snowflake_connector["cursor"].execute.side_effect = None


def test_configuration_dictionary_pattern(mock_snowflake_connector):
    """Test using configuration dictionary for cleaner code."""
    agent = Agent(tools=[snowflake_cortex_search])
    
    mock_snowflake_connector["cursor"].fetchall.return_value = []
    
    # Create configuration dictionary
    config = {
        "account": "test-account",
        "user": "test-user",
        "password": "test-password",
        "warehouse": "TEST_WH",
        "database": "TEST_DB",
        "schema": "PUBLIC",
    }
    
    # Use config dictionary
    result = agent.tool.snowflake_cortex_search(
        service_name="test_service",
        query="test query",
        **config
    )
    
    # Verify success
    assert result["status"] == "success"
    assert "No results found" in result["content"][0]["text"]


def test_multiple_service_usage(mock_snowflake_connector, config):
    """Test using different Cortex Search services."""
    agent = Agent(tools=[snowflake_cortex_search])
    
    mock_snowflake_connector["cursor"].fetchall.return_value = []
    
    # Test different services
    services = ["document_search", "product_catalog", "customer_support"]
    
    for service in services:
        result = agent.tool.snowflake_cortex_search(
            service_name=service,
            query=f"test query for {service}",
            **config
        )
        
        assert result["status"] == "success"
        assert service in result["content"][0]["text"]


def test_unexpected_error_handling(mock_snowflake_connector, config):
    """Test handling of unexpected errors."""
    agent = Agent(tools=[snowflake_cortex_search])
    
    # Simulate an unexpected error during connection
    mock_snowflake_connector["snowflake"].connector.connect.side_effect = RuntimeError("Unexpected error")
    
    result = agent.tool.snowflake_cortex_search(
        service_name="test_service",
        query="test query",
        **config
    )
    
    assert result["status"] == "error"
    assert "Failed to connect to Snowflake" in result["content"][0]["text"]