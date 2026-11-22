from setuptools import setup, find_packages

setup(
    name="ecommerce-rag",
    version="0.2.0",
    python_requires=">=3.14,<3.15",
    packages=find_packages(),
    install_requires=[
        "fastapi==0.163.1", "uvicorn==0.54.0", "pandas==3.1.1", "numpy==2.5.5",
        "torch==2.15.0", "transformers==5.24.0", "sentence-transformers==6.3.0",
        "pydantic==2.14.4", "pydantic-settings==2.16.3", "python-dotenv==1.2.4",
        "click==8.5.1", "itsdangerous==2.2.0"
    ],
)
