#!/bin/bash

echo "🚀 Starting Git Checker Application..."
echo "📦 Installing dependencies..."

# Install dependencies
pip install -r requirements.txt

echo "🌐 Starting Flask server..."
echo "📱 Open your browser and visit: http://localhost:5000"
echo "🛑 Press Ctrl+C to stop the server"

# Run the Flask application
python app.py
