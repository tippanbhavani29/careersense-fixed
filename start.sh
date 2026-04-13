#!/bin/bash
# ─────────────────────────────────────────────────────────────
#  CareerSense AI — Docker startup script
#  Usage: ./start.sh
# ─────────────────────────────────────────────────────────────

set -e

echo ""
echo "  ╔══════════════════════════════════════╗"
echo "  ║      🧠  CareerSense AI              ║"
echo "  ║   AI-Powered Career Navigator        ║"
echo "  ╚══════════════════════════════════════╝"
echo ""

# Check Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "  ❌  Docker is not running. Please start Docker Desktop first."
    exit 1
fi

echo "  ⚙️   Building and starting containers..."
echo ""

docker-compose up --build -d

echo ""
echo "  ⏳  Waiting for app to be ready (first run trains the ML model)..."

# Wait up to 120s for the app to respond
for i in $(seq 1 24); do
    if curl -s -o /dev/null -w "%{http_code}" http://localhost:5000/ 2>/dev/null | grep -q "200\|302"; then
        echo ""
        echo "  ✅  CareerSense AI is live!"
        echo ""
        echo "  🌐  Open in browser: http://localhost:5000"
        echo ""
        echo "  📋  Useful commands:"
        echo "       View logs   → docker-compose logs -f"
        echo "       Stop app    → docker-compose down"
        echo "       Restart     → docker-compose restart"
        echo ""
        exit 0
    fi
    printf "."
    sleep 5
done

echo ""
echo "  ⚠️  App is taking longer than expected. Check logs:"
echo "  docker-compose logs -f careersense"
echo ""
echo "  The app may still be training the ML model. Try:"
echo "  http://localhost:5000  in 30 more seconds."
