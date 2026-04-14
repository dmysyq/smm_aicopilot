import socket


class SingleInstanceGuard:
    def __init__(self, host: str = "127.0.0.1", port: int = 47291) -> None:
        self._host = host
        self._port = port
        self._sock: socket.socket | None = None

    def acquire(self) -> None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.bind((self._host, self._port))
        except OSError as exc:
            sock.close()
            raise RuntimeError(
                "Бот уже запущен в другом процессе. Оставьте только один экземпляр."
            ) from exc
        sock.listen(1)
        self._sock = sock

    def release(self) -> None:
        if self._sock is not None:
            self._sock.close()
            self._sock = None

