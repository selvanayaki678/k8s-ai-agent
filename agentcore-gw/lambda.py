import json

def lambda_handler(event, context):
    """
    Lambda handler for AgentCore Gateway
    
    Event structure: Contains tool input parameters
    Context: Contains AgentCore metadata in client_context.custom
    """
    
    # Extract tool name from context
    try:
        tool_name = context.client_context.custom['bedrockAgentCoreToolName']
        
        # Strip target prefix if present (format: targetName___toolName)
        if '___' in tool_name:
            tool_name = tool_name.split('___')[1]
        
        print(f"Tool invoked: {tool_name}")
        print(f"Event: {json.dumps(event)}")
        
    except (AttributeError, KeyError) as e:
        return {
            'statusCode': 400,
            'body': json.dumps({'error': f'Missing tool name: {str(e)}'})
        }
    
    # Route to appropriate tool handler
    if tool_name == 'get_weather':
        return handle_get_weather(event)
    elif tool_name == 'get_time':
        return handle_get_time(event)
    else:
        return {
            'statusCode': 404,
            'body': json.dumps({'error': f'Unknown tool: {tool_name}'})
        }


def handle_get_weather(event):
    """Handle weather tool requests"""
    location = event.get('location', 'unknown')
    
    # Mock weather data
    weather_data = {
        'location': location,
        'temperature': '72°F',
        'condition': 'Sunny',
        'humidity': '45%'
    }
    
    return {
        'statusCode': 200,
        'body': json.dumps(weather_data)
    }


def handle_get_time(event):
    """Handle time tool requests"""
    from datetime import datetime
    import pytz
    
    timezone = event.get('timezone', 'UTC')
    
    try:
        tz = pytz.timezone(timezone)
        current_time = datetime.now(tz).strftime('%Y-%m-%d %H:%M:%S %Z')
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'timezone': timezone,
                'current_time': current_time
            })
        }
    except Exception as e:
        return {
            'statusCode': 400,
            'body': json.dumps({'error': str(e)})
        }