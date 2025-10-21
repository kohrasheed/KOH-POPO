#!/bin/bash
# Build script to create koh-agent binary
cd agent
go build -o koh-agent main.go
echo "✅ Built koh-agent binary successfully"