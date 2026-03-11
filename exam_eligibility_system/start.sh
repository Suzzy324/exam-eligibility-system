#!/bin/bash
echo "============================================"
echo " Student Exam Eligibility System"
echo "============================================"
echo

# Install Flask
pip install flask --quiet

echo "Starting web server..."
echo
echo "Open your browser and go to:"
echo "  http://localhost:5000   (this computer)"
echo
echo "To share on the school network, find your IP with:"
echo "  Windows: run 'ipconfig'"
echo "  Mac/Linux: run 'hostname -I'"
echo "Then visit: http://YOUR_IP:5000"
echo
echo "Press Ctrl+C to stop the server."
echo

python3 app.py
