#!/usr/bin/env bash
# Setup script for Welsh Valley Voice app
set -e

echo "==> Creating virtual environment..."
python3 -m venv .venv
source .venv/bin/activate

echo "==> Upgrading pip..."
pip install --upgrade pip

echo "==> Installing CPU PyTorch (change URL for CUDA if you have a GPU)..."
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu

echo "==> Installing app dependencies..."
pip install -r requirements.txt

echo ""
echo "==> Setup complete!"
echo ""
echo "Start the app with:"
echo "  source .venv/bin/activate"
echo "  python app.py"
echo ""
echo "Then open: http://localhost:8000"
echo ""
echo "Note: The first run will download the Coqui XTTS v2 model (~1.8 GB)."
echo "If you don't have enough space, gTTS will be used as a fallback."
