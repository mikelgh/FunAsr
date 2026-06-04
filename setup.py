from setuptools import setup, find_packages

setup(
    name="audiobook-transcriber",
    version="1.0.0",
    description="基于 FunASR 的有声书 MP3 转文字工具",
    author="FunASR User",
    packages=find_packages(),
    python_requires=">=3.10",
    install_requires=[
        "funasr>=1.0.0",
        "torch>=2.0.0",
        "torchaudio>=2.0.0",
        "pydub>=0.25.1",
        "tqdm>=4.65.0",
        "pyyaml>=6.0",
        "loguru>=0.7.0",
    ],
    entry_points={
        "console_scripts": [
            "transcribe=audiobook_transcriber:main",
        ],
    },
)
