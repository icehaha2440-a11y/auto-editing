"""后台线程工作器：用于耗时操作（索引、转录、合成）不阻塞UI"""
from PySide6.QtCore import QThread, Signal


class Worker(QThread):
    """通用后台任务线程"""
    finished = Signal(object)   # 任务结果
    error = Signal(str)         # 错误信息
    progress = Signal(int, str) # 进度 (百分比, 描述)

    def __init__(self, func, *args, **kwargs):
        super().__init__()
        self.func = func
        self.args = args
        self.kwargs = kwargs

    def run(self):
        try:
            result = self.func(*self.args, **self.kwargs)
            self.finished.emit(result)
        except Exception as e:
            self.error.emit(str(e))
