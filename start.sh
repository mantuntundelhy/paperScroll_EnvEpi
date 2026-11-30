#!/bin/zsh
# 启动 PaperScroll：所有运行时文件（Python、缓存、虚拟环境、数据库、模型）都在本文件夹内
cd "$(dirname "$0")/server"
export UV_CACHE_DIR="$PWD/../.uv/cache"
export UV_PYTHON_INSTALL_DIR="$PWD/../.uv/python"
export UV_PYTHON_PREFERENCE=only-managed
exec uv run --frozen python run.py "$@"
