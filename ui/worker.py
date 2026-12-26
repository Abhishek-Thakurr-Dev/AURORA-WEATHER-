"""Run blocking calls on a thread pool and deliver results on the UI thread."""
from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal, Slot

_alive: set = set()


class _Task(QObject):
    done = Signal(object, object)

    def __init__(self, callback):
        super().__init__()
        self.callback = callback
        self.done.connect(self._deliver)

    @Slot(object, object)
    def _deliver(self, result, error):
        _alive.discard(self)
        self.callback(result, error)


class _Job(QRunnable):
    def __init__(self, fn, task):
        super().__init__()
        self.fn, self.task = fn, task

    def run(self):
        try:
            result, error = self.fn(), None
        except Exception as exc:  # never let a worker crash the app
            result, error = None, exc
        try:
            self.task.done.emit(result, error)
        except RuntimeError:
            pass  # window already closed


def run(fn, callback):
    task = _Task(callback)
    _alive.add(task)
    QThreadPool.globalInstance().start(_Job(fn, task))
