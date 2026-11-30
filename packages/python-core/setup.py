from setuptools import setup, find_packages

setup(
    name="reroute-core",
    version="1.0.0",
    packages=find_packages(),
    install_requires=[
        "requests>=2.31.0",
        "psycopg2-binary>=2.9.9",
    ],
    python_requires=">=3.11",
)
