#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
有声书 MP3 转文字工具
基于 FunASR 实现高效语音识别
"""

import os
import sys
import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict
import time

# Python 3.13 兼容性修复
import compatibility_patch

import yaml
from loguru import logger
from tqdm import tqdm
from pydub import AudioSegment

# FunASR 导入
try:
    from funasr import AutoModel
except ImportError:
    logger.error("未安装 funasr，请运行: uv pip install funasr")
    sys.exit(1)


class AudiobookTranscriber:
    """有声书转文字主类"""
    
    def __init__(self, config_path: Optional[str] = None):
        """
        初始化转写器
        
        Args:
            config_path: 配置文件路径
        """
        self.config = self._load_config(config_path)
        self.model = None
        self._setup_logger()
        
    def _load_config(self, config_path: Optional[str]) -> Dict:
        """加载配置文件"""
        if config_path and Path(config_path).exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        
        # 默认配置
        return {
            'model': {
                'name': 'paraformer-zh',
                'vad_model': 'fsmn-vad',
                'punc_model': 'ct-punc',
                'spk_model': 'cam++',
                'device': 'cuda',  # 或 'cpu'
            },
            'audio': {
                'chunk_duration_ms': 600000,  # 10分钟一个片段
                'sample_rate': 16000,
                'channels': 1,
            },
            'output': {
                'format': 'txt',  # txt, srt, json
                'include_timestamps': True,
                'include_speaker': True,
            }
        }
    
    def _setup_logger(self):
        """配置日志"""
        logger.remove()
        logger.add(
            sys.stderr,
            format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>",
            level="INFO"
        )
        logger.add(
            "transcription.log",
            rotation="10 MB",
            level="DEBUG",
            encoding="utf-8"
        )
    
    def load_model(self):
        """加载 FunASR 模型"""
        logger.info("正在加载 FunASR 模型...")
        model_config = self.config['model']
        
        start_time = time.time()
        self.model = AutoModel(
            model=model_config['name'],
            vad_model=model_config.get('vad_model'),
            punc_model=model_config.get('punc_model'),
            spk_model=model_config.get('spk_model'),
            device=model_config.get('device', 'cuda'),
        )
        
        elapsed = time.time() - start_time
        logger.info(f"模型加载完成，耗时 {elapsed:.2f} 秒")
    
    def split_audio(self, audio_path: Path) -> List[AudioSegment]:
        """
        分割音频文件
        
        Args:
            audio_path: 音频文件路径
            
        Returns:
            音频片段列表
        """
        logger.info(f"正在加载音频文件: {audio_path}")
        audio = AudioSegment.from_mp3(str(audio_path))
        
        chunk_duration = self.config['audio']['chunk_duration_ms']
        duration_ms = len(audio)
        
        chunks = []
        for start_ms in range(0, duration_ms, chunk_duration):
            end_ms = min(start_ms + chunk_duration, duration_ms)
            chunk = audio[start_ms:end_ms]
            chunks.append({
                'audio': chunk,
                'start_time': start_ms,
                'end_time': end_ms,
            })
        
        logger.info(f"音频分割完成: {len(chunks)} 个片段")
        return chunks
    
    def transcribe_chunk(self, chunk_audio: AudioSegment, chunk_index: int) -> Dict:
        """
        转写单个音频片段
        
        Args:
            chunk_audio: 音频片段
            chunk_index: 片段索引
            
        Returns:
            转写结果
        """
        # 保存临时文件
        temp_path = f"temp_chunk_{chunk_index}.wav"
        chunk_audio.export(temp_path, format="wav")
        
        try:
            # 调用 FunASR 转写
            result = self.model.generate(
                input=temp_path,
                cache={},
            )
            
            # 解析结果
            if isinstance(result, list) and len(result) > 0:
                text = result[0].get('text', '')
                timestamp = result[0].get('timestamp', [])
                speaker = result[0].get('spk', '未知')
            else:
                text = str(result)
                timestamp = []
                speaker = '未知'
            
            return {
                'chunk_index': chunk_index,
                'text': text,
                'timestamp': timestamp,
                'speaker': speaker,
            }
        finally:
            # 清理临时文件
            if Path(temp_path).exists():
                Path(temp_path).unlink()
    
    def transcribe(self, audio_path: str, output_path: Optional[str] = None) -> str:
        """
        转写整个有声书
        
        Args:
            audio_path: 输入音频文件路径
            output_path: 输出文件路径（可选）
            
        Returns:
            输出文件路径
        """
        audio_path = Path(audio_path)
        if not audio_path.exists():
            raise FileNotFoundError(f"音频文件不存在: {audio_path}")
        
        # 加载模型
        if self.model is None:
            self.load_model()
        
        # 分割音频
        chunks = self.split_audio(audio_path)
        
        # 转写所有片段
        results = []
        logger.info("开始转写音频...")
        
        for chunk_info in tqdm(chunks, desc="转写进度"):
            result = self.transcribe_chunk(
                chunk_info['audio'],
                chunk_info['start_time']
            )
            result['start_time_ms'] = chunk_info['start_time']
            result['end_time_ms'] = chunk_info['end_time']
            results.append(result)
        
        # 生成输出
        if output_path is None:
            output_path = audio_path.with_suffix('.txt')
        else:
            output_path = Path(output_path)
        
        self._save_output(results, output_path)
        
        logger.info(f"转写完成！输出文件: {output_path}")
        return str(output_path)
    
    def _save_output(self, results: List[Dict], output_path: Path):
        """
        保存转写结果
        
        Args:
            results: 转写结果列表
            output_path: 输出文件路径
        """
        output_format = self.config['output'].get('format', 'txt')
        
        if output_format == 'json':
            self._save_json(results, output_path)
        elif output_format == 'srt':
            self._save_srt(results, output_path)
        else:
            self._save_txt(results, output_path)
    
    def _save_txt(self, results: List[Dict], output_path: Path):
        """保存为 TXT 格式"""
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(f"有声书转写结果\n")
            f.write(f"生成时间: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 80 + "\n\n")
            
            for result in results:
                start_min = result['start_time_ms'] // 60000
                start_sec = (result['start_time_ms'] % 60000) // 1000
                
                if self.config['output'].get('include_timestamps'):
                    f.write(f"[{start_min:02d}:{start_sec:02d}] ")
                
                if self.config['output'].get('include_speaker'):
                    f.write(f"[{result['speaker']}] ")
                
                f.write(f"{result['text']}\n\n")
    
    def _save_srt(self, results: List[Dict], output_path: Path):
        """保存为 SRT 字幕格式"""
        def ms_to_srt_time(ms):
            """毫秒转 SRT 时间格式"""
            hours = ms // 3600000
            minutes = (ms % 3600000) // 60000
            seconds = (ms % 60000) // 1000
            millis = ms % 1000
            return f"{hours:02d}:{minutes:02d}:{seconds:02d},{millis:03d}"
        
        with open(output_path, 'w', encoding='utf-8') as f:
            for idx, result in enumerate(results, 1):
                f.write(f"{idx}\n")
                start_time = ms_to_srt_time(result['start_time_ms'])
                end_time = ms_to_srt_time(result['end_time_ms'])
                f.write(f"{start_time} --> {end_time}\n")
                f.write(f"{result['text']}\n\n")
    
    def _save_json(self, results: List[Dict], output_path: Path):
        """保存为 JSON 格式"""
        output_data = {
            'metadata': {
                'generated_at': time.strftime('%Y-%m-%d %H:%M:%S'),
                'model': self.config['model']['name'],
                'total_chunks': len(results),
            },
            'transcripts': results
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2)


def main():
    """命令行入口"""
    parser = argparse.ArgumentParser(
        description='有声书 MP3 转文字工具 - 基于 FunASR',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 转写单个文件
  python audiobook_transcriber.py audiobook.mp3
  
  # 指定输出文件
  python audiobook_transcriber.py audiobook.mp3 -o output.txt
  
  # 使用配置文件
  python audiobook_transcriber.py audiobook.mp3 -c config.yaml
  
  # 批量转写
  python audiobook_transcriber.py --batch ./audiobooks/
        """
    )
    
    parser.add_argument('input', nargs='?', help='输入 MP3 文件路径')
    parser.add_argument('-o', '--output', help='输出文件路径')
    parser.add_argument('-c', '--config', help='配置文件路径', default='config.yaml')
    parser.add_argument('--batch', help='批量处理目录')
    parser.add_argument('--device', choices=['cuda', 'cpu'], help='运行设备')
    
    args = parser.parse_args()
    
    if not args.input and not args.batch:
        parser.print_help()
        sys.exit(1)
    
    # 创建转写器
    transcriber = AudiobookTranscriber(args.config)
    
    # 覆盖设备配置
    if args.device:
        transcriber.config['model']['device'] = args.device
    
    # 单文件转写
    if args.input:
        output = transcriber.transcribe(args.input, args.output)
        print(f"\n✓ 转写完成: {output}")
    
    # 批量转写
    if args.batch:
        batch_dir = Path(args.batch)
        if not batch_dir.exists():
            logger.error(f"目录不存在: {batch_dir}")
            sys.exit(1)
        
        mp3_files = list(batch_dir.glob('*.mp3'))
        logger.info(f"找到 {len(mp3_files)} 个 MP3 文件")
        
        for mp3_file in mp3_files:
            logger.info(f"\n处理: {mp3_file.name}")
            output_path = mp3_file.with_suffix('.txt')
            transcriber.transcribe(str(mp3_file), str(output_path))


if __name__ == '__main__':
    main()
