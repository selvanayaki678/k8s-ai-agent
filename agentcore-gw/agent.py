from strands import Agent
import logging
from strands.models import BedrockModel
from strands.tools.mcp.mcp_client import MCPClient
from mcp.client.streamable_http import streamablehttp_client 
import os
import requests
import json

# Configure logging
logging.basicConfig(level=logging.INFO)

CLIENT_ID = "2nist1p754n4c3vig2dvg88u38"
CLIENT_SECRET = "3e2do63tdk9ou7j04ekdopdi9c90qas0ip653jl5jdl7qc9r0fj"
TOKEN_URL = "https://us-east-18z2ixourg.auth.us-east-1.amazoncognito.com/oauth2/token"

def fetch_access_token(client_id, client_secret, token_url):
    response = requests.post(
        token_url,
        data=f"grant_type=client_credentials&client_id={client_id}&client_secret={client_secret}",
        headers={'Content-Type': 'application/x-www-form-urlencoded'}
    )
    return response.json()['access_token']

def create_streamable_http_transport(mcp_url: str, access_token: str):
    return streamablehttp_client(mcp_url, headers={"Authorization": f"Bearer {access_token}"})

def get_full_tools_list(client):
    """
    List tools w/ support for pagination
    """
    more_tools = True
    tools = []
    pagination_token = None
    while more_tools:
        tmp_tools = client.list_tools_sync(pagination_token=pagination_token)
        tools.extend(tmp_tools)
        if tmp_tools.pagination_token is None:
            more_tools = False
        else:
            pagination_token = tmp_tools.pagination_token
    return tools

def run_agent(mcp_url: str, access_token: str):
    try:
        print("🔗 Creating MCP client...")
        mcp_client = MCPClient(
            lambda: create_streamable_http_transport(mcp_url, access_token),
            startup_timeout=30
        )
        
        print("📡 Connecting to MCP server...")
        with mcp_client:
            print("✓ MCP client connected!")
            
            # Get tools
            tools = get_full_tools_list(mcp_client)
            print(f"✓ Found {len(tools)} tools: {[tool.tool_name for tool in tools]}")
            
            # Create Bedrock model with correct parameters
            print("🤖 Initializing Bedrock model...")
            bedrock_model = BedrockModel(
                model_id="us.anthropic.claude-sonnet-4-20250514-v1:0",  # Fixed model ID
                region_name="us-east-1"  # Added region
            )
            
            # Create agent
            print("✓ Creating agent...")
            agent = Agent(
                name="Strands Bedrock Agent",
                system_prompt=(
                    "You are a restruant Booking agent "
                    "Help users to check availabilty and book the table."
                ),
                model=bedrock_model,
                tools=tools
            )
            
            print("\n" + "="*60)
            print("🎉 Agent ready! Type your questions (or 'exit' to quit)")
            print("="*60 + "\n")
            
            # Interactive loop INSIDE the with block
            while True:
                try:
                    user_input = input("You: ").strip()
                    
                    if user_input.lower() in ['exit', 'quit', 'bye']:
                        print("Goodbye! 👋")
                        break
                    
                    if not user_input:
                        continue
                    
                    print("🤔 Thinking...")
                    response = agent(user_input)
                    print(f"\n💡 Agent: {response}\n")
                    
                except KeyboardInterrupt:
                    print("\n\nGoodbye! 👋")
                    break
                except Exception as e:
                    print(f"\n❌ Error: {e}")
                    logging.exception("Error during agent interaction")
                    print("[Continuing...]\n")
                    
    except Exception as e:
        print(f"❌ Fatal error initializing agent: {e}")
        logging.exception("Fatal error in run_agent")
        raise

if __name__ == "__main__":
    try:
        print("🚀 Starting  MCP Agent...\n")
        
        gateway_url = "https://lambda-agentcore-gateway-zr0uqivebq.gateway.bedrock-agentcore.us-east-1.amazonaws.com/mcp"
        
        print("🔐 Fetching access token...")
        access_token = fetch_access_token(CLIENT_ID, CLIENT_SECRET, TOKEN_URL)
        print("✓ Access token obtained\n")
        
        run_agent(gateway_url, access_token)
        
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        logging.exception("Fatal error")
        exit(1)