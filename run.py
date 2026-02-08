import os
from app import create_app, db
from seed import seed_database # We'll need to export this function in seed.py

app = create_app()

if __name__ == '__main__':
    # Check if the database file exists
    if not os.path.exists('todo.db'):
        print("Database not found. Initializing...")
        seed_database()
    
    app.run(debug=True)