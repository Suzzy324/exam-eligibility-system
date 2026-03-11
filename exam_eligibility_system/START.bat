@echo off
echo ============================================
echo  Student Exam Eligibility System
echo ============================================
echo.

REM Install Flask if not already installed
pip install flask --quiet

echo Starting web server...
echo.
echo Open your browser and go to:
echo   http://localhost:5000   (this computer)
echo.
echo To share on school network, use your IP address:
echo   http://YOUR_IP_ADDRESS:5000
echo.
echo Press Ctrl+C to stop the server.
echo.

python app.py
pause
