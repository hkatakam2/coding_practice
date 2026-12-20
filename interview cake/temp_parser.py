# Add at the top of the file to suppress SSL warning
import warnings
warnings.filterwarnings('ignore', message='.*OpenSSL.*')

import os
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
import re

# If modifying these scopes, delete the file token.json.
SCOPES = ['https://www.googleapis.com/auth/documents.readonly']

def get_credentials():
    """Gets valid user credentials from storage.
    
    Returns:
        Credentials, the obtained credential.
    """
    creds = None
    # The file token.json stores the user's access and refresh tokens
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_info(
            json.loads(open('token.json').read()))
    
    # If there are no (valid) credentials available, let the user log in.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                'credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        
        # Save the credentials for the next run
        with open('token.json', 'w') as token:
            token.write(creds.to_json())
    
    return creds

def extract_doc_id_from_url(url):
    """Extract the Google Doc ID from a URL."""
    # Updated patterns to handle more URL formats
    patterns = [
        r'https://docs\.google\.com/document/d/([a-zA-Z0-9_-]+)(?:/.*)?',
        r'https://docs\.google\.com/document/d/e/([a-zA-Z0-9_-]+)(?:/.*)?',
        r'docs\.google\.com/document/d/([a-zA-Z0-9_-]+)(?:/.*)?'
    ]
    
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    
    raise ValueError("Invalid Google Docs URL format")

def parse_google_doc(url):
    """Parse a Google Doc from its URL."""
    # Get document ID from URL
    doc_id = extract_doc_id_from_url(url)
    
    # Get credentials
    creds = get_credentials()
    
    # Build the service
    service = build('docs', 'v1', credentials=creds)
    
    # Call the Docs API
    document = service.documents().get(documentId=doc_id).execute()
    
    # Extract and process content
    content = document.get('body').get('content')
    
    return process_document_content(content, document)

def process_document_content(content, document):
    """Process the content of a Google Doc."""
    full_text = ""
    
    for element in content:
        if 'paragraph' in element:
            paragraph = element.get('paragraph')
            elements = paragraph.get('elements')
            
            for elem in elements:
                if 'textRun' in elem:
                    text_run = elem.get('textRun')
                    if 'content' in text_run:
                        full_text += text_run.get('content')
    
    return {
        'title': document.get('title', ''),
        'text': full_text,
        'document_id': document.get('documentId')
    }

def main():
    import json
    
    # Example usage with better URL handling
    print("Enter Google Doc URL (press Enter for default):")
    url = input().strip()
    if not url:
        url = "https://docs.google.com/document/d/e/2PACX-1vRMx5YQlZNa3ra8dYYxmv-QIQ3YJe8tbI3kqcuC7lQiZm-CSEznKfN_HYNSpoXcZIV3Y_O3YoUB1ecq/pub"
    
    try:
        print(f"\nProcessing document: {url}")
        doc_data = parse_google_doc(url)
        
        print(f"\nDocument Title: {doc_data['title']}")
        print(f"Document ID: {doc_data['document_id']}")
        print(f"\nDocument Content Preview: {doc_data['text'][:200]}...")
        
        # Save to file with sanitized filename
        safe_filename = "".join(c for c in doc_data['title'] if c.isalnum() or c in (' ', '-', '_')).strip()
        filename = f"{safe_filename or 'document'}.json"
        
        with open(filename, 'w') as f:
            json.dump(doc_data, f, indent=2)
            print(f"\nFull document saved to {filename}")
            
    except ValueError as e:
        print(f"Error: {e}")
        print("\nValid URL formats:")
        print("- https://docs.google.com/document/d/[DOC_ID]")
        print("- https://docs.google.com/document/d/e/[DOC_ID]")
    except Exception as e:
        print(f"Unexpected error: {e}")



if __name__ == '__main__':
    import json  # Import needed here
    main()