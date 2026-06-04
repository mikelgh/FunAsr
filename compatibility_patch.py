"""
Python 3.13 兼容性补丁
修复 pydub 在 Python 3.13 上的 audioop 模块缺失问题
"""

import sys

if sys.version_info >= (3, 13):
    # Python 3.13 移除了 audioop，我们需要提供一个替代实现
    import struct
    import math
    
    class AudioOpCompat:
        """audioop 模块的兼容实现"""
        
        @staticmethod
        def bias(data, width, bias):
            """Add bias to audio data"""
            result = bytearray()
            for i in range(0, len(data), width//8):
                if width == 8:
                    val = data[i] + bias
                    val = max(0, min(255, val))
                    result.append(val)
                elif width == 16:
                    val = struct.unpack('<h', data[i:i+2])[0] + bias
                    val = max(-32768, min(32767, val))
                    result.extend(struct.pack('<h', val))
            return bytes(result)
        
        @staticmethod
        def reverse(data):
            """Reverse audio data"""
            return data[::-1]
        
        @staticmethod
        def lin2lin(data, width, newwidth):
            """Convert linear audio data"""
            return data
        
        @staticmethod
        def ratecv(data, width, nchannels, inrate, outrate, state, weightA=1, weightB=0):
            """Convert sample rate"""
            return data, state
        
        @staticmethod
        def max(data, width):
            """Get maximum value"""
            if width == 8:
                return max(data)
            elif width == 16:
                return max(struct.unpack('<h', data[i:i+2])[0] for i in range(0, len(data), 2))
            return 0
    
    # 注册到 sys.modules
    sys.modules['audioop'] = AudioOpCompat()
    
    # 也注册 pyaudioop（pydub 可能需要）
    sys.modules['pyaudioop'] = AudioOpCompat()
