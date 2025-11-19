#!/bin/bash

# RAG Docs Setup Script

echo "========================================="
echo "RAG Docs - Setup Script"
echo "========================================="
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.8 or higher."
    exit 1
fi

echo "✓ Python 3 found: $(python3 --version)"
echo ""

# Create virtual environment
echo "Creating virtual environment..."
python3 -m venv venv

if [ $? -ne 0 ]; then
    echo "❌ Failed to create virtual environment"
    exit 1
fi

echo "✓ Virtual environment created"
echo ""

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip > /dev/null 2>&1

# Install requirements
echo "Installing dependencies (this may take a few minutes)..."
pip install -r requirements.txt

if [ $? -ne 0 ]; then
    echo "❌ Failed to install dependencies"
    exit 1
fi

echo "✓ Dependencies installed"
echo ""

# Make CLI executable
chmod +x cli.py

echo "========================================="
echo "✓ Setup Complete!"
echo "========================================="
echo ""
echo "Next steps:"
echo ""
echo "1. Activate the virtual environment:"
echo "   source venv/bin/activate"
echo ""
echo "2. Add your first documentation folder:"
echo "   python cli.py add <name> <path> --index"
echo ""
echo "3. List your areas:"
echo "   python cli.py list"
echo ""
echo "4. Configure MCP in Claude Code:"
echo "   Edit: ~/.config/claude/claude_desktop_config.json"
echo "   Use the template in: mcp_config_example.json"
echo "   Replace /absolute/path/to/rag-docs with: $(pwd)"
echo ""
echo "For full documentation, see README.md"
echo ""
