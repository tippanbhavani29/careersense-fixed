#!/bin/bash
echo ""
echo "  🛑  Stopping CareerSense AI..."
docker-compose down
echo "  ✅  Stopped. Data is preserved in the Docker volume."
echo "  ▶️   To restart: ./start.sh"
echo ""
