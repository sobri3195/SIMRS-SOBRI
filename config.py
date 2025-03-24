import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Database configuration
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', ''),
    'database': os.getenv('DB_NAME', 'simrs_sobri'),
    'port': int(os.getenv('DB_PORT', 3306))
}

# Application configuration
APP_CONFIG = {
    'name': 'SIMRS Sobri',
    'version': '1.0.0',
    'author': 'dr. Sobri',
    'debug': os.getenv('DEBUG', 'False').lower() == 'true',
    # BPJS Configuration
    'BPJS_CONS_ID': os.getenv('BPJS_CONS_ID', ''),
    'BPJS_SECRET_KEY': os.getenv('BPJS_SECRET_KEY', ''),
    'BPJS_USER_KEY': os.getenv('BPJS_USER_KEY', ''),
    'BPJS_ENABLED': os.getenv('BPJS_ENABLED', 'False').lower() == 'true'
}

# Path configuration
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATES_DIR = os.path.join(BASE_DIR, 'templates')
STATIC_DIR = os.path.join(BASE_DIR, 'static')
REPORTS_DIR = os.path.join(BASE_DIR, 'reports')

# Create necessary directories if they don't exist
for directory in [TEMPLATES_DIR, STATIC_DIR, REPORTS_DIR]:
    if not os.path.exists(directory):
        os.makedirs(directory) 