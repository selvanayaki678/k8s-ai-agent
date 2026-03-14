"""
Restaurant Reservation Lambda Function for AWS Bedrock Agent
This Lambda handles two actions:
1. Check restaurant availability
2. Book a table reservation
"""

import json
import boto3
import os
from datetime import datetime
from decimal import Decimal

# Initialize DynamoDB (we'll use it to store reservations)
dynamodb = boto3.resource('dynamodb')
# You'll need to create this table - see setup instructions
TABLE_NAME = os.environ.get('TABLE_NAME')

def lambda_handler(event, context):
    """
    Main handler for Bedrock Agent action group
    
    Event structure from Bedrock:
    {
        "messageVersion": "1.0",
        "agent": {...},
        "actionGroup": "RestaurantActions",
        "apiPath": "/checkAvailability" or "/bookTable",
        "httpMethod": "POST",
        "parameters": [
            {"name": "date", "type": "string", "value": "2026-02-15"},
            {"name": "time", "type": "string", "value": "19:00"},
            ...
        ]
    }
    """
    
    print(f"Received event: {json.dumps(event)}")
    
    # Extract the action being called
    api_path = event.get('apiPath', '')
    http_method = event.get('httpMethod', '')
    action_group = event.get('actionGroup', '')
    
    # Convert parameters list to dictionary for easier access
    parameters = {}
    if 'requestBody' in event:
        content = event['requestBody'].get('content', {})
        app_json = content.get('application/json', {})
        props = app_json.get('properties', [])
        for prop in props:
            parameters[prop['name']] = prop['value']

    print(f"Extracted parameters: {parameters}")   
    print(f"API Path: {api_path}, Parameters: {parameters}")
    
    # Route to appropriate function
    if api_path == '/checkAvailability':
        result = check_availability(parameters)
    elif api_path == '/bookTable':
        result = book_table(parameters)
    else:
        result = {
            'error': f'Unknown API path: {api_path}'
        }
    
    # Return response in Bedrock-expected format
    response = {
        'messageVersion': '1.0',
        'response': {
            'actionGroup': action_group,
            'apiPath': api_path,
            'httpMethod': http_method,
            'httpStatusCode': 200 if 'error' not in result else 400,
            'responseBody': {
                'application/json': {
                    'body': json.dumps(result)
                }
            }
        }
    }
    
    print(f"Sending response: {json.dumps(response)}")
    return response


def check_availability(parameters):
    """
    Check if tables are available for given date and time
    
    Parameters:
    - date: YYYY-MM-DD format
    - time: HH:MM format (24-hour)
    - partySize: number of people
    """
    try:
        date = parameters.get('date')
        time = parameters.get('time')
        party_size = int(parameters.get('partySize', 2))
        
        # Simulate availability check
        # In real scenario, you'd query your database
        
        # For demo: assume we have 5 tables
        # Check existing reservations for that date/time
        table = dynamodb.Table(TABLE_NAME)
        
        try:
            response = table.query(
                KeyConditionExpression='reservationDate = :date',
                FilterExpression='reservationTime = :time',
                ExpressionAttributeValues={
                    ':date': date,
                    ':time': time
                }
            )
            booked_tables = len(response.get('Items', []))
        except Exception as e:
            print(f"DynamoDB query error (table might not exist yet): {e}")
            booked_tables = 0
        
        available_tables = 5 - booked_tables
        is_available = available_tables > 0
        
        result = {
            'available': is_available,
            'date': date,
            'time': time,
            'partySize': party_size,
            'availableTables': available_tables,
            'message': f"{'Available' if is_available else 'Fully booked'} for {party_size} people on {date} at {time}"
        }
        
        return result
        
    except Exception as e:
        return {
            'error': f'Error checking availability: {str(e)}'
        }


def book_table(parameters):
    """
    Book a table reservation
    
    Parameters:
    - date: YYYY-MM-DD format
    - time: HH:MM format
    - partySize: number of people
    - customerName: name for reservation
    - customerPhone: contact phone
    - specialRequests: (optional) dietary restrictions, etc.
    """
    try:
        date = parameters.get('date')
        time = parameters.get('time')
        party_size = int(parameters.get('partySize'))
        customer_name = parameters.get('customerName')
        customer_phone = parameters.get('customerPhone')
        special_requests = parameters.get('specialRequests', 'None')
        
        # First check availability
        availability = check_availability({
            'date': date,
            'time': time,
            'partySize': party_size
        })
        
        if not availability.get('available'):
            return {
                'success': False,
                'message': f'Sorry, no tables available on {date} at {time}',
                'availableTables': 0
            }
        
        # Generate confirmation number
        confirmation_number = f"RES{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        # Save to DynamoDB
        table = dynamodb.Table(TABLE_NAME)
        
        try:
            table.put_item(
                Item={
                    'reservationDate': date,
                    'confirmationNumber': confirmation_number,
                    'reservationTime': time,
                    'partySize': party_size,
                    'customerName': customer_name,
                    'customerPhone': customer_phone,
                    'specialRequests': special_requests,
                    'createdAt': datetime.now().isoformat(),
                    'status': 'confirmed'
                }
            )
        except Exception as e:
            print(f"DynamoDB put error (table might not exist): {e}")
            # Continue anyway for demo purposes
        
        result = {
            'success': True,
            'confirmationNumber': confirmation_number,
            'date': date,
            'time': time,
            'partySize': party_size,
            'customerName': customer_name,
            'message': f'Reservation confirmed! Confirmation #: {confirmation_number}'
        }
        
        return result
        
    except Exception as e:
        return {
            'error': f'Error booking table: {str(e)}'
        }


