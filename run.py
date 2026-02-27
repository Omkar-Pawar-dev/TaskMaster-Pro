from app import create_app

# Create the application instance using the factory function
app = create_app()

if __name__ == "__main__":
    # In production (Render), these settings are usually ignored 
    # as the host (Gunicorn) manages the port and host.
    app.run(host='0.0.0.0', port=5000, debug=True)