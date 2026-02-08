import os
import sys

# Add the current directory to path just in case
sys.path.append(os.getcwd())

from app import create_app

# We'll call the instance 'server'
server = create_app()

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    # If 'server' is a Flask object, this MUST work.
    server.run(host='0.0.0.0', port=port, debug=True)