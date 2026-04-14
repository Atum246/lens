"""
setup.py — Package configuration for Lens 🔭
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as f:
    long_description = f.read()

setup(
    name="lens-sdk",
    version="1.0.0",
    author="John & Neo",
    description="🔭 Lens — The Web God for AI Agents. Universal web search & research engine.",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/john/lens",
    packages=find_packages(),
    python_requires=">=3.8",
    install_requires=[
        "requests>=2.28.0",
        "beautifulsoup4>=4.12.0",
        "click>=8.0.0",
        "fastapi>=0.100.0",
        "uvicorn>=0.23.0",
        "pydantic>=2.0.0",
    ],
    extras_require={
        "pdf": ["PyPDF2>=3.0.0"],
        "dev": [
            "pytest>=7.0.0",
            "pytest-asyncio>=0.21.0",
            "httpx>=0.24.0",
            "black>=23.0.0",
            "flake8>=6.0.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "lens=lens.cli.main:main",
        ],
    },
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "Topic :: Internet :: WWW/HTTP :: Indexing/Search",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
    keywords="ai agent search web research extraction scraper open-source free api",
    project_urls={
        "Homepage": "https://github.com/john/lens",
        "Documentation": "https://github.com/john/lens#readme",
        "Source": "https://github.com/john/lens",
        "Issues": "https://github.com/john/lens/issues",
    },
)
