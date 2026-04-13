@echo off
echo.
echo   =======================================
echo      CareerSense AI - Docker Startup
echo   =======================================
echo.

docker info > nul 2>&1
if %errorlevel% neq 0 (
    echo   ERROR: Docker is not running. Please start Docker Desktop first.
    pause
    exit /b 1
)

echo   Building and starting containers...
docker-compose up --build -d

echo.
echo   Waiting for app to start (first run trains ML model, ~30s)...
timeout /t 30 /nobreak > nul

echo.
echo   CareerSense AI should be ready!
echo.
echo   Open in browser: http://localhost:5000
echo.
echo   Commands:
echo     View logs  - docker-compose logs -f
echo     Stop app   - docker-compose down
echo.
pause
