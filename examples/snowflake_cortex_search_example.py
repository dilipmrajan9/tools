#!/usr/bin/env python3
"""
Example usage of Snowflake Cortex Search tool with Strands Agent.

This example demonstrates how to use the Snowflake Cortex Search tool to perform
semantic search operations on your Snowflake data.

Prerequisites:
1. Install required dependencies:
   pip install strands-agents-tools[snowflake_cortex_search]

2. Set up Snowflake environment variables:
   export SNOWFLAKE_ACCOUNT="your_account"
   export SNOWFLAKE_USER="your_username"
   export SNOWFLAKE_PASSWORD="your_password"
   export SNOWFLAKE_WAREHOUSE="your_warehouse"
   export SNOWFLAKE_DATABASE="your_database"
   export SNOWFLAKE_SCHEMA="your_schema"

3. Ensure you have a Cortex Search service set up in Snowflake
"""

import os
from strands import Agent
from strands_tools.snowflake_cortex_search import snowflake_cortex_search


def main():
    """Demonstrate Snowflake Cortex Search functionality."""
    
    # Check if required environment variables are set
    required_vars = [
        "SNOWFLAKE_ACCOUNT",
        "SNOWFLAKE_USER", 
        "SNOWFLAKE_PASSWORD",
        "SNOWFLAKE_WAREHOUSE",
        "SNOWFLAKE_DATABASE",
        "SNOWFLAKE_SCHEMA"
    ]
    
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    if missing_vars:
        print(f"❌ Missing required environment variables: {', '.join(missing_vars)}")
        print("\nPlease set the following environment variables:")
        for var in missing_vars:
            print(f"  export {var}='your_value'")
        return
    
    print("🔍 Snowflake Cortex Search Tool Example")
    print("=" * 50)
    
    # Create an agent with the Snowflake Cortex Search tool
    agent = Agent(tools=[snowflake_cortex_search])
    
    # Example 1: Basic semantic search
    print("\n📝 Example 1: Basic semantic search")
    print("-" * 30)
    
    try:
        response = agent.tool.snowflake_cortex_search(
            service_name="document_search",  # Replace with your service name
            query="machine learning algorithms and neural networks",
            limit=5
        )
        
        if response["status"] == "success":
            print("✅ Search completed successfully!")
            print(f"📄 Results:\n{response['content'][0]['text']}")
        else:
            print(f"❌ Search failed: {response['content'][0]['text']}")
            
    except Exception as e:
        print(f"❌ Error in basic search: {str(e)}")
    
    # Example 2: Search with filters
    print("\n📝 Example 2: Search with filters")
    print("-" * 30)
    
    try:
        response = agent.tool.snowflake_cortex_search(
            service_name="product_catalog",  # Replace with your service name
            query="wireless bluetooth headphones",
            filter={
                "category": "electronics",
                "price_range": "50-200",
                "brand": ["Sony", "Bose", "Apple"]
            },
            columns=["product_name", "description", "price", "rating"],
            limit=10
        )
        
        if response["status"] == "success":
            print("✅ Filtered search completed!")
            print(f"📄 Results:\n{response['content'][0]['text']}")
        else:
            print(f"❌ Filtered search failed: {response['content'][0]['text']}")
            
    except Exception as e:
        print(f"❌ Error in filtered search: {str(e)}")
    
    # Example 3: Using the agent conversationally
    print("\n📝 Example 3: Conversational search")
    print("-" * 30)
    
    try:
        # Use the agent to perform a search through natural language
        response = agent(
            "Search for documents about 'customer satisfaction and feedback analysis' "
            "in the customer_insights service, limit to 3 results"
        )
        print("✅ Conversational search completed!")
        print(f"🤖 Agent response: {response}")
        
    except Exception as e:
        print(f"❌ Error in conversational search: {str(e)}")
    
    # Example 4: Direct tool usage (without agent)
    print("\n📝 Example 4: Direct tool usage")
    print("-" * 30)
    
    try:
        result = snowflake_cortex_search(
            service_name="knowledge_base",  # Replace with your service name
            query="data privacy and security best practices",
            limit=3
        )
        
        if result["status"] == "success":
            print("✅ Direct tool usage successful!")
            print(f"📄 Results:\n{result['content'][0]['text']}")
        else:
            print(f"❌ Direct tool usage failed: {result['content'][0]['text']}")
            
    except Exception as e:
        print(f"❌ Error in direct tool usage: {str(e)}")
    
    # Example 5: Configuration dictionary pattern
    print("\n📝 Example 5: Configuration dictionary pattern")
    print("-" * 30)
    
    try:
        # Create configuration dictionary for reuse
        config = {
            "account": os.getenv("SNOWFLAKE_ACCOUNT"),
            "user": os.getenv("SNOWFLAKE_USER"),
            "password": os.getenv("SNOWFLAKE_PASSWORD"),
            "warehouse": os.getenv("SNOWFLAKE_WAREHOUSE"),
            "database": os.getenv("SNOWFLAKE_DATABASE"),
            "schema": os.getenv("SNOWFLAKE_SCHEMA"),
        }
        
        # Use config dictionary for multiple searches
        searches = [
            ("document_search", "artificial intelligence and machine learning"),
            ("product_catalog", "wireless gaming accessories"),
            ("support_knowledge", "account management and billing")
        ]
        
        for service, query in searches:
            result = agent.tool.snowflake_cortex_search(
                service_name=service,
                query=query,
                limit=2,
                **config
            )
            
            if result["status"] == "success":
                print(f"✅ Search in {service}: Found results")
            else:
                print(f"❌ Search in {service}: {result['content'][0]['text']}")
                
    except Exception as e:
        print(f"❌ Error in configuration pattern: {str(e)}")
    
    # Example 6: Error handling demonstration
    print("\n📝 Example 6: Error handling demonstration")
    print("-" * 30)
    
    try:
        # Intentionally use invalid service name to demonstrate error handling
        result = agent.tool.snowflake_cortex_search(
            service_name="nonexistent_service",
            query="test query"
        )
        
        if result["status"] == "error":
            print("✅ Error handling working correctly!")
            print(f"📄 Error message: {result['content'][0]['text']}")
        else:
            print("⚠️  Expected error but got success")
            
    except Exception as e:
        print(f"❌ Unexpected error in error handling demo: {str(e)}")
    
    print("\n" + "=" * 50)
    print("🎉 Snowflake Cortex Search examples completed!")
    print("\n💡 Tips:")
    print("- Replace service names with your actual Cortex Search services")
    print("- Adjust queries based on your data content")
    print("- Use filters to narrow down results effectively")
    print("- Experiment with different column selections")
    print("- Handle both success and error responses in your applications")


if __name__ == "__main__":
    main()