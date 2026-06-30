from setuptools import setup, find_packages

setup(
    name="pulse",
    version="0.1.0",
    packages=find_packages(),
    entry_points={
        "console_scripts": [
            "pulse=pulse.cli:main",
        ],
    },
)
