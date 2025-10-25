import time
import threading

class SnowflakeIDGenerator:
    """雪花ID生成器"""
    
    def __init__(self, worker_id, datacenter_id, epoch=1288834974657):
        """
        初始化雪花ID生成器
        :param worker_id: 工作机器ID (0-31)
        :param datacenter_id: 数据中心ID (0-31)
        :param epoch: 起始时间戳，默认为Twitter Snowflake的epoch
        """
        self.worker_id = worker_id
        self.datacenter_id = datacenter_id
        self.epoch = epoch
        
        # 各部分的位数
        self.worker_id_bits = 5
        self.datacenter_id_bits = 5
        self.sequence_bits = 12
        
        # 最大值
        self.max_worker_id = -1 ^ (-1 << self.worker_id_bits)
        self.max_datacenter_id = -1 ^ (-1 << self.datacenter_id_bits)
        self.sequence_mask = -1 ^ (-1 << self.sequence_bits)
        
        # 左移位数
        self.worker_id_shift = self.sequence_bits
        self.datacenter_id_shift = self.sequence_bits + self.worker_id_bits
        self.timestamp_left_shift = self.sequence_bits + self.worker_id_bits + self.datacenter_id_bits
        
        # 序列号和上次时间戳
        self.sequence = 0
        self.last_timestamp = -1
        
        # 线程锁
        self.lock = threading.Lock()
        
        # 检查参数
        if worker_id > self.max_worker_id or worker_id < 0:
            raise ValueError(f'worker_id必须在0到{self.max_worker_id}之间')
        if datacenter_id > self.max_datacenter_id or datacenter_id < 0:
            raise ValueError(f'datacenter_id必须在0到{self.max_datacenter_id}之间')
    
    def _current_millis(self):
        """获取当前时间戳（毫秒）"""
        return int(time.time() * 1000)
    
    def _wait_next_millis(self, last_timestamp):
        """等待下一毫秒"""
        timestamp = self._current_millis()
        while timestamp <= last_timestamp:
            timestamp = self._current_millis()
        return timestamp
    
    def generate_id(self):
        """生成雪花ID"""
        with self.lock:
            timestamp = self._current_millis()
            
            # 时钟回拨检查
            if timestamp < self.last_timestamp:
                raise Exception(f'时钟回拨，拒绝生成ID，时间差: {self.last_timestamp - timestamp}ms')
            
            # 同一毫秒内，序列号递增
            if timestamp == self.last_timestamp:
                self.sequence = (self.sequence + 1) & self.sequence_mask
                # 序列号溢出，等待下一毫秒
                if self.sequence == 0:
                    timestamp = self._wait_next_millis(self.last_timestamp)
            else:
                # 不同毫秒，序列号重置
                self.sequence = 0
            
            self.last_timestamp = timestamp
            
            # 生成ID
            new_id = ((timestamp - self.epoch) << self.timestamp_left_shift) | \
                     (self.datacenter_id << self.datacenter_id_shift) | \
                     (self.worker_id << self.worker_id_shift) | \
                     self.sequence
            
            return new_id

